from datetime import datetime
from pydantic import BaseModel
from app.models import UserRole


class UserRoleUpdate(BaseModel):
    role: UserRole


class EncryptedBody(BaseModel):
    ciphertext: str
    iv: str


class AdminUserOut(BaseModel):
    id:         int
    username:   str
    email:      str | None
    role:       UserRole
    created_at: datetime | None
