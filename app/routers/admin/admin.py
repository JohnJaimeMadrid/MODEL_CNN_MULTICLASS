from pathlib import Path
from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from app.models import User
from app.auth import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])

# Admin templates
_templates_dir = Path(__file__).resolve().parent.parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))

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