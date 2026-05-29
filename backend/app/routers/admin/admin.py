from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from app.config import TEMPLATES_DIR, SECRET_KEY
from app.crypto import get_form_key_b64
from app.models import User
from app.auth import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])

templates = Jinja2Templates(directory=TEMPLATES_DIR)

@router.get("/panel")
def panel(
    request: Request, 
    user: User      = Depends(require_admin)
):
    return templates.TemplateResponse(request, "admin/panel.html")

@router.get("/classes")
def classes(request: Request, user: User = Depends(require_admin)):
    return templates.TemplateResponse(request, "admin/management/classes.html")

@router.get("/data")
def data(request: Request, user: User = Depends(require_admin)):
    return templates.TemplateResponse(request, "admin/management/data.html")

@router.get("/models")
def models(request: Request, user: User = Depends(require_admin)):
    return templates.TemplateResponse(request, "admin/management/models.html")

@router.get("/models/{run_id}")
def model_detail(run_id: int, request: Request, user: User = Depends(require_admin)):
    return templates.TemplateResponse(request, "admin/management/model_detail.html", {"run_id": run_id})

@router.get("/users")
def users(request: Request, user: User = Depends(require_admin)):
    return templates.TemplateResponse(request, "admin/management/users.html", {
        "form_key": get_form_key_b64(SECRET_KEY)
    })