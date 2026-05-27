from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Prediction(Base):
    __tablename__ = "predictions"

    id:              Mapped[int]           = mapped_column(primary_key=True, index=True)
    user_id:         Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    image_path:      Mapped[Optional[str]] = mapped_column(String, nullable=True, default=None)
    predicted_class: Mapped[str]           = mapped_column(String)
    confidence:      Mapped[float]         = mapped_column(Float)
    created_at:      Mapped[datetime]      = mapped_column(server_default=func.now())

    user: Mapped[Optional["User"]] = relationship("User", back_populates="predictions")
