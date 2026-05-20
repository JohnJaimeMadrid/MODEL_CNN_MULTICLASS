from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class ImageClass(Base):
    __tablename__ = "classes"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    training_images = relationship("TrainingImage", back_populates="image_class", cascade="all, delete-orphan")
    test_images     = relationship("TestImage",     back_populates="image_class", cascade="all, delete-orphan")
