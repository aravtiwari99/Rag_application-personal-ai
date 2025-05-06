from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import timedelta

from database import get_db, SessionLocal
from auth_utils import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    verify_password,
    oauth2_scheme
)

router = APIRouter()

class Token(BaseModel):
    access_token: str
    token_type: str

class UserLogin(BaseModel):
    email: str
    password: str
    designation: str

def get_user(db: Session, email: str):
    # This should be your actual user model import
    from models import User
    return db.query(User).filter(User.email == email).first()

def authenticate_user(db: Session, email: str, password: str, designation: str):
    user = get_user(db, email)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    if user.designation != designation:
        return False
    return user

@router.post("/login", response_model=Token)
async def login_for_access_token(
    form_data: UserLogin,
    db: Session = Depends(get_db)
):
    user = authenticate_user(
        db, 
        form_data.email, 
        form_data.password,
        form_data.designation
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email, password, or designation",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "designation": user.designation},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}