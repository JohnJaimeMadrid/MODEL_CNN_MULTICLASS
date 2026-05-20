import enum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from app.database import Base


class TrainingStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done    = "done"
    failed  = "failed"


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id                = Column(Integer, primary_key=True, index=True)
    triggered_by      = Column(Integer, ForeignKey("users.id"), nullable=False)
    status            = Column(Enum(TrainingStatus), default=TrainingStatus.pending)
    model_output_path = Column(String, nullable=True)
    started_at        = Column(DateTime, nullable=True)
    finished_at       = Column(DateTime, nullable=True)
    created_at        = Column(DateTime, server_default=func.now())
