# app/main.py
from fastapi import FastAPI, Depends
from app.database import Base, engine
from app import models  # import so Base knows about all models
from app.database import get_db
from sqlalchemy import text
from sqlalchemy.orm import Session

app = FastAPI()

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)  # creates tables if they don't exist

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