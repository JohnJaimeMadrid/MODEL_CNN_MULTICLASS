# PROYECT.md — CNN Multiclass: Architecture, Intent & Progression

> Internal document — not committed. Add missing context directly below each section.

---

## What This Is

A full-stack web application that lets an admin curate image datasets, train a custom CNN model, and expose multiclass image classification to authenticated and unauthenticated users. The system is fully self-hosted and Docker-ready.

The name "CNN Multiclass" reflects the core ML task: N convolutional neural networks that can identify N classes curated by the admin user.

The neural networks being defined at runtime by the admin user, and the datasets being curated by this type of user too, granting a mangement tool for multiple neural netwroks within the same tool.

Authenticated users and unauthenticated users can interact with the "published" neural netwroks by the admin user, having the capability of testing the exposed models via a image upload that test's the published model granting a prediction based on the highest percentage, both authenticad users and unauthenticad users have the chance to review the confidence of the model.

Authenticated users save their test and interactions they have with the published models.
---

## General Architecture

### Stack at a Glance

| Layer       | Technology                                      |
|-------------|------------------------------------------------|
| Web API     | FastAPI (Python 3.11+)                          |
| ORM         | SQLAlchemy + SQLite (via `DATABASE_URL` env var) |
| Auth        | JWT (python-jose) + bcrypt, delivered as httpOnly cookie |
| Templates   | Jinja2 (server-side rendered HTML)              |
| Styling     | Tailwind CSS via CDN (no build step)            |
| JS          | Vanilla fetch() — no framework                  |
| ML          | TensorFlow / Keras                              |
| Runtime     | Uvicorn (ASGI)                                  |
| Container   | Docker + Docker Compose                         |

### Design Principles
- **Admin-only data plane.** All dataset and model operations are gated behind `require_admin`. Regular users only interact with the prediction endpoint.
- **Filesystem mirrors the database.** Every `ImageClass` row has a corresponding folder under `dataset/training/{name}/` and `dataset/test/{name}/`. CRUD operations on classes keep both in sync.
- **Cookie-based auth, not bearer tokens.** Token lives in an httpOnly, Secure, SameSite=Lax cookie. The frontend uses `credentials: "include"` on every fetch — JS never reads the token itself.
- **No frontend build toolchain.** Tailwind via CDN, vanilla JS. Reduces setup friction; works inside Docker hot-reload with `--reload-include "*.html"`.
- **Standalone training script.** `model/train.py` is not called by the API yet — it runs as an independent Python process. Integration into the web-triggered flow is planned.

---

## Directory Structure

```
├── backend/                         — All server-side code
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py                — Single source for all filesystem paths (ROOT, TEMPLATES, STATIC, MODEL, DATASET)
│   │   ├── main.py                  — FastAPI instance, router registration, static mounts, startup hook
│   │   ├── auth.py                  — JWT encode/decode, cookie extraction, RBAC guards
│   │   ├── database.py              — SQLAlchemy engine + session dependency
│   │   ├── models.py                — ORM table definitions
│   │   ├── schemas.py               — Pydantic request/response shapes
│   │   ├── seed.py                  — Creates first admin on startup (from .env vars)
│   │   ├── migrate.py               — Lightweight column-level SQLite migration (runs on startup)
│   │   └── routers/
│   │       ├── auth.py              — /auth/login, /auth/register, /auth/logout
│   │       ├── pages.py             — /dashboard (role-aware redirect)
│   │       └── admin/
│   │           ├── admin.py         — HTML page routes for all admin sections
│   │           ├── management/
│   │           │   ├── classes.py   — REST CRUD for ImageClass (+ filesystem folder sync)
│   │           │   ├── data.py      — Image upload / list / delete / stats API
│   │           │   └── users.py     — User list / role change / delete API
│   │           └── studio/
│   │               └── models.py    — Training run API: start, list, get, delete, publish, active
│   └── model/
│       ├── train.py                 — Parametric CNN training script (TensorFlow/Keras)
│       ├── predict.py               — STUB
│       └── output/                  — Training artifacts per run_id/ (gitignored)
├── frontend/                        — All user-facing assets
│   ├── templates/
│   │   ├── base.html                — Layout shell (Tailwind CDN, auth.js always loaded)
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html           — User-facing prediction UI
│   │   ├── history.html             — STUB
│   │   └── admin/
│   │       ├── panel.html           — Hub with 4 navigation cards
│   │       └── management/
│   │           ├── classes.html     — Class table + sidebar
│   │           ├── data.html        — Image grid + upload sidebar
│   │           ├── users.html       — User registry + role modal
│   │           └── (studio/)
│   │               └── models.html  — Model Studio: runs table, log viewer, results, publish
│   └── static/js/
│       ├── auth.js                  — handleLogin, handleRegister, logout
│       ├── predict.js               — STUB
│       ├── history.js               — STUB
│       └── admin/
│           ├── management/
│           │   ├── class.js         — Full class CRUD client
│           │   ├── data.js          — Image upload client
│           │   └── users.js         — User management client
│           └── studio/
│               └── models.js        — Model Studio client (poll, log, results, publish)
├── dataset/                         — Training & test images (gitignored)
│   ├── training/{class_name}/
│   └── test/{class_name}/
├── db/
│   └── CNN_Multiclass.db            — SQLite file (gitignored)
├── Dockerfile
├── docker-compose.yml               — Hot-reload (*.html, *.js), PYTHONPATH=backend
├── .env                             — Secrets (gitignored)
├── pyrightconfig.json               — extraPaths: [backend] for type checking
└── commands.md                      — Local & Docker run commands
```

