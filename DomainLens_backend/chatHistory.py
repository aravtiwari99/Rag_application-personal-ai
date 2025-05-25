\
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

# Assuming your models and database session setup are in these files
# Adjust imports based on your project structure
import models
from database import get_db, Base # Assuming get_db is your dependency for DB session

# Pydantic models for request and response
from pydantic import BaseModel

class ChatCreate(BaseModel):
    user_id: int
    title: Optional[str] = None

class ChatResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str] = None
    created_at: datetime

    class Config:
        orm_mode = True

class MessageCreate(BaseModel):
    sender_type: str  # "user" or "ai"
    content: str
    references: Optional[str] = None
    image_urls: Optional[str] = None
    tables: Optional[str] = None

class MessageResponse(BaseModel):
    id: int
    chat_id: int
    sender_type: str
    content: str
    timestamp: datetime
    references: Optional[str] = None
    image_urls: Optional[str] = None
    tables: Optional[str] = None

    class Config:
        orm_mode = True

router = APIRouter(
    prefix="/chat_history", # Using chat_history as a prefix as per file name, can be changed
    tags=["Chat History"],
)

@router.post("/chats/", response_model=ChatResponse, summary="Create a new chat session")
def create_chat(chat_data: ChatCreate, db: Session = Depends(get_db)):
    """
    Creates a new chat session for a user.
    - **user_id**: The ID of the user creating the chat.
    - **title**: Optional title for the chat session.
    Returns the created chat session details including the new chat_id.
    """
    db_user = db.query(models.User).filter(models.User.id == chat_data.user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=f"User with id {chat_data.user_id} not found")

    db_chat = models.Chat(user_id=chat_data.user_id, title=chat_data.title)
    db.add(db_chat)
    db.commit()
    db.refresh(db_chat)
    return db_chat

@router.get("/users/{user_id}/chats/", response_model=List[ChatResponse], summary="Retrieve all chat sessions for a user")
def get_user_chats(user_id: int, db: Session = Depends(get_db)):
    """
    Retrieves all chat sessions (id, title, created_at) for a given user_id.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")

    chats = db.query(models.Chat).filter(models.Chat.user_id == user_id).all()
    if not chats:
        # Return empty list if no chats found, not an error
        return []
    return chats

@router.post("/chats/{chat_id}/messages/", response_model=MessageResponse, summary="Store a new chat message")
def store_chat_message(chat_id: int, message_data: MessageCreate, db: Session = Depends(get_db)):
    """
    Stores a new message in a specific chat session.
    - **chat_id**: The ID of the chat session.
    - **sender_type**: "user" or "ai".
    - **content**: The text content of the message.
    - **references**: Optional JSON string for list of references.
    - **image_urls**: Optional JSON string for list of image URLs.
    - **tables**: Optional JSON string for table data.
    Returns the stored message details.
    """
    db_chat = db.query(models.Chat).filter(models.Chat.id == chat_id).first()
    if not db_chat:
        raise HTTPException(status_code=404, detail=f"Chat with id {chat_id} not found")

    db_message = models.ChatMessage(
        chat_id=chat_id,
        sender_type=message_data.sender_type,
        content=message_data.content,
        references=message_data.references,
        image_urls=message_data.image_urls,
        tables=message_data.tables
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message

@router.get("/chats/{chat_id}/messages/", response_model=List[MessageResponse], summary="Get all messages for a chat session")
def get_chat_messages(chat_id: int, db: Session = Depends(get_db)):
    """
    Retrieves all messages for a given chat_id, ordered by timestamp.
    """
    db_chat = db.query(models.Chat).filter(models.Chat.id == chat_id).first()
    if not db_chat:
        raise HTTPException(status_code=404, detail=f"Chat with id {chat_id} not found")

    messages = db.query(models.ChatMessage).filter(models.ChatMessage.chat_id == chat_id).order_by(models.ChatMessage.timestamp).all()
    if not messages:
        # Return empty list if no messages found, not an error
        return []
    return messages

