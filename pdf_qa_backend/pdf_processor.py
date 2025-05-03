import os
import fitz  # PyMuPDF
from sentence_transformers import SentenceTransformer
from chromadb import PersistentClient
import tempfile


# Load embedding model on CPU to avoid Metal GPU memory issues
EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2", device='cpu')

# Setup persistent Chroma client
CHROMA_DIR = "./vector_store/chroma/"
os.makedirs(CHROMA_DIR, exist_ok=True)

chroma_client = PersistentClient(path=CHROMA_DIR)
collection = chroma_client.get_or_create_collection("pdf_chunks")

def process_pdf(filepath):
    doc = fitz.open(filepath)
    filename = os.path.basename(filepath)

    print(f"[INFO] Processing PDF: {filename} with {len(doc)} pages")

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text").strip()

        if len(text) == 0:
            print(f"[WARN] Empty text on page {page_num+1}")
            continue

        embedding = EMBED_MODEL.encode(text, device='cpu').tolist()
        doc_id = f"{filename}_page_{page_num+1}"

        # Avoid duplicate
        existing = collection.get(ids=[doc_id])
        if existing["ids"]:
            print(f"[SKIP] Page {page_num+1} already in DB.")
            continue

        collection.upsert(
            documents=[text],
            metadatas=[{"source": filename, "page": page_num + 1}],
            ids=[doc_id]
        )
        print(f"[OK] Stored: {doc_id}")

def query_with_context(question):
    question_vec = EMBED_MODEL.encode(question).tolist()

    results = collection.query(
        query_embeddings=[question_vec],
        n_results=5
    )

    if not results["documents"] or not results["documents"][0]:
        return "I couldn't find relevant info in the documents.", []

    documents = results['documents'][0]
    metadatas = results['metadatas'][0]

    combined_context = "\n\n".join(documents)

    refs = []
    seen = set()
    for meta in metadatas:
        ref = f"{meta['source']} - Page {meta['page']}"
        if ref not in seen:
            refs.append(ref)
            seen.add(ref)

    from ollama_client import ask_ollama
    answer = ask_ollama(combined_context, question)
    return answer, refs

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



