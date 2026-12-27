# Docker Infrastructure

The core Compose stack lives at the repository root (`docker-compose.yml`) so you can run `docker compose up --build -d` directly from the project directory.

- `backend/Dockerfile`, `backend/entrypoint.sh`, `backend/.dockerignore` — non-root Python 3.12 FastAPI image that runs `alembic upgrade head` on startup before launching Uvicorn.
- `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/.dockerignore` — multi-stage Node 22 → Nginx 1.27 Alpine image serving the React SPA and reverse-proxying `/api/` to `backend:8000`.
- `.env.docker.example` — template for root `.env` variables consumed by `docker-compose.yml`.

Service extensions added in Sprint 10:
- `minio` (`minio/minio:latest`) — S3-compatible object storage backed by the `minio_data` named volume, with its admin console bound to loopback (`127.0.0.1:9001`).
- `cloud_backups` named volume mounted at `/app/backups` in `backend` for portable `.tar.gz` database + object backups.

Optional service profile added in Sprint 12:
- `ollama` (`ollama/ollama:latest`, profile `ai`) — local LLM server backed by `ollama_data`, enabled only with `AI_ENABLED=true docker compose --profile ai up -d`.
