from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, Depends # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
from fastapi.responses import FileResponse, JSONResponse # type: ignore
from sign_up_page import router as signup_router
from login_page import router as login_router
import os
import fitz  # type: ignore # PyMuPDF
from pdf_processor import process_pdf, query_with_context, get_pdf_page, get_pdf_page_image
from ollama_client import ask_ollama
import asyncio
from typing import Dict
import json
import shutil
import tempfile
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.orm import Session
from database import Base as UserBase, engine as user_engine
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Allow CORS for frontend-backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Store active requests
active_requests: Dict[str, asyncio.Task] = {}

# Mount signup and login routes
app.include_router(signup_router, prefix="")
app.include_router(login_router, prefix="")

# Database setup for chat history
CHAT_DATABASE_URL = "sqlite:///./chat_history.db"
chat_engine = create_engine(CHAT_DATABASE_URL)
ChatSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=chat_engine)
ChatBase = declarative_base()

# Chat history model
class ChatHistory(ChatBase):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(String, nullable=False)

# Use the same metadata for both User and ChatHistory tables
ChatBase.metadata = UserBase.metadata

# Ensure the users table is created first
logger.info("Creating users table...")
UserBase.metadata.create_all(bind=user_engine)
logger.info("Users table created successfully.")

# Ensure the chat_history table is created after the users table
logger.info("Creating chat_history table...")
ChatBase.metadata.create_all(bind=chat_engine)
logger.info("Chat_history table created successfully.")

@app.post("/chat/{user_id}")
def save_chat_message(user_id: int, message: str, db: Session = Depends(ChatSessionLocal)):
    from datetime import datetime
    chat_entry = ChatHistory(
        user_id=user_id,
        message=message,
        timestamp=datetime.now().isoformat()
    )
    db.add(chat_entry)
    db.commit()
    db.refresh(chat_entry)
    return {"message": "Chat saved successfully"}

@app.get("/chat/{user_id}")
def get_chat_history(user_id: int, db: Session = Depends(ChatSessionLocal)):
    chat_entries = db.query(ChatHistory).filter(ChatHistory.user_id == user_id).all()
    return {"chat_history": [{"message": entry.message, "timestamp": entry.timestamp} for entry in chat_entries]}

@app.post("/upload/")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        filepath = os.path.join(UPLOAD_DIR, file.filename)
        with open(filepath, "wb") as f:
            f.write(await file.read())

        process_pdf(filepath)
        return {"status": "Uploaded and processed", "filename": file.filename}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error processing PDF: {str(e)}"}
        )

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
        answer_parts, refs, images, tables = await task
        return {
            "answer": answer_parts, 
            "references": refs,
            "images": images,
            "tables": tables
        }
    except asyncio.CancelledError:
        return {"status": "cancelled"}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error processing question: {str(e)}"}
        )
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
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error processing AI chat: {str(e)}"}
        )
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

@app.get("/get_pdf_page/{filename}/{page_number}")
async def get_pdf_page_endpoint(filename: str, page_number: int):
    try:
        filepath = os.path.join(UPLOAD_DIR, filename)
        if not os.path.exists(filepath):
            return {"error": "PDF file not found"}
        
        text, total_pages = get_pdf_page(filepath, page_number)
        return {
            "text": text,
            "page_number": page_number,
            "total_pages": total_pages,
            "file_name": filename
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.get("/get_pdf_page_image/{filename}/{page_number}")
async def get_pdf_page_image_endpoint(filename: str, page_number: int, highlight_text: str = None):
    try:
        filepath = os.path.join(UPLOAD_DIR, filename)
        if not os.path.exists(filepath):
            return {"error": "PDF file not found"}
        
        image_path, highlight_rects = get_pdf_page_image(filepath, page_number, highlight_text)
        return FileResponse(image_path, media_type="image/png", headers={
            "X-Highlight-Rects": json.dumps(highlight_rects)
        })
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.get("/get_image/{image_path:path}")
async def get_image(image_path: str):
    try:
        # Ensure the image path is within the temp directory
        temp_dir = tempfile.gettempdir()
        if not image_path.startswith(temp_dir):
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid image path"}
            )
        
        if not os.path.exists(image_path):
            return JSONResponse(
                status_code=404,
                content={"error": "Image not found"}
            )
            
        return FileResponse(image_path)
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

async def process_question(question: str, request_id: str):
    try:
        # Unpack all four values returned by query_with_context
        answer_parts, refs, images, tables = query_with_context(question)

        return answer_parts, refs, images, tables
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print(f"Error processing question: {e}")
        raise

async def process_ai_chat(message: str, request_id: str):
    try:
        # Get response from Ollama
        response = ask_ollama("", message)
        
        # Format the response parts
        response_parts = []
        for part in response:
            if part["type"] == "theory":
                response_parts.append({
                    "type": "theory",
                    "content": part["content"]
                })
            elif part["type"] == "code":
                response_parts.append({
                    "type": "code",
                    "language": part["language"],
                    "content": part["content"]
                })
        
        return response_parts
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print(f"Error processing AI chat: {e}")
        raise

