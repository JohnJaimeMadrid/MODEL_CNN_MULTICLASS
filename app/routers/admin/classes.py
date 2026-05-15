from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import cast
from app.database import get_db
from app.models import ImageClass, TrainingImage
from app.auth import require_admin
from app.schemas import ClassCreate, ClassUpdate
import os, shutil

router = APIRouter(prefix="/admin/classes", tags=["classes"])

TRAINING_DIR = Path("dataset/training")
TEST_DIR = Path("dataset/test")

# --- Helpers ---

def get_class_or_404(class_id: int, db: Session) -> ImageClass:
    cls = db.query(ImageClass).filter(ImageClass.id == class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    return cls

def training_folder(name: str) -> Path:
    return TRAINING_DIR / name

def test_folder(name: str) -> Path:
    return TEST_DIR / name

# --- Endpoints ---

@router.get("/")
def list_classes(
    search: str          = Query("", description="Filter by name"),
    page:   int          = Query(1, ge=1),
    limit:  int          = Query(10, ge=1, le=100),
    db:     Session      = Depends(get_db),
    user                 = Depends(require_admin)
):
    offset = (page - 1) * limit

    query = db.query(
        ImageClass,
        func.count(TrainingImage.id).label("image_count")
    ).outerjoin(TrainingImage, TrainingImage.class_id == ImageClass.id)

    if search:
        query = query.filter(ImageClass.name.ilike(f"%{search}%"))

    total   = query.group_by(ImageClass.id).count()
    results = (
        query
        .group_by(ImageClass.id)
        .order_by(ImageClass.id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),   # ceiling division
        "items": [
            {
                "id":          cls.id,
                "name":        cls.name,
                "image_count": count,
                "created_at":  cls.created_at.isoformat() if cls.created_at else None
            }
            for cls, count in results
        ]
    }


@router.post("/", status_code=201)
def create_class(
    body: ClassCreate,
    db:   Session   = Depends(get_db),
    user            = Depends(require_admin)
):
    # Check duplicate
    existing = db.query(ImageClass).filter(ImageClass.name == body.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Class name already exists")

    # Create DB row
    cls = ImageClass(name=body.name)
    db.add(cls)
    db.commit()
    db.refresh(cls)

    # Create folder
    test = test_folder(body.name)
    test.mkdir(parents=True, exist_ok=True)
    training = training_folder(body.name)
    training.mkdir(parents=True, exist_ok=True)

    return {"id": cls.id, "name": cls.name}


@router.patch("/{class_id}")
def update_class(
    class_id: int,
    body:     ClassUpdate,
    db:       Session     = Depends(get_db),
    user                  = Depends(require_admin)
):
    cls = get_class_or_404(class_id, db)
    name = cast(str, cls.name);
    # Check name collision
    collision = db.query(ImageClass).filter(
        ImageClass.name == body.name,
        ImageClass.id   != class_id
    ).first()
    if collision:
        raise HTTPException(status_code=400, detail="Class name already exists")

    # Rename train folder
    old_train = training_folder(name)
    new_train = training_folder(body.name)

    if old_train.exists():
        old_train.rename(new_train)
    else:
        new_train.mkdir(parents=True, exist_ok=True)

    # Rename test folder
    old_test = test_folder(name)
    new_test = test_folder(body.name)

    if old_test.exists():
        old_test.rename(new_test)
    else:
        new_test.mkdir(parents=True, exist_ok=True)
    
    # Update DB
    cls.name = body.name #type: ignore
    db.commit()
    db.refresh(cls)

    return {"id": cls.id, "name": name}

@router.delete("/{class_id}", status_code=204)
def delete_class(
    class_id: int,
    db: Session = Depends(get_db),
    user = Depends(require_admin)
):
    cls = get_class_or_404(class_id, db)

    name = str(cls.name)

    folders = [
        training_folder(name),
        test_folder(name)
    ]

    for folder in folders:

        print("Deleting:", folder.resolve())

        try:
            if folder.exists():
                shutil.rmtree(folder)
                print("Deleted:", folder)

        except Exception as e:
            print("Delete failed:", e)

            raise HTTPException(
                status_code=500,
                detail=f"Failed deleting {folder}"
            )

    db.delete(cls)
    db.commit()

    return JSONResponse(
        status_code=204,
        content=None
    )