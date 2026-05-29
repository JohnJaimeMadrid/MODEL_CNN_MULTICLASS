# app/main.py
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env", override=False)

from fastapi import Depends, FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
import app.models  # registers all models with Base
from app.database import get_db
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.config import STATIC_DIR, DATASET_DIR
from app.routers import auth, pages, predict, models
from app.routers.admin import admin, classes, data, training, users
from app.seed import seed_admin
from app.models import TrainingRun, TrainingStatus

app = FastAPI()

app.mount("/static",  StaticFiles(directory=STATIC_DIR),  name="static")
app.mount("/dataset", StaticFiles(directory=DATASET_DIR), name="dataset")

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(pages.router)
app.include_router(predict.router)
app.include_router(models.router)
app.include_router(classes.router)
app.include_router(data.router)
app.include_router(training.router)
app.include_router(users.router)

_MIGRATIONS = [
    "ALTER TABLE training_runs ADD COLUMN selected_classes TEXT",
    "ALTER TABLE training_runs ADD COLUMN accuracy REAL",
    "ALTER TABLE training_runs ADD COLUMN loss REAL",
    "ALTER TABLE training_runs ADD COLUMN epochs_run INTEGER",
]

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine, checkfirst=True)
    with engine.connect() as conn:
        for stmt in _MIGRATIONS:
            try:
                conn.execute(text(stmt))
                conn.commit()
            except Exception:
                pass
    seed_admin()
    # Reset training runs left in pending/running state by a previous container crash.
    from app.database import SessionLocal
    with SessionLocal() as db:
        stuck = db.query(TrainingRun).filter(
            TrainingRun.status.in_([TrainingStatus.pending, TrainingStatus.running])
        ).all()
        if stuck:
            for run in stuck:
                run.status = TrainingStatus.failed
                run.finished_at = datetime.utcnow()
            db.commit()

@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))   # cheapest possible DB query
        db_status = "ok"
    except Exception:
        db_status = "unreachable"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "db": db_status,
    }

@app.get("/")
def root():
    return RedirectResponse(url="/auth/login")