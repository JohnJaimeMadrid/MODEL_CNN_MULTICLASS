import os
from pathlib import Path

SECRET_KEY           = os.getenv("SECRET_KEY", "changeme")
DATABASE_URL         = os.getenv("DATABASE_URL", "sqlite:///./db/CNN_Multiclass.db")
ALGORITHM            = "HS256"
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))
DATASET_ROOT         = Path(os.getenv("DATASET_ROOT", "dataset"))

# ── Directory layout ──────────────────────────────────────────────────────────
# backend/app/config.py  →  .parent = backend/app/
#                           .parent.parent = backend/
#                           .parent.parent.parent = project root
_HERE         = Path(__file__).resolve().parent      # backend/app/
_BACKEND_DIR  = _HERE.parent                          # backend/
_PROJECT_ROOT = _BACKEND_DIR.parent                   # project root

TEMPLATES_DIR    = str(_PROJECT_ROOT / "frontend" / "templates")
STATIC_DIR       = str(_PROJECT_ROOT / "frontend" / "static")
DATASET_DIR      = str(_PROJECT_ROOT / "dataset")
MODEL_OUTPUT_DIR = str(_BACKEND_DIR  / "model"    / "output")
