from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, Depends # Add Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse # Ensure FileResponse is imported
import os
import fitz  # PyMuPDF
from pdf_processor import process_pdf, query_with_context, get_pdf_page, get_pdf_page_image
from ollama_client import ask_ollama
import asyncio
from datetime import datetime # Added import
from typing import Dict
import json
import shutil
import tempfile
from sqlalchemy.orm import Session
from models import Folder, PDF, User, Chat, ChatMessage # Import User, Chat, and ChatMessage models
from database import get_db, create_db_tables # Import the create_db_tables function
from login_page import router as login_router
from sign_up_page import router as signup_router
from chatHistory import router as chat_history_router # Added import

app = FastAPI()

# Call the function to create tables
create_db_tables()

app.include_router(login_router) # Include login routes
app.include_router(signup_router) # Include signup routes
app.include_router(chat_history_router, prefix="/api") # Include chat history routes with a prefix

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Store active requests
active_requests: Dict[str, asyncio.Task] = {}

@app.get("/get_pdf_file/{filename}")
async def get_pdf_file(filename: str, db: Session = Depends(get_db)):
    pdf_record = db.query(PDF).filter(PDF.file_name == filename).first()
    if not pdf_record:
        return JSONResponse(status_code=404, content={"message": "PDF record not found in database"})

    # Construct the path based on the folder_id stored in the pdf_record
    folder_specific_path_segment = f"uploads{pdf_record.folder_id}"
    # UPLOAD_DIR is defined globally in main.py
    filepath = os.path.join(UPLOAD_DIR, folder_specific_path_segment, filename)

    if not os.path.exists(filepath):
        print(f"File not found at path: {filepath}") # For server-side debugging
        return JSONResponse(status_code=404, content={"message": "PDF file not found on server"})
    
    return FileResponse(filepath, media_type='application/pdf', filename=filename)

@app.post("/upload/")
async def upload_pdf(file: UploadFile = File(...), folder_id: int = Form(...), db: Session = Depends(get_db)): # Add db dependency
    try:
        # Create folder-specific path
        folder_specific_path = os.path.join(UPLOAD_DIR, f"uploads{folder_id}")
        os.makedirs(folder_specific_path, exist_ok=True) # Ensure the subdirectory exists
        
        filepath = os.path.join(folder_specific_path, file.filename)
        with open(filepath, "wb") as f:
            f.write(await file.read())

        # db: Session = next(get_db()) # Remove this line, db is now injected
        
        # Ensure folder entry exists
        folder = db.query(Folder).filter(Folder.id == folder_id).first()
        if not folder:
            folder = Folder(id=folder_id, name=f"Folder_{folder_id}", user_id=0)
            db.add(folder)
            db.commit()
            db.refresh(folder)

        # Check if PDF entry already exists
        existing_pdf = db.query(PDF).filter(PDF.file_name == file.filename).first()
        current_time = datetime.utcnow().isoformat()

        if existing_pdf:
            # Update existing PDF entry if necessary
            updated = False
            if existing_pdf.folder_id != folder.id:
                existing_pdf.folder_id = folder.id
                updated = True
            if existing_pdf.uploaded_at != current_time: # Always update timestamp on re-upload
                existing_pdf.uploaded_at = current_time
                updated = True
            if updated:
                db.commit()
        else:
            # Add new PDF entry to the database
            pdf_entry = PDF(
                file_name=file.filename, 
                folder_id=folder.id, 
                title=file.filename, 
                uploaded_at=current_time
            )
            db.add(pdf_entry)
            db.commit()

        # Process the PDF and store in vector DB
        process_pdf(filepath)

        return {"status": "Uploaded and processed", "filename": file.filename, "folder_id": folder_id}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error processing PDF: {str(e)}"}
        )

