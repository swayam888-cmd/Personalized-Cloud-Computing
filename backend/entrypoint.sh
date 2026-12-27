#!/bin/sh
# Backend Container Entrypoint
# ----------------------------
# 1. Ensures the upload storage directory exists
# 2. Applies pending Alembic database migrations (disable with RUN_MIGRATIONS=false)
# 3. Replaces the shell with uvicorn via `exec` so SIGTERM reaches PID 1 cleanly

set -eu

mkdir -p "${STORAGE_DIR:-/app/storage}"

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "[entrypoint] Running database migrations (alembic upgrade head)..."
    alembic upgrade head
fi

echo "[entrypoint] Starting FastAPI server on ${HOST:-0.0.0.0}:${PORT:-8000}..."
exec uvicorn app.main:app --host "${HOST:-0.0.0.0}" --port "${PORT:-8000}"
