import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ImageClass, TrainingImage
from app.auth import require_admin
from app.storage import TRAINING_DIR

router = APIRouter(prefix="/admin/data", tags=["data"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"}


def _get_class_or_404(class_id: int, db: Session) -> ImageClass:
    cls = db.query(ImageClass).filter(ImageClass.id == class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    return cls


def _to_url(path: str) -> str:
    return "/" + path.replace("\\", "/")


# --- List images ---

@router.get("/")
def list_images(
    class_id: int     = Query(...),
    page:     int     = Query(1, ge=1),
    limit:    int     = Query(20, ge=1, le=100),
    db:       Session = Depends(get_db),
    user              = Depends(require_admin),
):
    _get_class_or_404(class_id, db)
    query = db.query(TrainingImage).filter(TrainingImage.class_id == class_id).order_by(TrainingImage.id.desc())
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),
        "items": [
            {
                "id":          img.id,
                "image_url":   _to_url(img.image_path),
                "uploaded_at": img.uploaded_at.isoformat() if img.uploaded_at else None,
            }
            for img in items
        ],
    }


# --- Stats ---

@router.get("/stats/{class_id}")
def class_stats(
    class_id: int,
    db:       Session = Depends(get_db),
    user              = Depends(require_admin),
):
    cls   = _get_class_or_404(class_id, db)
    total = db.query(TrainingImage).filter(TrainingImage.class_id == class_id).count()

    return {
        "class_id":    class_id,
        "class_name":  cls.name,
        "total_count": total,
    }


# --- Upload images ---

@router.post("/upload", status_code=201)
async def upload_images(
    class_id: int              = Form(...),
    files:    list[UploadFile] = File(...),
    db:       Session          = Depends(get_db),
    user                       = Depends(require_admin),
):
    cls    = _get_class_or_404(class_id, db)
    folder = TRAINING_DIR / str(cls.name)
    folder.mkdir(parents=True, exist_ok=True)

    created = []
    for upload in files:
        ext = Path(upload.filename or "").suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            continue

        filename = f"{uuid.uuid4().hex}{ext}"
        dest     = folder / filename
        with dest.open("wb") as f:
            shutil.copyfileobj(upload.file, f)

        stored_path = str(dest).replace("\\", "/")
        img = TrainingImage(class_id=class_id, image_path=stored_path, uploaded_by=user.id)
        db.add(img)
        db.flush()
        created.append({"id": img.id, "image_url": _to_url(stored_path)})

    db.commit()
    return {"uploaded": len(created), "items": created}


# --- Delete one image ---

@router.delete("/{image_id}", status_code=204)
def delete_image(
    image_id: int,
    db:       Session = Depends(get_db),
    user              = Depends(require_admin),
):
    img = db.query(TrainingImage).filter(TrainingImage.id == image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")

    path = Path(img.image_path)
    if path.exists():
        path.unlink()

    db.delete(img)
    db.commit()
    return JSONResponse(status_code=204, content=None)
