from pathlib import Path
from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.auth import get_current_user
from app.database import get_db
from app.models import User, UserRole

router    = APIRouter(tags=["pages"])
# Templates route
_templates_dir = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))



def get_optional_user(request: Request, db = Depends(get_db)):
    token = request.cookies.get("token")    # read from cookie instead of header
    if not token:
        return None
    try:
        return get_current_user(token=token, db=db)
    except:
        return None

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: User = Depends(get_optional_user)):
    if not user:
        return RedirectResponse("/auth/login", status_code=302)

    # Redirection based on stablished RBAC
    if cast(UserRole, user.role) == UserRole.admin:
        return RedirectResponse("/admin/panel", status_code=302)
    
    return templates.TemplateResponse(request, "dashboard.html")
