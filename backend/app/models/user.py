import enum
from sqlalchemy import Column, Integer, String, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class UserRole(str, enum.Enum):
    admin      = "admin"
    registered = "registered"
    guest      = "guest"


class User(Base):
    __tablename__ = "users"

    id              = Column(Integer, primary_key=True, index=True)
    email           = Column(String, unique=True, index=True, nullable=True)
    hashed_password = Column(String, nullable=True)
    username        = Column(String, nullable=False)
    role            = Column(Enum(UserRole), default=UserRole.registered)
    created_at      = Column(DateTime, server_default=func.now())

    predictions     = relationship("Prediction", back_populates="user")