### Key invariant: `backend/app/config.py`
All filesystem paths are computed once from `__file__` in `config.py` and imported everywhere else. If the directory layout changes again, only `config.py` needs updating.

### Python import resolution
`from app.xxx import` works because `PYTHONPATH` includes `backend/`. Set via:
- Docker/Compose: `ENV PYTHONPATH=/app/backend`
- Local: `PYTHONPATH=backend uvicorn app.main:app`

---

## Database Schema

### Tables

**`users`**
- `id`, `email` (nullable for guests), `hashed_password` (nullable for guests), `username`, `role` (admin/registered/guest), `created_at`

**`classes`**
- `id`, `name` (unique), `created_at`
- Has many `TrainingImage` and `TestImage` (cascade delete)

**`training_images`**
- `id`, `class_id` (FK→classes), `image_path`, `uploaded_by` (FK→users), `uploaded_at`

**`testing_images`**
- Same shape as `training_images` — separate table, same ORM pattern

**`predictions`**
- `id`, `user_id` (nullable), `image_path` (nullable for guests), `predicted_class`, `confidence`, `created_at`

**`training_runs`**
- `id`, `triggered_by` (FK→users), `status` (pending/running/done/failed), `model_output_path`, `started_at`, `finished_at`, `created_at`

---

## Auth Flow

1. POST `/auth/login` → verifies bcrypt hash → creates JWT (sub=user_id, role) → sets httpOnly cookie (`token`, 1h TTL)
2. Every protected route reads the cookie via `get_current_user` / `get_optional_user`
3. `require_admin` / `require_registered` are factory-generated `Depends()` guards
4. Logout hits `/auth/logout` → server deletes the cookie → redirect to login
5. JS stores nothing auth-related in localStorage (auth.js helper `saveToken` exists but is unused for actual auth — cookies do the work)

---

## ML Pipeline (Current State)

### Training (`model/train.py`)
- Loads `dataset/training/` using `tf.keras.utils.image_dataset_from_directory`
- 80/20 train/validation split (seeded)
- 224×224 input, batch size 32, max 25 epochs
- Data augmentation: RandomFlip (horizontal), RandomRotation (0.1), RandomZoom (0.1)
- Pixel normalization: Rescaling(1/255)
- Architecture (sequential):
  ```
  Input(224, 224, 3)
  → Augmentation + Normalization
  → Conv2D(32) + MaxPool
  → Conv2D(64) + MaxPool
  → Conv2D(128) + MaxPool
  → Conv2D(256) + MaxPool
  → Flatten
  → Dense(256, relu) + Dropout(0.5)
  → Dense(N_classes, softmax)
  ```
- Optimizer: Adam, Loss: sparse_categorical_crossentropy
- Callbacks: EarlyStopping (patience=5, monitors val_loss) + ModelCheckpoint (best val_accuracy → `modelo_entrenado.h5`)
- Outputs to `output_model/`: `modelo_entrenado.h5`, `labels.json`, `grafica_precision.png`, `grafica_perdida.png`

### Inference (`model/predict.py`, `app/routers/predict.py`)
- Both stubs. Not yet implemented.
- Dashboard already has a UI that POSTs to `/predict` — the route needs to be wired.

---

## Admin Panel — Module by Module

### Hub (`/admin/panel`)
Three navigation cards routing to sub-modules:
- **System Classes** → `/admin/classes`
- **Dataset Library** → `/admin/data`
- **AI Model Studio** → `/admin/models`
- **Admin granting access** → `/admin/users`

