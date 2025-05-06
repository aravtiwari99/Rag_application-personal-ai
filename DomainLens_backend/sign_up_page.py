from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db, SessionLocal
from auth_utils import get_password_hash
from models import User

router = APIRouter()

class UserCreate(BaseModel):
    full_name: str
    email: str
    mobile: str
    designation: str
    password: str

@router.post("/signup")
def signup(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(
        full_name=user.full_name,
        email=user.email,
        mobile=user.mobile,
        designation=user.designation,
        hashed_password=get_password_hash(user.password)
    )
    
    db.add(db_user)
    try:
        db.commit()
        db.refresh(db_user)
        return {"message": "User created successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")