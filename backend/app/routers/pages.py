from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.config import TEMPLATES_DIR
from app.auth import get_current_user
from app.models import User, UserRole

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory=TEMPLATES_DIR)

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


@router.get("/history", response_class=HTMLResponse)
def history(
    request: Request,
    user: User = Depends(get_current_user)
):
    return templates.TemplateResponse(request, "history.html")