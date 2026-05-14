from pathlib import Path
from typing import cast
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole
from app.routers.pages import get_optional_user

router = APIRouter(prefix="/admin", tags=["admin"])

# Admin templates
_templates_dir = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))

@router.get("/panel")
def panel(request: Request, user: User = Depends(get_optional_user)):
    if not user:
        return RedirectResponse("/auth/login", status_code=302)
    if cast(UserRole, user.role) != UserRole.admin:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request, "admin/panel.html")

@router.get("/classes")
def classes(request: Request, user: User = Depends(get_optional_user)):
    if not user:
        return RedirectResponse("/auth/login", status_code=302)
    if cast(UserRole, user.role) != UserRole.admin:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request, "admin/management/classes.html")

@router.get("/data")
def data(request: Request, user: User = Depends(get_optional_user)):
    if not user:
        return RedirectResponse("/auth/login", status_code=302)
    if cast(UserRole, user.role) != UserRole.admin:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request, "admin/management/data.html")

@router.get("/models")
def models(request: Request, user: User = Depends(get_optional_user)):
    if not user:
        return RedirectResponse("/auth/login", status_code=302)
    if cast(UserRole, user.role) != UserRole.admin:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request, "admin/management/models.html")