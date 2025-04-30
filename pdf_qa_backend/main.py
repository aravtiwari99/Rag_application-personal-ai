from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import os
from pdf_processor import process_pdf, query_with_context
from ollama_client import ask_ollama
import asyncio
from typing import Dict

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Store active requests
active_requests: Dict[str, asyncio.Task] = {}

@app.post("/upload/")
async def upload_pdf(file: UploadFile = File(...)):
    filepath = os.path.join(UPLOAD_DIR, file.filename)
    with open(filepath, "wb") as f:
        f.write(await file.read())

    process_pdf(filepath)
    return {"status": "Uploaded and processed", "filename": file.filename}

@app.post("/ask/")
async def ask_question(question: str = Form(...), request_id: str = Form(...)):
    # Cancel any existing request with the same ID
    if request_id in active_requests:
        active_requests[request_id].cancel()
        del active_requests[request_id]
    
    # Create new task
    task = asyncio.create_task(process_question(question, request_id))
    active_requests[request_id] = task
    
    try:
        answer_parts, refs = await task
        return {"answer": answer_parts, "references": refs}
    except asyncio.CancelledError:
        return {"status": "cancelled"}
    finally:
        if request_id in active_requests:
            del active_requests[request_id]

@app.post("/chat_with_ai/")
async def chat_with_ai(message: str = Form(...), request_id: str = Form(...)):
    # Cancel any existing request with the same ID
    if request_id in active_requests:
        active_requests[request_id].cancel()
        del active_requests[request_id]
    
    # Create new task
    task = asyncio.create_task(process_ai_chat(message, request_id))
    active_requests[request_id] = task
    
    try:
        response_parts = await task
        return {"response": response_parts}
    except asyncio.CancelledError:
        return {"status": "cancelled"}
    finally:
        if request_id in active_requests:
            del active_requests[request_id]

@app.post("/stop_processing/")
async def stop_processing(request_id: str = Form(...)):
    if request_id in active_requests:
        active_requests[request_id].cancel()
        del active_requests[request_id]
        return {"status": "stopped"}
    return {"status": "no_active_request"}

async def process_question(question: str, request_id: str):
    try:
        answer_parts, refs = query_with_context(question)
        return answer_parts, refs
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print(f"Error processing question: {e}")
        raise

async def process_ai_chat(message: str, request_id: str):
    try:
        response_parts = ask_ollama("", message)
        return response_parts
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print(f"Error processing AI chat: {e}")
        raise
