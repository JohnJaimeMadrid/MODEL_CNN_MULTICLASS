# Base image — slim keeps it lightweight
FROM python:3.11-slim

# Prevents .pyc files and enables real-time logs in Docker
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Makes `import app.xxx` and `import model.xxx` resolve under backend/
ENV PYTHONPATH=/app/backend

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first — maximizes layer cache - When changed the requierements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/  ./backend/
COPY frontend/ ./frontend/

# Create directories that volumes will mount into
RUN mkdir -p dataset/training dataset/test db backend/model/output

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]