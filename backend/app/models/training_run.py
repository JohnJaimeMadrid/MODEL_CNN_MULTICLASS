import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.database import Base


class TrainingStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done    = "done"
    failed  = "failed"


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id:                Mapped[int]                = mapped_column(primary_key=True, index=True)
    triggered_by:      Mapped[int]                = mapped_column(ForeignKey("users.id"))
    status:            Mapped[TrainingStatus]     = mapped_column(Enum(TrainingStatus), default=TrainingStatus.pending)
    model_output_path: Mapped[Optional[str]]      = mapped_column(String,  nullable=True, default=None)
    selected_classes:  Mapped[Optional[str]]      = mapped_column(String,  nullable=True, default=None)
    accuracy:          Mapped[Optional[float]]    = mapped_column(Float,   nullable=True, default=None)
    loss:              Mapped[Optional[float]]    = mapped_column(Float,   nullable=True, default=None)
    epochs_run:        Mapped[Optional[int]]      = mapped_column(Integer, nullable=True, default=None)
    started_at:        Mapped[Optional[datetime]] = mapped_column(nullable=True, default=None)
    finished_at:       Mapped[Optional[datetime]] = mapped_column(nullable=True, default=None)
    created_at:        Mapped[datetime]           = mapped_column(server_default=func.now())