### Class Management (`/admin/classes`)
- Left sidebar: search input (debounced 300ms) + "Create New Class" form
- Main table: ID, name, image_count (from join on training_images), actions (Edit via modal / Delete)
- Pagination: 10 per page, server-side, sliding window up to 5 buttons
- Create → `POST /admin/classes/` → creates DB row + `dataset/training/{name}/` + `dataset/test/{name}/`
- Edit → `PATCH /admin/classes/{id}` → renames DB row + renames both filesystem folders
- Delete → `DELETE /admin/classes/{id}` → deletes DB row (cascades images) + `shutil.rmtree` both folders

### Data Management (`/admin/data`)
- Left sidebar: class dropdown (loads all classes) + stats panel (training/test counts) + upload section
- Upload section has a training/test toggle and drag-and-drop zone
- Main area: image grid with Training/Test tabs, paginated (20 per page)
- Upload → `POST /admin/data/upload` (multipart form, multiple files, UUID-renamed, filtered by extension)
- Delete → `DELETE /admin/data/{id}?type=training|test` → deletes file + DB row
- Allowed formats: JPG, JPEG, PNG, BMP, GIF, WEBP

### Model Studio (`/admin/models`)
- Page stub exists, template and router both empty.
- Intended: trigger training runs, view `TrainingRun` history, select active model for inference.

---

## Progression (commit history → current state)

| Phase | Commits | What Was Built |
|-------|---------|----------------|
| 0 — Init | `d695764`, `bc2baa1` | Repo created, initial structure roughed in |
| 1 — Backend skeleton | `bc2baa1` → `56c5b99` | FastAPI app, Docker, requirements, basic routes |
| 2 — Auth | `645c9fe` (PR #1) | Full auth flow: login, register, logout, JWT cookie, bcrypt, RBAC |
| 3 — Admin navigation | `f02d2f9` → `629094c` (PR #2) | Admin hub panel, navigation structure, router endpoints for sub-pages |
| 4 — Class management | `9d88bee`, `a4f4f59` | Class CRUD (API + UI), pagination bug fixed |
| 5 — Data management | `1dae3e5` | Image upload/delete/list per class, grid view, stats, training/test tabs |
| 6 — Train integration | `f9a6277` | CNN training script fleshed out in `model/train.py` (standalone) |
| → Current | `feature/admin/classImagesModule` | Clean — class image module complete, model studio next |

---

## What Is Not Yet Built (Stubs / Gaps)

- **`/predict` endpoint** — `app/routers/predict.py` is empty; dashboard UI already calls it
- **`model/predict.py`** — inference logic not written
- **Model Studio UI** — `templates/admin/management/models.html` is empty
- **Training trigger API** — `TrainingRun` table exists but no endpoint creates/tracks runs
- **Training status UI** — `templates/admin/training.html` and `static/js/admin/training.js` are empty
- **Prediction history** — `templates/history.html` and `static/js/history.js` are empty; `Prediction` table exists
- **Guest user path** — `UserRole.guest` defined but no creation flow
- **Model selection** — only one model output path per system; no multi-model management yet

---

## Deployment

### Docker Compose (dev mode)
```bash
docker compose up -d --force-recreate
```
- Uvicorn runs with `--reload` + `--reload-include "*.html"` + `--reload-include "*.js"` so frontend edits apply without restart
- Volumes: `./app`, `./templates`, `./static` (live-editable), `./dataset`, `./db`, `./model/output` (persistent data)
- Healthcheck: `GET /health` every 30s (pings DB with `SELECT 1`)

### Environment Variables (`.env`)
```
DATABASE_URL   — SQLite path (or Postgres URL to swap DB)
SECRET_KEY     — JWT signing key
FIRST_ADMIN_EMAIL / FIRST_ADMIN_USERNAME / FIRST_ADMIN_PASS — seeded on first startup
```

---

## Missing Context (Fill In Below)

> Add here: intended use case domain (what kinds of images/classes), team size, timeline, any external constraints, decisions not visible from code, next planned phase, etc.

It is planned a unauthorized login plan.
It is planned a model train run with live run status, for each train endpoint hit.
It is planned a simultaneous train runs, allowing the admin to train and manage two models  / neural networks at the same time 
The train and test endpoints must be async processes to allow the user further interaction.
Once a test || train run is ended the admin is going to have a dashboard to see the results of the runs.
A migration to a complete fullstak monolith is planned, embedding all backend processes to a self contained folder called `backend` and all templates and static files migrated to a self contained `frontend` folder.
A migration in the model layer is planned to allow for admin ownership of each action it mades, since it is planned that there are multiple admin users atthe same time.
A migration in all the proyect is palnned to separate the responsabilities of each file into a folder with a telling name, being the first iteration of this refactorization the admin folders present at both the static, templates and routes folders
