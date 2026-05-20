from typing import cast
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.models import User
from app.schemas import UserRegister, UserLogin, TokenResponse
from app.auth import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

templates = Jinja2Templates(directory=TEMPLATES_DIR)

# --- Template routes ---

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")

@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html")

@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "username": user.username, "role": user.role}

@router.get("/logout")
def logout():
    response = RedirectResponse("/auth/login", status_code=302)
    response.delete_cookie("token")
    return response

# --- API routes ---

@router.post("/register", response_model=TokenResponse)
def register(body: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email           = body.email,
        username        = body.username,
        hashed_password = hash_password(body.password),
        role            = "registered"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token({"sub": str(user.id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "role": user.role}

@router.post("/login")
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or user.hashed_password is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(body.password, cast(str, user.hashed_password)):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token    = create_token({"sub": str(user.id), "role": user.role.value})
    response = JSONResponse({"ok": True})
    response.set_cookie(
        key      = "token",
        value    = token,
        secure   = True,
        httponly = True,     # JS cannot read it — XSS protection
        samesite = "lax",    # CSRF protection
        max_age  = 3600      # 1 hour, matches token expiry
    )
    return response