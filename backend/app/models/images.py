from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base

if TYPE_CHECKING:
    from app.models.image_class import ImageClass


class TrainingImage(Base):
    __tablename__ = "training_images"

    id:          Mapped[int]           = mapped_column(primary_key=True, index=True)
    class_id:    Mapped[int]           = mapped_column(ForeignKey("classes.id"))
    image_path:  Mapped[str]           = mapped_column(String)
    uploaded_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    uploaded_at: Mapped[datetime]      = mapped_column(server_default=func.now())

    image_class: Mapped["ImageClass"] = relationship("ImageClass", back_populates="training_images")


class TestImage(Base):
    __tablename__ = "testing_images"

    id:          Mapped[int]           = mapped_column(primary_key=True, index=True)
    class_id:    Mapped[int]           = mapped_column(ForeignKey("classes.id"))
    image_path:  Mapped[str]           = mapped_column(String)
    uploaded_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    uploaded_at: Mapped[datetime]      = mapped_column(server_default=func.now())

    image_class: Mapped["ImageClass"] = relationship("ImageClass", back_populates="test_images")
