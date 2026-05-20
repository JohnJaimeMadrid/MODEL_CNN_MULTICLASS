# app/main.py
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

from fastapi import Depends, FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app import models  # import so Base knows about all models
from app.database import get_db
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.routers import auth, pages
from app.routers.admin import admin, classes, data, models
from app.seed import seed_admin

app = FastAPI()

_static_dir  = Path(__file__).resolve().parent.parent / "static"
_dataset_dir = Path(__file__).resolve().parent.parent / "dataset"
app.mount("/static",  StaticFiles(directory=str(_static_dir)),  name="static")
app.mount("/dataset", StaticFiles(directory=str(_dataset_dir)), name="dataset")

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(pages.router)
app.include_router(classes.router)
app.include_router(data.router)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine, checkfirst=True)  # creates tables if they don't exist
    seed_admin()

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