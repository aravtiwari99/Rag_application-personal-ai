import os
import fitz  # PyMuPDF
from sentence_transformers import SentenceTransformer
from chromadb import PersistentClient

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

