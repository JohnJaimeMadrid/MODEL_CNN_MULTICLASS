# CNN Multiclass — Train and Publish Image Classifiers from the Browser

A self-hosted web application for building multiclass image classifiers without writing code. An admin creates classes, uploads images, starts a CNN training run from the browser and reviews the metrics. Every completed run becomes a model that users can test by uploading a picture or using their camera.

## Features

**Admin**
- Create and delete classes; the dataset folders on disk stay in sync with the database
- Upload training and test images per class, with per-class statistics
- Start training runs from the browser and follow their status
- Review results per run: accuracy/loss curves, confusion matrix and per-class metrics
- Manage users and roles (role changes are sent encrypted)

**Users**
- Choose any completed model and test it via image upload or webcam
- See the predicted class with the model's confidence
- Registered users keep a history of their predictions

## Model

TensorFlow/Keras CNN, configured per training run:

- Input 224 × 224, batch size 32, 80/20 train/validation split
- Data augmentation: horizontal flip, rotation, zoom; pixel rescaling
- 4 convolution blocks (32 → 64 → 128 → 256 filters) with max pooling, dense layer (256) with dropout 0.5, softmax output
- Early stopping on validation loss (patience 5), up to 25 epochs
- Evaluation with scikit-learn: confusion matrix and classification report per class

A seed script loads the **FER2013** facial-emotion dataset through the Kaggle API for a quick demo.

## Security

- JWT in an httpOnly, SameSite cookie; the token is never readable from JavaScript
- Passwords hashed with bcrypt
- Role-based access control (admin / registered / guest) via FastAPI dependencies
- Sensitive form payloads encrypted in the browser with AES-GCM (key derived with PBKDF2) and decrypted on the server

## Tech stack

| Layer | Technology |
|---|---|
| API | Python 3.11, FastAPI, Uvicorn |
| ML | TensorFlow / Keras, scikit-learn, Matplotlib |
| Database | SQLAlchemy + SQLite |
| Auth | python-jose (JWT), bcrypt, cryptography |
| Frontend | Jinja2 templates, Tailwind CSS, vanilla JavaScript |
| Infrastructure | Docker, Docker Compose with named volumes for dataset, database and models |

## Running locally

1. Create a `.env` file in the project root:

   ```env
   SECRET_KEY=change-me
   FIRST_ADMIN_USERNAME=admin
   FIRST_ADMIN_EMAIL=admin@example.com
   FIRST_ADMIN_PASS=change-me
   # Optional, only for the FER2013 seed script:
   # KAGGLE_USERNAME=...
   # KAGGLE_KEY=...
   ```

2. Start the app:

   ```bash
   docker compose up --build
   ```

3. Open <http://localhost:8000> and log in with the admin account from `.env`.

## Project structure

```
backend/app/      FastAPI app: auth, routers (admin, models, predict), ORM models, encryption
backend/model/    training (train.py) and prediction
backend/scripts/  dataset seeding (FER2013 via Kaggle)
frontend/         Jinja2 templates and JavaScript clients
```

## Status

Team course project for the module "Advanced Topics in AI" (Universidad de Manizales, 2026).
