from sqlalchemy import Column, Integer, String
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    mobile = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)

    def __repr__(self):
        return f"<User {self.email}>"