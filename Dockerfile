# Production image for the AI Learning Copilot.
FROM python:3.13-slim

WORKDIR /app

# System deps for pymupdf etc.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Defaults overridable at runtime
ENV DB_PATH=/app/data/app.db \
    CHROMA_PATH=/app/chroma_db \
    EMBEDDING_DEVICE=cpu

EXPOSE 8000 8501 8502

# Seed (idempotent) then run the API; UIs run as separate containers via compose.
CMD ["sh", "-c", "python scripts/seed_kb.py && uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000"]
