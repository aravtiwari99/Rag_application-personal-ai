from sqlalchemy import Column, Integer, String, Text, ForeignKey, Table, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func # Added for server_default timestamps
from database import Base

# Association table for User and Folder (many-to-many)
user_folder_association = Table('user_folder_association', Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('folder_id', Integer, ForeignKey('folders.id'), primary_key=True)
)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    mobile = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    chat_history = relationship("ChatHistory", back_populates="user")
    # Relationship to UserPDF (one-to-many, if a user can have multiple UserPDF entries)
    user_pdfs = relationship("UserPDF", back_populates="user")
    
    # Many-to-many relationship with Folder
    folders = relationship("Folder",
                           secondary=user_folder_association,
                           back_populates="users")
    
    # Relationship to Chat sessions
    chats = relationship("Chat", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email}>"

class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(String, nullable=False)
    user = relationship("User", back_populates="chat_history")

class PDF(Base):
    __tablename__ = "pdfs"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String, unique=True, index=True)
    title = Column(String)
    uploaded_at = Column(String)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    folder = relationship("Folder", back_populates="pdfs")
    
    # Relationship to UserPDF (one-to-many, if a PDF can be associated with multiple users through UserPDF)
    user_pdfs = relationship("UserPDF", back_populates="pdf")


class UserPDF(Base):
    __tablename__ = "user_pdfs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pdf_id = Column(Integer, ForeignKey("pdfs.id"), nullable=False)
    # Relationships to access user and PDF
    user = relationship("User", back_populates="user_pdfs")
    pdf = relationship("PDF", back_populates="user_pdfs")

class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=True)  # Optional title for the chat session
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="chats")
    messages = relationship("ChatMessage", back_populates="chat", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Chat id={self.id} user_id={self.user_id} title='{self.title}'>"

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id"), nullable=False)
    sender_type = Column(String, nullable=False)  # e.g., "user", "ai"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    references = Column(Text, nullable=True)  # JSON string for list of references
    image_urls = Column(Text, nullable=True)  # JSON string for list of image URLs
    tables = Column(Text, nullable=True)  # JSON string for table data

    chat = relationship("Chat", back_populates="messages")

    def __repr__(self):
        return f"<ChatMessage id={self.id} chat_id={self.chat_id} sender='{self.sender_type}'>"

class Folder(Base):
    __tablename__ = "folders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False) # This seems to imply a one-to-many from User to Folder for ownership
    pdfs = relationship("PDF", back_populates="folder")

    # Many-to-many relationship with User
    users = relationship("User",
                         secondary=user_folder_association,
                         back_populates="folders")
