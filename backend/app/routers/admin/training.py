import math
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import MODEL_OUTPUT_DIR
from app.database import get_db, SessionLocal
from app.auth import require_admin
from app.models import TrainingRun, TrainingStatus, User
from app.storage import TRAINING_DIR

router = APIRouter(prefix="/admin/training", tags=["training"])


def _do_training(run_id: int) -> None:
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

        run_training(dataset_dir=str(TRAINING_DIR), output_dir=MODEL_OUTPUT_DIR)

        run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
        if run is None:
            return
        run.status            = TrainingStatus.done
        run.finished_at       = datetime.utcnow()
        run.model_output_path = MODEL_OUTPUT_DIR + "/modelo_entrenado.h5"
        db.commit()

        reset_model()

    except Exception:
        run = db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
        if run:
            run.status      = TrainingStatus.failed
            run.finished_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()


@router.post("/run")
def start_training(
    background_tasks: BackgroundTasks,
    db:   Session = Depends(get_db),
    user: User    = Depends(require_admin),
):
    active = (
        db.query(TrainingRun)
        .filter(TrainingRun.status.in_([TrainingStatus.pending, TrainingStatus.running]))
        .first()
    )
    if active:
        raise HTTPException(status_code=409, detail="A training run is already in progress")

    run = TrainingRun(triggered_by=user.id, status=TrainingStatus.pending)
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(_do_training, run.id)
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

    items = []
    for run in runs:
        triggered_user = db.query(User).filter(User.id == run.triggered_by).first()
        items.append({
            "id":                   run.id,
            "status":               run.status,
            "started_at":           run.started_at.isoformat()  if run.started_at  else None,
            "finished_at":          run.finished_at.isoformat() if run.finished_at else None,
            "created_at":           run.created_at.isoformat()  if run.created_at  else None,
            "model_output_path":    run.model_output_path,
            "triggered_by_username": triggered_user.username if triggered_user else "unknown",
        })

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

    triggered_user = db.query(User).filter(User.id == run.triggered_by).first()
    return {
        "id":                   run.id,
        "status":               run.status,
        "started_at":           run.started_at.isoformat()  if run.started_at  else None,
        "finished_at":          run.finished_at.isoformat() if run.finished_at else None,
        "created_at":           run.created_at.isoformat()  if run.created_at  else None,
        "model_output_path":    run.model_output_path,
        "triggered_by_username": triggered_user.username if triggered_user else "unknown",
    }
