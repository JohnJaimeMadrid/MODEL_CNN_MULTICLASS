import json
import math
import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import require_registered
from app.database import get_db
from app.models import Prediction, TrainingRun, TrainingStatus, User

router = APIRouter(prefix="/models", tags=["models"])

ARTIFACT_WHITELIST = {"grafica_precision.png", "grafica_perdida.png"}


def _run_to_dict(run: TrainingRun) -> dict:
    return {
        "id":               run.id,
        "accuracy":         run.accuracy,
        "loss":             run.loss,
        "epochs_run":       run.epochs_run,
        "selected_classes": json.loads(run.selected_classes) if run.selected_classes else [],
        "finished_at":      run.finished_at.isoformat() if run.finished_at else None,
    }


@router.get("")
def list_models(
    db:   Session = Depends(get_db),
    user: User    = Depends(require_registered),
):
    runs = (
        db.query(TrainingRun)
        .filter(TrainingRun.status == TrainingStatus.done)
        .order_by(TrainingRun.id.desc())
        .all()
    )
    return {"items": [_run_to_dict(r) for r in runs]}


@router.post("/{run_id}/predict")
async def predict_with_run(
    run_id: int,
    file:   UploadFile = File(...),
    db:     Session    = Depends(get_db),
    user:   User       = Depends(require_registered),
):
    from model.predict import predict_with_model

    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Model not found")
    if run.status != TrainingStatus.done:
        raise HTTPException(status_code=409, detail="Model not ready")
    if not run.model_output_path:
        raise HTTPException(status_code=404, detail="Model output path missing")

    contents = await file.read()
    try:
        result = predict_with_model(run.model_output_path, contents)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {e}")

    db.add(Prediction(
        user_id=user.id,
        predicted_class=result["predicted_class"],
        confidence=result["confidence"],
    ))
    db.commit()

    return result


@router.get("/{run_id}/artifact/{filename}")
def get_artifact(
    run_id:   int,
    filename: str,
    db:       Session = Depends(get_db),
    user:     User    = Depends(require_registered),
):
    if filename not in ARTIFACT_WHITELIST:
        raise HTTPException(status_code=400, detail="Artifact not allowed")

    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run or not run.model_output_path:
        raise HTTPException(status_code=404, detail="Run not found")

    path = os.path.join(run.model_output_path, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Artifact not found")

    return FileResponse(path, media_type="image/png")
