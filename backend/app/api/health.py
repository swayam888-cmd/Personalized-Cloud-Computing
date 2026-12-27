"""
Health Check API
================
The simplest possible endpoint — but it serves a critical purpose.

WHAT IT DOES:
- Returns the backend status
- Checks if the database is reachable
- Reports the application version

WHY WE NEED IT:
1. Verify the backend is running after deployment
2. Verify the database connection is alive
3. The frontend can call this to show connection status
4. Later, Docker and monitoring tools use health checks to
   detect and restart unhealthy containers

This is a standard pattern in cloud platforms — every
production service exposes a /health endpoint.
"""

from fastapi import APIRouter, Depends

from app.core.config import settings
from app.core.security import require_admin
from app.database.session import check_database_connection, engine
from app.models import User
from app.services import backup as backup_service
from app.services.object_store import get_storage_backend, StorageBackendError

# Create a router for health-related endpoints
# prefix="/health" means all routes here start with /api/health
# (the /api prefix is added in main.py when we include this router)
router = APIRouter(prefix="/health", tags=["Health"])


def _check_storage_status() -> dict:
    try:
        return get_storage_backend().health_check()
    except StorageBackendError as exc:
        return {
            "backend": settings.STORAGE_BACKEND,
            "status": "disconnected",
            "latency_ms": 0.0,
            "detail": str(exc),
        }


@router.get("")
def health_check():
    """
    Public health check endpoint (used by Docker/orchestrator probes).

    Returns non-sensitive status for database, storage backend, and backups.
    """
    db_connected = check_database_connection()
    storage_status = _check_storage_status()
    storage_connected = storage_status["status"] == "connected"
    backups = backup_service.get_backup_summary()

    healthy = db_connected and storage_connected

    return {
        "status": "healthy" if healthy else "degraded",
        "database": "connected" if db_connected else "disconnected",
        "storage": {
            "backend": storage_status["backend"],
            "status": storage_status["status"],
        },
        "backups": {
            "count": backups["count"],
            "latest_backup": backups["latest_backup"],
        },
        "version": settings.APP_VERSION,
    }


@router.get("/detailed")
def detailed_health_check(admin: User = Depends(require_admin)):
    """
    Administrator-only detailed infrastructure health report.

    Includes database dialect, storage backend endpoint/latency, and
    backup retention stats without exposing secrets.
    """
    db_connected = check_database_connection()
    storage_status = _check_storage_status()
    backups = backup_service.get_backup_summary()

    healthy = db_connected and storage_status["status"] == "connected"

    return {
        "status": "healthy" if healthy else "degraded",
        "version": settings.APP_VERSION,
        "database": {
            "status": "connected" if db_connected else "disconnected",
            "dialect": engine.dialect.name,
        },
        "storage": storage_status,
        "backups": backups,
    }
