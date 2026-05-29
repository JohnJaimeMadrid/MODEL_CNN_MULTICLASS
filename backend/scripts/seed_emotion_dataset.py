"""
Seed script: download msambare/fer2013 from Kaggle and populate
the project's dataset directory + SQLite database.

The FER2013 dataset is folder-organized:
  train/{class}/*.jpg   and   test/{class}/*.jpg

Requirements:
  - kaggle.json at %USERPROFILE%\\.kaggle\\kaggle.json
    (either {"username":..., "key":...} JSON  OR  raw KGAT_... bearer token)
  - pip install kaggle pandas tqdm pillow

Run from the project root:
  $env:PYTHONPATH = "backend"
  python backend/scripts/seed_emotion_dataset.py
"""

import sys
import os
import json
from pathlib import Path

# ── path bootstrap ────────────────────────────────────────────────────────────
_SCRIPT_DIR   = Path(__file__).resolve().parent
_BACKEND_DIR  = _SCRIPT_DIR.parent
_PROJECT_ROOT = _BACKEND_DIR.parent

if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

os.chdir(_PROJECT_ROOT)

# ── kaggle credentials setup (must happen BEFORE importing kaggle) ────────────
_KAGGLE_JSON = Path.home() / ".kaggle" / "kaggle.json"

def _setup_kaggle_auth():
    # Already set externally (e.g. Dokploy env var) — nothing to do
    if os.environ.get("KAGGLE_API_TOKEN") or (
        os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")
    ):
        return

    if not _KAGGLE_JSON.exists():
        raise FileNotFoundError(
            f"Kaggle credentials not found at {_KAGGLE_JSON}.\n"
            "Set KAGGLE_API_TOKEN env var or place kaggle.json at that path."
        )
    raw = _KAGGLE_JSON.read_text().strip()
    if raw.startswith("KGAT_"):
        os.environ["KAGGLE_API_TOKEN"] = raw
        return
    try:
        data = json.loads(raw)
        os.environ["KAGGLE_USERNAME"] = data["username"]
        os.environ["KAGGLE_KEY"] = data["key"]
        return
    except (json.JSONDecodeError, KeyError):
        pass
    raise ValueError("Unrecognised kaggle.json format — expected JSON {username, key} or raw KGAT_... token.")

_setup_kaggle_auth()

# ── imports ───────────────────────────────────────────────────────────────────
import shutil
import tempfile
from uuid import uuid4
from PIL import Image
from tqdm import tqdm
from kaggle.api.kaggle_api_extended import KaggleApi

from app.database import SessionLocal, Base, engine
from app.models.image_class import ImageClass
from app.models.images import TrainingImage, TestImage
from app.storage import training_folder, test_folder

# ── constants ─────────────────────────────────────────────────────────────────
DATASET_SLUG = "msambare/fer2013"

# Maps FER2013 folder names (lowercase) → canonical class name (title-case)
EMOTION_FOLDER_MAP = {
    "angry":    "Angry",
    "disgust":  "Disgust",
    "fear":     "Fear",
    "happy":    "Happy",
    "sad":      "Sad",
    "surprise": "Surprise",
    "neutral":  "Neutral",
}

BATCH_SIZE = 500


# ── download ──────────────────────────────────────────────────────────────────

def download_dataset(dest_dir: Path) -> Path:
    """Download and extract FER2013; return the extraction root."""
    api = KaggleApi()
    api.authenticate()
    print(f"Downloading {DATASET_SLUG}...")
    api.dataset_download_files(DATASET_SLUG, path=str(dest_dir), unzip=True, quiet=False)
    return dest_dir


def find_split_dirs(root: Path):
    """Return (train_dir, test_dir) from the extracted dataset."""
    # FER2013 layout: root/train/{class}/ and root/test/{class}/
    train_dir = root / "train"
    test_dir  = root / "test"

    if not train_dir.exists():
        # Some versions use a single nested directory
        subdirs = [d for d in root.iterdir() if d.is_dir()]
        for sub in subdirs:
            if (sub / "train").exists():
                train_dir = sub / "train"
                test_dir  = sub / "test"
                break

    if not train_dir.exists():
        raise FileNotFoundError(f"Could not find 'train' directory inside {root}")

    return train_dir, test_dir


