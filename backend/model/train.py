import os
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

from pathlib import Path as _Path

_SCRIPT_DIR = _Path(__file__).resolve().parent   # backend/model/

_IMAGE_SIZE = (224, 224)
_BATCH_SIZE = 32
_EPOCHS     = 25
_VAL_SPLIT  = 0.2
_SEED       = 123


def run_training(
    dataset_dir: str = str(_SCRIPT_DIR.parent.parent / "dataset" / "training"),
    output_dir:  str = str(_SCRIPT_DIR / "output"),
) -> dict:
    os.makedirs(output_dir, exist_ok=True)

    train_ds = tf.keras.utils.image_dataset_from_directory(
        dataset_dir,
        validation_split=_VAL_SPLIT,
        subset="training",
        seed=_SEED,
        image_size=_IMAGE_SIZE,
        batch_size=_BATCH_SIZE,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        dataset_dir,
        validation_split=_VAL_SPLIT,
        subset="validation",
        seed=_SEED,
        image_size=_IMAGE_SIZE,
        batch_size=_BATCH_SIZE,
    )

    class_names = train_ds.class_names
    num_classes = len(class_names)

    with open(os.path.join(output_dir, "labels.json"), "w", encoding="utf-8") as f:
        json.dump(class_names, f, ensure_ascii=False, indent=4)

    augmentation = tf.keras.Sequential([
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.1),
        layers.RandomZoom(0.1),
    ])
    normalization = layers.Rescaling(1.0 / 255)

    model = models.Sequential([
        layers.Input(shape=(_IMAGE_SIZE[0], _IMAGE_SIZE[1], 3)),
        augmentation,
        normalization,
        layers.Conv2D(32,  (3, 3), activation="relu"), layers.MaxPooling2D(),
        layers.Conv2D(64,  (3, 3), activation="relu"), layers.MaxPooling2D(),
        layers.Conv2D(128, (3, 3), activation="relu"), layers.MaxPooling2D(),
        layers.Conv2D(256, (3, 3), activation="relu"), layers.MaxPooling2D(),
        layers.Flatten(),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.5),
        layers.Dense(num_classes, activation="softmax"),
    ])

    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    model_path = os.path.join(output_dir, "modelo_entrenado.h5")

    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=_EPOCHS,
        callbacks=[
            EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True),
            ModelCheckpoint(filepath=model_path, monitor="val_accuracy", save_best_only=True, mode="max"),
        ],
    )

    loss, accuracy = model.evaluate(val_ds, verbose=0)
    epochs_run = len(history.history["accuracy"])

    ep = range(epochs_run)

    plt.figure(figsize=(8, 5))
    plt.plot(ep, history.history["accuracy"],     label="Train accuracy")
    plt.plot(ep, history.history["val_accuracy"], label="Val accuracy")
    plt.legend(loc="lower right")
    plt.title("Accuracy")
    plt.savefig(os.path.join(output_dir, "grafica_precision.png"))
    plt.close()

    plt.figure(figsize=(8, 5))
    plt.plot(ep, history.history["loss"],     label="Train loss")
    plt.plot(ep, history.history["val_loss"], label="Val loss")
    plt.legend(loc="upper right")
    plt.title("Loss")
    plt.savefig(os.path.join(output_dir, "grafica_perdida.png"))
    plt.close()

    return {
        "accuracy":   round(float(accuracy), 4),
        "loss":       round(float(loss), 4),
        "epochs_run": epochs_run,
    }


if __name__ == "__main__":
    result = run_training()
    print(f"Training complete: {result}")
