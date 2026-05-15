from datetime import datetime, timedelta
import os
import bcrypt

from fastapi import Depends, HTTPException, Request
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole


SECRET_KEY = os.getenv("SECRET_KEY", "changeme")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60


# --- Password helpers ---

def hash_password(plain: str) -> str:
    hashed = bcrypt.hashpw(
        plain.encode("utf-8"),
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


def verify_password(
    plain: str,
    hashed: str
) -> bool:

    return bcrypt.checkpw(
        plain.encode("utf-8"),
        hashed.encode("utf-8")
    )


# --- JWT helpers ---

def create_token(data: dict) -> str:
    payload = data.copy()

    payload["exp"] = (
        datetime.utcnow() +
        timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    )

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# --- Token extraction from cookies only ---

def get_token(request: Request) -> str:
    token = request.cookies.get("token")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated"
        )

    return token


# --- Current authenticated user ---

def get_current_user(
    token: str = Depends(get_token),
    db: Session = Depends(get_db)
) -> User:

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    user = (
        db.query(User)
        .filter(User.id == int(user_id))
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


# --- Optional user dependency ---

def get_optional_user(
    request: Request,
    db: Session = Depends(get_db)
):

    token = request.cookies.get("token")

    if not token:
        return None

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            return None

        return (
            db.query(User)
            .filter(User.id == int(user_id))
            .first()
        )

    except JWTError:
        return None


# --- RBAC guards ---

def require_role(*roles: UserRole):

    def guard(
        user: User = Depends(get_current_user)
    ) -> User:

        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="Forbidden"
            )

        return user

    return guard


require_admin = require_role(UserRole.admin)

require_registered = require_role(
    UserRole.admin,
    UserRole.registered
)