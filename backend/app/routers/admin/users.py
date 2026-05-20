from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import User, UserRole
from app.auth import require_admin
from app.schemas.users import UserRoleUpdate

router = APIRouter(prefix="/admin/users", tags=["users"])


def _get_user_or_404(user_id: int, db: Session) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# --- List users ---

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


# --- Role stats for sidebar ---

@router.get("/stats")
def user_stats(
    db:    Session = Depends(get_db),
    actor          = Depends(require_admin),
):
    total     = db.query(User).count()
    admin_ct  = db.query(User).filter(User.role == UserRole.admin).count()
    reg_ct    = db.query(User).filter(User.role == UserRole.registered).count()
    guest_ct  = db.query(User).filter(User.role == UserRole.guest).count()

    return {
        "total":      total,
        "admin":      admin_ct,
        "registered": reg_ct,
        "guest":      guest_ct,
    }


# --- Update role ---

@router.patch("/{user_id}")
def update_role(
    user_id: int,
    body:    UserRoleUpdate,
    db:      Session = Depends(get_db),
    actor            = Depends(require_admin),
):
    if user_id == actor.id:
        raise HTTPException(status_code=400, detail="Cannot change your own role")

    target = _get_user_or_404(user_id, db)
    target.role = body.role  # type: ignore
    db.commit()
    db.refresh(target)

    return {"id": target.id, "role": target.role.value}


# --- Delete user ---

@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    db:      Session = Depends(get_db),
    actor            = Depends(require_admin),
):
    if user_id == actor.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")

    target = _get_user_or_404(user_id, db)

    # Prevent deleting the last admin
    if target.role == UserRole.admin:
        admin_count = db.query(User).filter(User.role == UserRole.admin).count()
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Cannot delete the only admin account")

    db.delete(target)
    db.commit()
    return JSONResponse(status_code=204, content=None)
