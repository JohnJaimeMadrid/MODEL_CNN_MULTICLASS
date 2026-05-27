from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole
from app.auth import require_admin
from app.schemas.users import EncryptedBody
from app.config import SECRET_KEY
from app.crypto import decrypt_form_payload

router = APIRouter(prefix="/admin/users", tags=["users"])


def _get_user_or_404(user_id: int, db: Session) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/")
def list_users(
    search: str     = Query("", description="Filter by username or email"),
    page:   int     = Query(1, ge=1),
    limit:  int     = Query(10, ge=1, le=100),
    db:     Session = Depends(get_db),
    actor           = Depends(require_admin),
):
    query = db.query(User)
    if search:
        query = query.filter(
            User.username.ilike(f"%{search}%") | User.email.ilike(f"%{search}%")
        )

    total   = query.count()
    results = query.order_by(User.id).offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),
        "items": [
            {
                "id":         u.id,
                "username":   u.username,
                "email":      u.email,
                "role":       u.role.value,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in results
        ],
    }


@router.get("/stats")
def user_stats(
    db:    Session = Depends(get_db),
    actor          = Depends(require_admin),
):
    total    = db.query(User).count()
    admin_ct = db.query(User).filter(User.role == UserRole.admin).count()
    reg_ct   = db.query(User).filter(User.role == UserRole.registered).count()
    guest_ct = db.query(User).filter(User.role == UserRole.guest).count()

    return {
        "total":      total,
        "admin":      admin_ct,
        "registered": reg_ct,
        "guest":      guest_ct,
    }


@router.patch("/{user_id}")
def update_role(
    user_id: int,
    body:    EncryptedBody,
    db:      Session = Depends(get_db),
    actor            = Depends(require_admin),
):
    if user_id == actor.id:
        raise HTTPException(status_code=400, detail="Cannot change your own role")

    try:
        data = decrypt_form_payload(body.ciphertext, body.iv, SECRET_KEY)
        role = UserRole(data["role"])
    except Exception:
        raise HTTPException(status_code=422, detail="Invalid encrypted payload")

    target = _get_user_or_404(user_id, db)
    target.role = role  # type: ignore
    db.commit()
    db.refresh(target)

    return {"id": target.id, "role": target.role.value}
