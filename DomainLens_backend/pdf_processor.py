from datetime import datetime
import os
from fastapi import Depends
import fitz  # PyMuPDF
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer
from chromadb import PersistentClient
import tempfile
import re
from PIL import Image
import io
import json
from models import PDF, UserPDF
from ollama_client import ask_ollama
from database import get_db, SessionLocal

# Load embedding model on CPU to avoid Metal GPU memory issues
EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2", device='cpu')

# Setup persistent Chroma client
CHROMA_DIR = "./vector_store/chroma/"
os.makedirs(CHROMA_DIR, exist_ok=True)

chroma_client = PersistentClient(path=CHROMA_DIR)
collection = chroma_client.get_or_create_collection("pdf_chunks")

def get_user_pdf_ids(user_id: int):
    """Get a list of PDF IDs that the user has access to."""
    with SessionLocal() as db:
        user_pdfs = db.query(UserPDF.pdf_id).filter(UserPDF.user_id == user_id).all()
        return [pdf_id for (pdf_id,) in user_pdfs]  # Unpack the list of tuples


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

def process_pdf(filepath, db: Session = Depends(get_db)):
    doc = fitz.open(filepath)
    filename = os.path.basename(filepath)

    print(f"[INFO] Processing PDF: {filename} with {len(doc)} pages")
    # Create a new PDF record in the database
    pdf_record = PDF(
        file_name=filename,
        title=filename,  # You can modify this to extract a title from the PDF if needed
        uploaded_at=datetime.now().isoformat()  # Store the current timestamp
    )
    try:
        db.add(pdf_record)
        db.commit()  # Commit the transaction to save the record
    except Exception as e:
        print(f"Error while adding PDF record: {e}")
        db.rollback()  # Rollback the session in case of error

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

def query_with_context(question, user_id):
     # Get the list of PDF IDs the user has access to
    user_pdfs = get_user_pdf_ids(user_id)
    if not user_pdfs:
        return "No content found for your access level.", [], [], []

    question_vec = EMBED_MODEL.encode(question).tolist()

    results = collection.query(
        query_embeddings=[question_vec],
        n_results=5
    )

    if not results["documents"] or not results["documents"][0]:
        return "I couldn't find relevant info in the documents.", [], [], []

    documents = results['documents'][0]
    metadatas = results['metadatas'][0]

    combined_context = "\n\n".join(documents)

    refs = []
    images = []
    seen = set()
    for meta in metadatas:
        # Handle missing 'page' field gracefully
        page = meta.get('page', 'Unknown')
        ref = f"{meta['source']} - Page {page}"
         # Check if the PDF is in the user's allowed list
        if meta['source'] not in user_pdfs:
            continue  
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



