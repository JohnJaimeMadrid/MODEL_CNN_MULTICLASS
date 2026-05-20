from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=True)
    image_path      = Column(String, nullable=True)
    predicted_class = Column(String, nullable=False)
    confidence      = Column(Float, nullable=False)
    created_at      = Column(DateTime, server_default=func.now())

    user            = relationship("User", back_populates="predictions")
