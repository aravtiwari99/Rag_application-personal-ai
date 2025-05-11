import datetime
import os
import asyncio
import json
import tempfile
import logging
from typing import Dict

from fastapi import FastAPI, UploadFile, File, Form, Depends ,HTTPException # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
from fastapi.responses import FileResponse, JSONResponse  # type: ignore

from sqlalchemy.orm import Session

from models import User, ChatHistory, PDF, UserPDF  # Your models
from database import SessionLocal, engine  # Your database session and engine

from sign_up_page import router as signup_router
from login_page import router as login_router
from pdf_processor import process_pdf, query_with_context, get_pdf_page, get_pdf_page_image
from ollama_client import ask_ollama  # Assuming this handles AI interactions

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

# Create the database tables from your models if not exist
logger.info("Creating database tables...")
User.metadata.create_all(bind=engine)
ChatHistory.metadata.create_all(bind=engine)
PDF.metadata.create_all(bind=engine)
UserPDF.metadata.create_all(bind=engine)
logger.info("Database tables created successfully.")

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/chat/{user_id}")
def save_chat_message(user_id: int, message: str, db: Session = Depends(get_db)):
    chat_entry = ChatHistory(
        user_id=user_id,
        message=message,
        timestamp=datetime.datetime.now().isoformat()
    )
    db.add(chat_entry)
    db.commit()
    db.refresh(chat_entry)
    return {"message": "Chat saved successfully"}

@app.get("/chat/{user_id}")
def get_chat_history(user_id: int, db: Session = Depends(get_db)):
    chat_entries = db.query(ChatHistory).filter(ChatHistory.user_id == user_id).all()
    return {
        "chat_history": [
            {"message": entry.message, "timestamp": entry.timestamp} for entry in chat_entries
        ]
    }

@app.post("/upload/")
async def upload_pdf(file: UploadFile = File(...),db: Session = Depends(get_db)):
    try:
        filepath = os.path.join(UPLOAD_DIR, file.filename)
        with open(filepath, "wb") as f:
            f.write(await file.read())

        process_pdf(filepath,db)
        return {"status": "Uploaded and processed", "filename": file.filename}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error processing PDF: {str(e)}"},
        )
    
@app.post("/assign_pdf_to_user/")
def assign_pdf_to_user(user_id: int, pdf_id: int, db: Session = Depends(get_db)):
    # Check if user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User  not found")
    # Check if PDF exists
    pdf = db.query(PDF).filter(PDF.id == pdf_id).first()
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found")
    # Check if mapping already exists
    mapping = db.query(UserPDF).filter(UserPDF.user_id == user_id, UserPDF.pdf_id == pdf_id).first()
    if mapping:
        return {"message": "User  already has access to this PDF"}
    # Create the mapping
    user_pdf = UserPDF(user_id=user_id, pdf_id=pdf_id)
    db.add(user_pdf)
    db.commit()
    db.refresh(user_pdf)
    return {"message": f"Granted access to PDF id {pdf_id} for user id {user_id}"}


@app.post("/ask/")
async def ask_question(question: str = Form(...), request_id: str = Form(...),user_id: int = Form(...)):
    # Cancel any existing request with the same ID
    if request_id in active_requests:
        active_requests[request_id].cancel()
        del active_requests[request_id]

    # Create new task
    task = asyncio.create_task(process_question(question, request_id,user_id))
    active_requests[request_id] = task

    try:
        answer_parts, refs, images, tables = await task
        return {
            "answer": answer_parts,
            "references": refs,
            "images": images,
            "tables": tables,
        }
    except asyncio.CancelledError:
        return {"status": "cancelled"}
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"error": f"Error processing question: {str(e)}"}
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
            status_code=500, content={"error": f"Error processing AI chat: {str(e)}"}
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
            "file_name": filename,
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/get_pdf_page_image/{filename}/{page_number}")
async def get_pdf_page_image_endpoint(filename: str, page_number: int, highlight_text: str = None):
    try:
        filepath = os.path.join(UPLOAD_DIR, filename)
        if not os.path.exists(filepath):
            return {"error": "PDF file not found"}

        image_path, highlight_rects = get_pdf_page_image(filepath, page_number, highlight_text)
        return FileResponse(
            image_path,
            media_type="image/png",
            headers={"X-Highlight-Rects": json.dumps(highlight_rects)},
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/get_image/{image_path:path}")
async def get_image(image_path: str):
    try:
        temp_dir = tempfile.gettempdir()
        if not image_path.startswith(temp_dir):
            return JSONResponse(status_code=400, content={"error": "Invalid image path"})

        if not os.path.exists(image_path):
            return JSONResponse(status_code=404, content={"error": "Image not found"})

        return FileResponse(image_path)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

async def process_question(question: str, request_id: str, user_id: int):
    try:
        answer_parts, refs, images, tables = query_with_context(question,user_id)
        return answer_parts, refs, images, tables
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.error(f"Error processing question: {e}")
        raise

async def process_ai_chat(message: str, request_id: str):
    try:
        response = ask_ollama("", message)
        response_parts = []
        for part in response:
            if part["type"] == "theory":
                response_parts.append(
                    {"type": "theory", "content": part["content"]}
                )
            elif part["type"] == "code":
                response_parts.append(
                    {"type": "code", "language": part["language"], "content": part["content"]}
                )
        return response_parts
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.error(f"Error processing AI chat: {e}")
        raise