@app.post("/ask/")
async def ask_question(question: str = Form(...), request_id: str = Form(...), user_id: int = Form(...), chat_id: int = Form(...), db: Session = Depends(get_db)): # Add user_id, chat_id and db
    # Cancel any existing request with the same ID
    if request_id in active_requests:
        active_requests[request_id].cancel()
        del active_requests[request_id]
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return JSONResponse(status_code=404, content={"message": "User not found"})

    # Verify chat session
    chat_session = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user_id).first()
    if not chat_session:
        return JSONResponse(status_code=404, content={"message": "Chat session not found or does not belong to the user"})

    # Store user's question
    user_message = ChatMessage(
        chat_id=chat_id,
        sender_type="user",
        content=question,
        references="[]",  # Empty list as JSON string
        image_urls="[]", # Empty list as JSON string
        tables="[]"      # Empty list as JSON string
    )
    db.add(user_message)
    db.commit()

    allowed_filenames = []
    for folder in user.folders:
        for pdf in folder.pdfs:
            allowed_filenames.append(pdf.file_name)
    
    if not allowed_filenames:
        # Store AI error message if no PDFs are accessible
        ai_error_message = ChatMessage(
            chat_id=chat_id,
            sender_type="ai",
            content="User does not have access to any PDF files.",
            references="[]",
            image_urls="[]",
            tables="[]"
        )
        db.add(ai_error_message)
        db.commit()
        return JSONResponse(status_code=403, content={"message": "User does not have access to any PDF files."})

    # Create new task
    task = asyncio.create_task(process_question(question, request_id, allowed_filenames)) # Pass allowed_filenames
    active_requests[request_id] = task
    
    try:
        answer_parts, refs, images, tables = await task
        
        # Store AI's response
        ai_message = ChatMessage(
            chat_id=chat_id,
            sender_type="ai",
            content=json.dumps(answer_parts) if isinstance(answer_parts, list) else answer_parts,
            references=json.dumps(refs),
            image_urls=json.dumps(images),
            tables=json.dumps(tables)
        )
        db.add(ai_message)
        db.commit()
        
        return {
            "answer": answer_parts, 
            "references": refs,
            "images": images,
            "tables": tables
        }
    except asyncio.CancelledError:
        # Store cancellation message
        cancel_message = ChatMessage(
            chat_id=chat_id,
            sender_type="ai",
            content="Processing cancelled by user.",
            references="[]",
            image_urls="[]",
            tables="[]"
        )
        db.add(cancel_message)
        db.commit()
        return {"status": "cancelled"}
    except Exception as e:
        # Store error message
        error_message_content = f"Error processing question: {str(e)}"
        error_message = ChatMessage(
            chat_id=chat_id,
            sender_type="ai",
            content=error_message_content,
            references="[]",
            image_urls="[]",
            tables="[]"
        )
        db.add(error_message)
        db.commit()
        return JSONResponse(
            status_code=500,
            content={"error": error_message_content}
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
async def get_pdf_page_endpoint(filename: str, page_number: int, db: Session = Depends(get_db)): # Add db dependency
    try:
        pdf_record = db.query(PDF).filter(PDF.file_name == filename).first()
        if not pdf_record:
            return JSONResponse(status_code=404, content={"message": "PDF record not found in database for page text"})

        folder_specific_path_segment = f"uploads{pdf_record.folder_id}"
        filepath = os.path.join(UPLOAD_DIR, folder_specific_path_segment, filename)
        
        if not os.path.exists(filepath):
            print(f"File not found for page text at path: {filepath}")
            return JSONResponse(status_code=404, content={"error": "PDF file not found on server for page text"})
        
        text, total_pages = get_pdf_page(filepath, page_number) # get_pdf_page is from pdf_processor
        return {
            "text": text,
            "page_number": page_number,
            "total_pages": total_pages,
            "file_name": filename
        }
    except Exception as e:
        print(f"Error in /get_pdf_page/{filename}/{page_number}: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )
@app.get("/get_pdf_page_image/{filename}/{page_number}")
async def get_pdf_page_image_endpoint(filename: str, page_number: int, highlight_text: str = None, db: Session = Depends(get_db)): # Add db dependency
    try:
        pdf_record = db.query(PDF).filter(PDF.file_name == filename).first()
        if not pdf_record:
            return JSONResponse(status_code=404, content={"message": "PDF record not found in database for page image"})

        folder_specific_path_segment = f"uploads{pdf_record.folder_id}"
        filepath = os.path.join(UPLOAD_DIR, folder_specific_path_segment, filename)

        if not os.path.exists(filepath):
            print(f"File not found for page image at path: {filepath}")
            return JSONResponse(status_code=404, content={"error": "PDF file not found on server for page image"})
        
        image_path, highlight_rects = get_pdf_page_image(filepath, page_number, highlight_text) # get_pdf_page_image is from pdf_processor
        return FileResponse(image_path, media_type="image/png", headers={
            "X-Highlight-Rects": json.dumps(highlight_rects)
        })
    except Exception as e:
        print(f"Error in /get_pdf_page_image/{filename}/{page_number}: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.get("/get_image/{image_path:path}")
async def get_image(image_path: str):
    try:
        # Ensure the image path is within the temp directory
        temp_dir = tempfile.gettempdir()
        print(f"Temp directory: {temp_dir}")
        print(image_path.startswith(temp_dir))
        print(f"Requested image path: {image_path}")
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
async def process_question(question: str, request_id: str, allowed_filenames: list[str]): # Add allowed_filenames
    try:
        # Unpack all four values returned by query_with_context
        answer_parts, refs, images, tables = query_with_context(question, allowed_filenames=allowed_filenames) # Pass allowed_filenames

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

@app.post("/assign_folder_to_user/")
async def assign_folder_to_user(user_id: int = Form(...), folder_id: int = Form(...), db: Session = Depends(get_db)): # Add db dependency
    # db: Session = next(get_db()) # Remove this line, db is now injected

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return JSONResponse(status_code=404, content={"message": "User not found"})

    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        return JSONResponse(status_code=404, content={"message": "Folder not found"})

    # Check if the association already exists
    if folder in user.folders:
        return JSONResponse(status_code=400, content={"message": "Folder already assigned to this user"})

    user.folders.append(folder)
    db.commit()

    return {"message": f"Folder {folder_id} assigned to user {user_id} successfully"}

