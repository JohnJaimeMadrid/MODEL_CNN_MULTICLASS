from pathlib import Path
from typing import cast
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from app.models import User, UserRole
from app.routers.pages import get_optional_user
from app.auth import require_admin

router = APIRouter(prefix="/admin/classes", tags=["classes"])



