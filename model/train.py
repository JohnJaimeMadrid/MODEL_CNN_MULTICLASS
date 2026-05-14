import os
import json
import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

RUTA_DATASET = "dataset/training"
RUTA_MODELO_SALIDA = "output_model"

TAMANO_IMAGEN = (224, 224)
BATCH_SIZE = 32
EPOCAS = 25
PORCENTAJE_VALIDACION = 0.2
SEMILLA = 123

os.makedirs(RUTA_MODELO_SALIDA, exist_ok=True)

print("Aqui se estan cargando las imagenes para entrenar...")

dataset_entrenamiento = tf.keras.utils.image_dataset_from_directory(
    RUTA_DATASET,
    validation_split=PORCENTAJE_VALIDACION,
    subset="training",
    seed=SEMILLA,
    image_size=TAMANO_IMAGEN,
    batch_size=BATCH_SIZE
)

dataset_validacion = tf.keras.utils.image_dataset_from_directory(
    RUTA_DATASET,
    validation_split=PORCENTAJE_VALIDACION,
    subset="validation",
    seed=SEMILLA,
    image_size=TAMANO_IMAGEN,
    batch_size=BATCH_SIZE
)

nombres_clases = dataset_entrenamiento.class_names
numero_clases = len(nombres_clases)

for indice, clase in enumerate(nombres_clases):
    print(f"{indice}: {clase}")

print(f"Numero de clases: {numero_clases}")

ruta_labels = os.path.join(RUTA_MODELO_SALIDA, "labels.json")

with open(ruta_labels, "w", encoding="utf-8") as archivo:
    json.dump(nombres_clases, archivo, ensure_ascii=False, indent=4)


aumento_datos = tf.keras.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.1),
    layers.RandomZoom(0.1),
])
normalizacion = layers.Rescaling(1.0 / 255)

modelo = models.Sequential([
    layers.Input(shape=(TAMANO_IMAGEN[0], TAMANO_IMAGEN[1], 3)),

    aumento_datos,
    normalizacion,

    layers.Conv2D(32, (3, 3), activation="relu"),
    layers.MaxPooling2D(),

    layers.Conv2D(64, (3, 3), activation="relu"),
    layers.MaxPooling2D(),

    layers.Conv2D(128, (3, 3), activation="relu"),
    layers.MaxPooling2D(),

    layers.Conv2D(256, (3, 3), activation="relu"),
    layers.MaxPooling2D(),

    layers.Flatten(),

    layers.Dense(256, activation="relu"),
    layers.Dropout(0.5),

    layers.Dense(numero_clases, activation="softmax")
])

modelo.compile(
    optimizer="adam",
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

modelo.summary()

ruta_mejor_modelo = os.path.join(RUTA_MODELO_SALIDA, "modelo_entrenado.h5")

callbacks = [
    EarlyStopping(
        monitor="val_loss",
        patience=5,
        restore_best_weights=True
    ),
    ModelCheckpoint(
        filepath=ruta_mejor_modelo,
        monitor="val_accuracy",
        save_best_only=True,
        mode="max"
    )
]

print("Preceso de entrenamiento ESPERAR...")

historial = modelo.fit(
    dataset_entrenamiento,
    validation_data=dataset_validacion,
    epochs=EPOCAS,
    callbacks=callbacks
)

perdida, precision = modelo.evaluate(dataset_validacion)

print(f"Perdida en validacion: {perdida}")
print(f"Precision en validacion: {precision}")

accuracy = historial.history["accuracy"]
val_accuracy = historial.history["val_accuracy"]

loss = historial.history["loss"]
val_loss = historial.history["val_loss"]

epocas_rango = range(len(accuracy))

plt.figure(figsize=(8, 5))
plt.plot(epocas_rango, accuracy, label="Precision entrenamiento")
plt.plot(epocas_rango, val_accuracy, label="Precision validacion")
plt.legend(loc="lower right")
plt.title("Precision durante el entrenamiento")
plt.xlabel("Epoca")
plt.ylabel("Precision")
plt.savefig(os.path.join(RUTA_MODELO_SALIDA, "grafica_precision.png"))
plt.show()

plt.figure(figsize=(8, 5))
plt.plot(epocas_rango, loss, label="Perdida entrenamiento")
plt.plot(epocas_rango, val_loss, label="Pérdida validacion")
plt.legend(loc="upper right")
plt.title("Perdida durante el entrenamiento")
plt.xlabel("Epoca")
plt.ylabel("Perdida")
plt.savefig(os.path.join(RUTA_MODELO_SALIDA, "grafica_perdida.png"))
plt.show()