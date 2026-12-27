# Docker Infrastructure

The core Compose stack lives at the repository root (`docker-compose.yml`) so you can run `docker compose up --build -d` directly from the project directory.

- `backend/Dockerfile`, `backend/entrypoint.sh`, `backend/.dockerignore` — non-root Python 3.12 FastAPI image that runs `alembic upgrade head` on startup before launching Uvicorn.
- `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/.dockerignore` — multi-stage Node 22 → Nginx 1.27 Alpine image serving the React SPA and reverse-proxying `/api/` to `backend:8000`.
- `.env.docker.example` — template for root `.env` variables consumed by `docker-compose.yml`.

Service additions planned for Sprint 10 (MinIO object storage and automated backups) will extend this stack.
