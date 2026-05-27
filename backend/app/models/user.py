import enum
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class UserRole(str, enum.Enum):
    admin      = "admin"
    registered = "registered"
    guest      = "guest"


class User(Base):
    __tablename__ = "users"

    id:              Mapped[int]           = mapped_column(primary_key=True, index=True)
    email:           Mapped[Optional[str]] = mapped_column(String, unique=True, index=True, nullable=True, default=None)
    hashed_password: Mapped[Optional[str]] = mapped_column(String, nullable=True, default=None)
    username:        Mapped[str]           = mapped_column(String)
    role:            Mapped[UserRole]      = mapped_column(Enum(UserRole), default=UserRole.registered)
    created_at:      Mapped[datetime]      = mapped_column(server_default=func.now())

    predictions: Mapped[List["Prediction"]] = relationship("Prediction", back_populates="user")
