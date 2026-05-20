# app/seed.py
import os
from app.database import SessionLocal
from app.models import User, UserRole
from app.auth import hash_password

def seed_admin():
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.role == UserRole.admin).first()
        if existing:
            print("✓ Admin already exists, skipping seed")
            return

        email = os.getenv("FIRST_ADMIN_EMAIL")
        username = os.getenv("FIRST_ADMIN_USERNAME")
        password = os.getenv("FIRST_ADMIN_PASS")
        if not email or not username or not password:
            print(
                "✗ Missing seed values"
            )
            return

        admin = User(
            email=email,
            username=username,
            hashed_password=hash_password(password),
            role=UserRole.admin,
        )
        db.add(admin)
        db.commit()
        print("✓ Admin user seeded successfully")
    except Exception as e:
        db.rollback()
        print(f"✗ Seed failed: {e}")
    finally:
        db.close()