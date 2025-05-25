import os
import fitz  # PyMuPDF
from sentence_transformers import SentenceTransformer
from chromadb import PersistentClient
import tempfile
import re
from PIL import Image
import io
import json
from ollama_client import ask_ollama

# Load embedding model on CPU to avoid Metal GPU memory issues
EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2", device='cpu')

# Setup persistent Chroma client
CHROMA_DIR = "./vector_store/chroma/"
os.makedirs(CHROMA_DIR, exist_ok=True)

chroma_client = PersistentClient(path=CHROMA_DIR)
collection = chroma_client.get_or_create_collection("pdf_chunks")

def is_logo_or_watermark(image, caption=None):
    """Determine if an image is likely a logo or watermark based on its dimensions, content, and caption."""
    width, height = image.size
    aspect_ratio = width / height

    # Exclude images that are too small or have extreme aspect ratios
    if width < 50 or height < 50 or aspect_ratio > 5 or aspect_ratio < 0.2:
        return True

    # Check for transparency (common in watermarks)
    if image.mode in ('RGBA', 'LA') and 'A' in image.getbands():
        alpha = image.getchannel('A')
        if alpha.getextrema()[0] < 255:  # If any pixel is not fully opaque
            return True

    # Check for repetitive patterns or low-content images
    grayscale = image.convert('L')
    histogram = grayscale.histogram()
    if max(histogram) / sum(histogram) > 0.9:  # If one color dominates
        return True

    # Check for keywords in the caption
    if caption and re.search(r"logo|watermark", caption, re.IGNORECASE):
        return True

    return False

def process_pdf(filepath):
    doc = fitz.open(filepath)
    filename = os.path.basename(filepath)

    print(f"[INFO] Processing PDF: {filename} with {len(doc)} pages")

    current_topic = ""  # Track the current topic
    topic_images = []  # Store images and tables for the current topic

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text").strip()

        # Remove symbols or emojis from the text
        text = re.sub(r'[\U00010000-\U0010FFFF]', '', text)  # Remove emojis
        text = re.sub(r'[\u2600-\u26FF\u2700-\u27BF]', '', text)  # Remove symbols

        # Detect if a new topic starts on this page
        if text:
            if current_topic and topic_images:
                # Store the previous topic and its associated images/tables
                store_topic_in_database(current_topic, topic_images, filename, page=page_num + 1)

            current_topic = text  # Update the current topic
            topic_images = []  # Reset images for the new topic

        # Detect images and tables
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image = Image.open(io.BytesIO(image_bytes))

            # Check for captions near the image
            caption = ""
            for block in page.get_text("dict")["blocks"]:
                if block["type"] == 0:  # Text block
                    block_text = block["lines"][0]["spans"][0]["text"]
                    block_text = re.sub(r'[\U00010000-\U0010FFFF]', '', block_text)  # Remove emojis
                    block_text = re.sub(r'[\u2600-\u26FF\u2700-\u27BF]', '', block_text)  # Remove symbols
                    if re.search(r"figure|table", block_text, re.IGNORECASE):
                        caption = block_text
                        break

            # Filter out logos and watermarks
            if is_logo_or_watermark(image, caption):
                print(f"[INFO] Skipping logo or watermark on page {page_num+1}, image {img_index}")
                continue

            # Save image temporarily
            temp_dir = tempfile.gettempdir()
            image_path = os.path.join(temp_dir, f"{filename}_page_{page_num+1}_img_{img_index}.png")
            image.save(image_path)

            # Generate theory using Ollama if no caption or context is found
            theory = ""
            if not caption and not text:
                theory = ask_ollama("Generate context for this image.", image_base64=base_image["image"])
            elif caption:
                theory = ask_ollama(f"Generate context for this image with caption: {caption}", image_base64=base_image["image"])

            topic_images.append({"path": image_path, "caption": caption, "theory": theory, "page": page_num + 1})

    # Store the last topic and its associated images/tables
    if current_topic and topic_images:
        store_topic_in_database(current_topic, topic_images, filename, page=page_num + 1)

def store_topic_in_database(topic, images, filename, page=None):
    """Store a topic and its associated images/tables in the database."""
    embedding = EMBED_MODEL.encode(topic, device='cpu').tolist()
    doc_id = f"{filename}_{hash(topic)}"

    # Avoid duplicate
    existing = collection.get(ids=[doc_id])
    if existing["ids"]:
        print(f"[SKIP] Topic already in DB: {topic[:30]}...")
        return

    # Serialize images metadata to JSON strings
    metadata = {
        "source": filename,
        "images": json.dumps(images)
    }
    if page is not None:
        metadata["page"] = page

    collection.upsert(
        documents=[topic],
        metadatas=[metadata],
        ids=[doc_id]
    )
    print(f"[OK] Stored topic: {topic[:30]}...")

