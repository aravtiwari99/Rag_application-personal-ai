from sqlalchemy import Column, Integer, String , Text, ForeignKey
from sqlalchemy.orm import relationship 
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    mobile = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    chat_history = relationship("ChatHistory", back_populates="user")
    user_pdfs = relationship("UserPDF", back_populates="user")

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
    uploaded_at = Column(String)  # You can use DateTime for actual timestamps
    # Relationship to access users associated with this PDF
    user_pdfs = relationship("UserPDF", back_populates="pdf")
class UserPDF(Base):
    __tablename__ = "user_pdfs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pdf_id = Column(Integer, ForeignKey("pdfs.id"), nullable=False)
    # Relationships to access user and PDF
    user = relationship("User", back_populates="user_pdfs")
    pdf = relationship("PDF", back_populates="user_pdfs")
