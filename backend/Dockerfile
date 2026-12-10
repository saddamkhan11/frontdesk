# Production image for the FastAPI backend.
FROM python:3.12-slim

# No .pyc files, logs appear immediately in `docker logs`.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Install dependencies first (cached layer; re-runs only when requirements change).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Download the embedding model (~470 MB) during the BUILD, not on the first
# user request. It is stored in /app/.model_cache (see config.model_cache_dir).
RUN python -c "from app.services.rag import embed_query; embed_query('warm up')"

# Run as a normal user, not root: limits damage if the app is ever compromised.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
# --root-path /api: Caddy serves the API under https://<domain>/api, so the
# interactive docs (/api/docs) generate correct links.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/api"]
