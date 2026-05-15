from pydantic import BaseModel, EmailStr
from app.models import UserRole

class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    role: str

class UserOut(BaseModel):
    id: int
    email: str
    role: UserRole

class ClassCreate(BaseModel):
    name: str

class ClassUpdate(BaseModel):
    name: str

class ClassOut(BaseModel):
    id: int
    name: str
    image_count: int

    class Config:
        from_attributes = True   # lets Pydantic read SQLAlchemy models directly