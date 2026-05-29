import json
import math
import os
import shutil
from datetime import datetime
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import MODEL_OUTPUT_DIR
from app.database import get_db, SessionLocal
from app.auth import require_admin
from app.models import TrainingRun, TrainingStatus, User
from app.storage import TRAINING_DIR, TEST_DIR

router = APIRouter(prefix="/admin/training", tags=["training"])

ARTIFACT_WHITELIST = {"grafica_precision.png", "grafica_perdida.png"}


class StartTrainingRequest(BaseModel):
    selected_classes: List[str]


def _do_training(run_id: int, selected_classes: list[str]) -> None:
    """Background thread: runs training and updates the TrainingRun row."""
    from model.train import run_training
    from model.predict import reset_model

    db = SessionLocal()
    try:
        run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
        if run is None:
            return
        run.status     = TrainingStatus.running
        run.started_at = datetime.utcnow()
        db.commit()

        run_output_dir = os.path.join(MODEL_OUTPUT_DIR, f"run_{run_id}")
        os.makedirs(run_output_dir, exist_ok=True)

        result = run_training(
            dataset_dir=str(TRAINING_DIR),
            output_dir=run_output_dir,
            test_dir=str(TEST_DIR),
            selected_classes=selected_classes,
        )

        # Copy model + labels to global output dir for backward compat with /predict
        shutil.copy2(
            os.path.join(run_output_dir, "modelo_entrenado.h5"),
            os.path.join(MODEL_OUTPUT_DIR, "modelo_entrenado.h5"),
        )
        shutil.copy2(
            os.path.join(run_output_dir, "labels.json"),
            os.path.join(MODEL_OUTPUT_DIR, "labels.json"),
        )

        run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
        if run is None:
            return
        run.status            = TrainingStatus.done
        run.finished_at       = datetime.utcnow()
        run.model_output_path = run_output_dir
        run.accuracy          = result["accuracy"]
        run.loss              = result["loss"]
        run.epochs_run        = result["epochs_run"]
        db.commit()

        reset_model()

    except Exception:
        try:
            run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
            if run:
                run.status      = TrainingStatus.failed
                run.finished_at = datetime.utcnow()
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def _run_to_dict(run: TrainingRun, db: Session) -> dict:
    triggered_user = db.query(User).filter(User.id == run.triggered_by).first()
    return {
        "id":                    run.id,
        "status":                run.status,
        "started_at":            run.started_at.isoformat()  if run.started_at  else None,
        "finished_at":           run.finished_at.isoformat() if run.finished_at else None,
        "created_at":            run.created_at.isoformat()  if run.created_at  else None,
        "model_output_path":     run.model_output_path,
        "selected_classes":      json.loads(run.selected_classes) if run.selected_classes else [],
        "accuracy":              run.accuracy,
        "loss":                  run.loss,
        "epochs_run":            run.epochs_run,
        "triggered_by_username": triggered_user.username if triggered_user else "unknown",
    }


@router.post("/run")
def start_training(
    body:             StartTrainingRequest,
    background_tasks: BackgroundTasks,
    db:               Session = Depends(get_db),
    user:             User    = Depends(require_admin),
):
    if len(body.selected_classes) < 2:
        raise HTTPException(status_code=422, detail="At least 2 classes must be selected")

    active = (
        db.query(TrainingRun)
        .filter(TrainingRun.status.in_([TrainingStatus.pending, TrainingStatus.running]))
        .first()
    )
    if active:
        raise HTTPException(status_code=409, detail="A training run is already in progress")

    run = TrainingRun(
        triggered_by=user.id,
        status=TrainingStatus.pending,
        selected_classes=json.dumps(body.selected_classes),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(_do_training, run.id, body.selected_classes)
    return {"id": run.id, "status": run.status}


@router.get("/runs")
def list_runs(
    page:  int     = 1,
    limit: int     = 10,
    db:    Session = Depends(get_db),
    user:  User    = Depends(require_admin),
):
    offset = (page - 1) * limit
    total  = db.query(TrainingRun).count()
    runs   = (
        db.query(TrainingRun)
        .order_by(TrainingRun.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    items = [_run_to_dict(r, db) for r in runs]
    return {"items": items, "total": total, "page": page, "pages": max(1, math.ceil(total / limit))}


@router.get("/runs/{run_id}")
def get_run(
    run_id: int,
    db:     Session = Depends(get_db),
    user:   User    = Depends(require_admin),
):
    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return _run_to_dict(run, db)


@router.get("/runs/{run_id}/artifact/{filename}")
def get_artifact(
    run_id:   int,
    filename: str,
    db:       Session = Depends(get_db),
    user:     User    = Depends(require_admin),
):
    if filename not in ARTIFACT_WHITELIST:
        raise HTTPException(status_code=400, detail="Artifact not allowed")

    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run or not run.model_output_path:
        raise HTTPException(status_code=404, detail="Run or output path not found")

    path = os.path.join(run.model_output_path, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Artifact not found")

    return FileResponse(path, media_type="image/png")


@router.post("/runs/{run_id}/predict")
async def predict_with_run(
    run_id: int,
    file:   UploadFile = File(...),
    db:     Session    = Depends(get_db),
    user:   User       = Depends(require_admin),
):
    from model.predict import predict_with_model

    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != TrainingStatus.done:
        raise HTTPException(status_code=409, detail="Run not completed successfully")
    if not run.model_output_path:
        raise HTTPException(status_code=404, detail="No model output path stored")

    contents = await file.read()
    try:
        predicted_class, confidence = predict_with_model(run.model_output_path, contents)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {e}")

    return {"predicted_class": predicted_class, "confidence": confidence}


@router.get("/runs/{run_id}/confusion-matrix")
def get_confusion_matrix(
    run_id: int,
    db:     Session = Depends(get_db),
    user:   User    = Depends(require_admin),
):
    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run or not run.model_output_path:
        raise HTTPException(status_code=404, detail="Run not found")

    path = os.path.join(run.model_output_path, "confusion_matrix.json")
    if not os.path.exists(path):
        return {"available": False}

    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {"available": True, "data": data}


@router.get("/runs/{run_id}/per-class-metrics")
def get_per_class_metrics(
    run_id: int,
    db:     Session = Depends(get_db),
    user:   User    = Depends(require_admin),
):
    run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
    if not run or not run.model_output_path:
        raise HTTPException(status_code=404, detail="Run not found")

    path = os.path.join(run.model_output_path, "per_class_metrics.json")
    if not os.path.exists(path):
        return {"available": False}

    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {"available": True, "data": data}
