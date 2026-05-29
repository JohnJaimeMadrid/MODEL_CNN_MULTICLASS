import json
import numpy as np
import tensorflow as tf
from pathlib import Path

_MODEL_DIR = Path(__file__).resolve().parent / "output"
_model     = None
_labels    = None


def _load() -> None:
    global _model, _labels
    model_path  = _MODEL_DIR / "modelo_entrenado.h5"
    labels_path = _MODEL_DIR / "labels.json"
    if not model_path.exists():
        raise FileNotFoundError(f"No trained model at {model_path}")
    if not labels_path.exists():
        raise FileNotFoundError(f"No labels file at {labels_path}")
    _model = tf.keras.models.load_model(str(model_path))
    with open(labels_path, encoding="utf-8") as f:
        _labels = json.load(f)


def reset_model() -> None:
    """Clear cached model so the next prediction reloads from disk."""
    global _model, _labels
    _model  = None
    _labels = None


def predict_with_model(model_dir: str, image_bytes: bytes) -> dict:
    """Load a specific run's model fresh (no caching) and return all class scores."""
    from pathlib import Path as _P
    dir_path    = _P(model_dir)
    model_path  = dir_path / "modelo_entrenado.h5"
    labels_path = dir_path / "labels.json"

    if not model_path.exists():
        raise FileNotFoundError(f"No model at {model_path}")
    if not labels_path.exists():
        raise FileNotFoundError(f"No labels at {labels_path}")

    m = tf.keras.models.load_model(str(model_path))
    with open(labels_path, encoding="utf-8") as f:
        labels = json.load(f)

    img = tf.image.decode_image(image_bytes, channels=3, expand_animations=False)
    img = tf.image.resize(img, [224, 224])
    img = tf.cast(img, tf.float32)
    img = tf.expand_dims(img, 0)

    preds = m.predict(img, verbose=0)
    all_scores = sorted(
        [{"class": labels[i], "confidence": round(float(preds[0][i]) * 100, 2)} for i in range(len(labels))],
        key=lambda x: x["confidence"],
        reverse=True,
    )
    return {
        "predicted_class": all_scores[0]["class"],
        "confidence":      all_scores[0]["confidence"],
        "all_scores":      all_scores,
    }


def predict_image(image_bytes: bytes) -> tuple[str, float]:
    """Return (class_name, confidence_percent). Raises FileNotFoundError if model absent."""
    if _model is None:
        _load()

    assert _model is not None
    assert _labels is not None

    # Model has Rescaling(1/255) baked in — pass raw pixel values (0-255)
    img = tf.image.decode_image(image_bytes, channels=3, expand_animations=False)
    img = tf.image.resize(img, [224, 224])
    img = tf.cast(img, tf.float32)
    img = tf.expand_dims(img, 0)

    preds = _model.predict(img, verbose=0)
    idx   = int(np.argmax(preds[0]))
    confidence = round(float(preds[0][idx]) * 100, 2)
    return _labels[idx], confidence
