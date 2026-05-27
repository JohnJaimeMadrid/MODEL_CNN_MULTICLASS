from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base

if TYPE_CHECKING:
    from app.models.images import TrainingImage, TestImage


class ImageClass(Base):
    __tablename__ = "classes"

    id:         Mapped[int]      = mapped_column(primary_key=True, index=True)
    name:       Mapped[str]      = mapped_column(String, unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    training_images: Mapped[List["TrainingImage"]] = relationship("TrainingImage", back_populates="image_class", cascade="all, delete-orphan")
    test_images:     Mapped[List["TestImage"]]     = relationship("TestImage",     back_populates="image_class", cascade="all, delete-orphan")