def query_with_context(question, allowed_filenames=None): # Add allowed_filenames parameter
    question_vec = EMBED_MODEL.encode(question).tolist()

    query_params = {
        "query_embeddings": [question_vec],
        "n_results": 10 # Increased n_results to get more documents to filter from
    }

    # If allowed_filenames is provided, add a where clause to the query
    if allowed_filenames:
        # Ensure allowed_filenames is a list of strings
        if not isinstance(allowed_filenames, list) or not all(isinstance(fn, str) for fn in allowed_filenames):
            # Handle error or default behavior if allowed_filenames is not as expected
            # For now, let's proceed without filtering if the format is incorrect, or raise an error
            print("[WARNING] allowed_filenames is not a list of strings. Proceeding without filtering by filename.")
        else:
            # ChromaDB expects a $in operator for list containment in the where clause
            # However, simple equality for 'source' might be what's intended if filtering by specific files.
            # If 'source' can be one of many, then a more complex filter might be needed.
            # For now, assuming 'source' should be in the list of allowed_filenames.
            # This requires ChromaDB to support $in or similar, or iterating post-query.
            # Let's try with a simple filter if possible, or filter after fetching.
            # ChromaDB's where filter for "source" in a list of allowed_filenames:
            # query_params["where"] = {"source": {"$in": allowed_filenames}}
            # However, the direct $in operator might not be supported in all Chroma versions/setups as expected.
            # A common way is to fetch more results and filter them in Python.
            pass # We will filter after fetching results

    results = collection.query(**query_params)

    if not results["documents"] or not results["documents"][0]:
        return "I couldn't find relevant info in the documents.", [], [], []

    documents = results['documents'][0]
    metadatas = results['metadatas'][0]
    ids = results['ids'][0] # Get ids as well for potential use

    filtered_documents = []
    filtered_metadatas = []

    if allowed_filenames:
        for i, meta in enumerate(metadatas):
            if meta.get('source') in allowed_filenames:
                filtered_documents.append(documents[i])
                filtered_metadatas.append(metadatas[i])
        
        if not filtered_documents:
            return "I couldn't find relevant info in the allowed documents for you.", [], [], []
        
        documents = filtered_documents
        metadatas = filtered_metadatas
    
    # Limit to top 5 after filtering
    documents = documents[:5]
    metadatas = metadatas[:5]


    combined_context = "\\n\\n".join(documents)

    refs = []
    images = []
    seen = set()
    for meta in metadatas:
        # Handle missing 'page' field gracefully
        page = meta.get('page', 'Unknown')
        ref = f"{meta['source']} - Page {page}"
        if ref not in seen:
            refs.append(ref)
            seen.add(ref)
        
        # Extract images from metadata
        if "images" in meta:
            all_images = json.loads(meta["images"])
            # Ignore the first image and take the next two images
            relevant_images = all_images[1:3] if len(all_images) > 1 else []
            for img in relevant_images:
                print(f"[DEBUG] Retrieved image for question: {question}, Caption: {img.get('caption', '')}, Page: {img.get('page', 'Unknown')}")
                images.append(img)

    from ollama_client import ask_ollama
    answer = ask_ollama(combined_context, question)
    return answer, refs, images, []

def get_pdf_page(filepath: str, page_number: int):
    """Get the text content of a specific page from a PDF file."""
    try:
        doc = fitz.open(filepath)
        total_pages = len(doc)
        
        if page_number < 1 or page_number > total_pages:
            raise ValueError(f"Page number must be between 1 and {total_pages}")
        
        page = doc.load_page(page_number - 1)  # PyMuPDF uses 0-based indexing
        text = page.get_text("text").strip()
        
        return text, total_pages
    except Exception as e:
        raise Exception(f"Error getting PDF page: {str(e)}")

def get_pdf_page_image(filepath: str, page_number: int, highlight_text: str = None):
    """Get the image of a specific page from a PDF file with optional text highlighting."""
    try:
        doc = fitz.open(filepath)
        total_pages = len(doc)
        
        if page_number < 1 or page_number > total_pages:
            raise ValueError(f"Page number must be between 1 and {total_pages}")
        
        page = doc.load_page(page_number - 1)  # PyMuPDF uses 0-based indexing
        
        # Create a temporary file to store the image
        temp_dir = tempfile.gettempdir()
        image_path = os.path.join(temp_dir, f"pdf_page_{os.path.basename(filepath)}_{page_number}.png")
        
        # Get text locations if highlight_text is provided
        highlight_rects = []
        if highlight_text:
            text_instances = page.search_for(highlight_text)
            highlight_rects = [{"x1": inst.x0, "y1": inst.y0, "x2": inst.x1, "y2": inst.y1} for inst in text_instances]
        
        # Render the page to an image
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better quality
        pix.save(image_path)
        
        return image_path, highlight_rects
    except Exception as e:
        raise Exception(f"Error getting PDF page image: {str(e)}")

