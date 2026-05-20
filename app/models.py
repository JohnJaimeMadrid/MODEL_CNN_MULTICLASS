# app/models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

# --- Enums ---

class UserRole(str, enum.Enum):
    admin = "admin"
    registered = "registered"
    guest = "guest"

class TrainingStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"

# --- Tables ---

class User(Base):
    __tablename__ = "users"

    id                  = Column(Integer, primary_key=True, index=True)
    email               = Column(String, unique=True, index=True, nullable=True)  # null for guests
    hashed_password     = Column(String, nullable=True)                           # null for guests
    username            = Column(String, nullable=False)                          # null for guests
    role                = Column(Enum(UserRole), default=UserRole.registered)
    created_at          = Column(DateTime, server_default=func.now())

    predictions         = relationship("Prediction", back_populates="user")


class ImageClass(Base):
    __tablename__ = "classes"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, unique=True, nullable=False)
    created_at  = Column(DateTime, server_default=func.now())

    training_images      = relationship("TrainingImage", back_populates="image_class", cascade="all, delete-orphan")
    test_images      = relationship("TestImage", back_populates="image_class", cascade="all, delete-orphan")


class TrainingImage(Base):
    __tablename__ = "training_images"

    id              = Column(Integer, primary_key=True, index=True)
    class_id        = Column(Integer, ForeignKey("classes.id"), nullable=False)
    image_path      = Column(String, nullable=False)
    uploaded_by     = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_at     = Column(DateTime, server_default=func.now())

    image_class     = relationship("ImageClass", back_populates="training_images")


class TestImage(Base):
    __tablename__ = "testing_images"

    id              = Column(Integer, primary_key=True, index=True)
    class_id        = Column(Integer, ForeignKey("classes.id"), nullable=False)
    image_path      = Column(String, nullable=False)
    uploaded_by     = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_at     = Column(DateTime, server_default=func.now())

    image_class     = relationship("ImageClass", back_populates="test_images")


class Prediction(Base):
    __tablename__ = "predictions"

    id                  = Column(Integer, primary_key=True, index=True)
    user_id             = Column(Integer, ForeignKey("users.id"), nullable=True)  # null for guests
    image_path          = Column(String, nullable=True)                           # null for guests
    predicted_class     = Column(String, nullable=False)
    confidence          = Column(Float, nullable=False)
    created_at          = Column(DateTime, server_default=func.now())

    user                = relationship("User", back_populates="predictions")


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id                  = Column(Integer, primary_key=True, index=True)
    triggered_by        = Column(Integer, ForeignKey("users.id"), nullable=False)
    status              = Column(Enum(TrainingStatus), default=TrainingStatus.pending)
    model_output_path   = Column(String, nullable=True)
    started_at          = Column(DateTime, nullable=True)
    finished_at         = Column(DateTime, nullable=True)
    created_at          = Column(DateTime, server_default=func.now())