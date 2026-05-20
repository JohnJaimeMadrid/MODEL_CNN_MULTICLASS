import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_optional_user, require_registered
from app.models import Prediction, User

router = APIRouter(prefix="/predict", tags=["predict"])


@router.post("")
async def predict(
    file: UploadFile = File(...),
    db:   Session    = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    from model.predict import predict_image

    contents = await file.read()
    try:
        predicted_class, confidence = predict_image(contents)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="No trained model available. Ask an admin to train one first.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {e}")

    if user:
        db.add(Prediction(user_id=user.id, predicted_class=predicted_class, confidence=confidence))
        db.commit()

    return {"predicted_class": predicted_class, "confidence": confidence}


@router.get("/history")
def prediction_history(
    page:  int     = 1,
    limit: int     = 10,
    db:    Session = Depends(get_db),
    user:  User    = Depends(require_registered),
):
    offset = (page - 1) * limit
    total  = db.query(Prediction).filter(Prediction.user_id == user.id).count()
    rows   = (
        db.query(Prediction)
        .filter(Prediction.user_id == user.id)
        .order_by(Prediction.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    items = [
        {
            "id":              p.id,
            "predicted_class": p.predicted_class,
            "confidence":      p.confidence,
            "created_at":      p.created_at.isoformat() if p.created_at else None,
        }
        for p in rows
    ]
    return {"items": items, "total": total, "page": page, "pages": max(1, math.ceil(total / limit))}
