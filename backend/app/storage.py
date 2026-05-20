from pathlib import Path
from app.config import DATASET_ROOT

TRAINING_DIR = DATASET_ROOT / "training"
TEST_DIR     = DATASET_ROOT / "test"


def training_folder(name: str) -> Path:
    return TRAINING_DIR / name


def test_folder(name: str) -> Path:
    return TEST_DIR / name