# ── DB helpers ────────────────────────────────────────────────────────────────

def ensure_classes(db, class_map: dict) -> dict:
    for name in EMOTION_FOLDER_MAP.values():
        existing = db.query(ImageClass).filter(ImageClass.name == name).first()
        if existing:
            class_map[name] = existing
            print(f"  [skip] '{name}' already exists (id={existing.id})")
            continue
        cls = ImageClass(name=name)
        db.add(cls)
        db.commit()
        db.refresh(cls)
        class_map[name] = cls
        training_folder(name).mkdir(parents=True, exist_ok=True)
        test_folder(name).mkdir(parents=True, exist_ok=True)
        print(f"  [created] '{name}' (id={cls.id})")
    return class_map


def seed_split(db, split_dir: Path, class_map: dict, is_training: bool) -> dict:
    """Copy images from one FER2013 split into the project dataset. Returns counts."""
    counts = {name: 0 for name in EMOTION_FOLDER_MAP.values()}
    Model = TrainingImage if is_training else TestImage
    folder_fn = training_folder if is_training else test_folder
    split_label = "training" if is_training else "test"

    # Collect all (src_path, class_name) pairs
    tasks = []
    for fer_folder_name, class_name in EMOTION_FOLDER_MAP.items():
        src_dir = split_dir / fer_folder_name
        if not src_dir.exists():
            print(f"  [warn] {split_label}/{fer_folder_name}/ not found, skipping")
            continue

        # Skip if already seeded
        cls = class_map[class_name]
        already = (
            db.query(TrainingImage).filter(TrainingImage.class_id == cls.id).count()
            if is_training
            else db.query(TestImage).filter(TestImage.class_id == cls.id).count()
        )
        if already > 0:
            print(f"  [skip] {split_label}/{class_name} already has {already} images")
            counts[class_name] = already
            continue

        for img_file in src_dir.iterdir():
            if img_file.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}:
                tasks.append((img_file, class_name))

    if not tasks:
        return counts

    pending = []
    for src_path, class_name in tqdm(tasks, desc=f"Copying {split_label}"):
        cls = class_map[class_name]
        dest_folder = folder_fn(class_name)
        filename = f"{uuid4().hex}.jpg"
        dest_path = dest_folder / filename

        # Open → ensure RGB → save (handles grayscale FER2013 images)
        img = Image.open(src_path).convert("RGB")
        img.save(dest_path, format="JPEG", quality=95)

        rel_path = str(dest_path).replace("\\", "/")
        pending.append(Model(class_id=cls.id, image_path=rel_path, uploaded_by=None))
        counts[class_name] += 1

        if len(pending) >= BATCH_SIZE:
            db.add_all(pending)
            db.commit()
            pending.clear()

    if pending:
        db.add_all(pending)
        db.commit()

    return counts


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("Ensuring database tables exist...")
    Base.metadata.create_all(bind=engine)

    tmp_dir = Path(tempfile.mkdtemp(prefix="fer2013_"))
    try:
        dataset_root = download_dataset(tmp_dir)
        train_dir, test_dir = find_split_dirs(dataset_root)
        print(f"Train dir : {train_dir}")
        print(f"Test dir  : {test_dir}")

        db = SessionLocal()
        try:
            print("\nCreating emotion classes...")
            class_map: dict = {}
            ensure_classes(db, class_map)

            print("\nSeeding training images...")
            train_counts = seed_split(db, train_dir, class_map, is_training=True)

            print("\nSeeding test images...")
            test_counts = seed_split(db, test_dir, class_map, is_training=False)
        finally:
            db.close()

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("\n-- Summary ----------------------------------------------")
    for name in EMOTION_FOLDER_MAP.values():
        print(f"  {name:<10} — {train_counts.get(name, 0):>5} training, {test_counts.get(name, 0):>5} test")
    print("Done.")


if __name__ == "__main__":
    main()
