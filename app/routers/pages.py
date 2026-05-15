from pathlib import Path
from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.auth import get_current_user
from app.models import User, UserRole

router = APIRouter(tags=["pages"])
# Templates route
_templates_dir = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    user: User = Depends(get_current_user)
):
    if cast(UserRole, user.role) == UserRole.admin:
        return RedirectResponse(
            "/admin/panel",
            status_code=302
        )

    return templates.TemplateResponse(
        request,
        "dashboard.html"
    )