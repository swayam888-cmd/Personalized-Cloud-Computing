"""
Admin API Routes
================
Protected endpoints for system resource monitoring and user administration.
All endpoints require a valid JWT token belonging to an account with 'admin' role.
"""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.responses import FileResponse as FastAPIFileResponse
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.database.session import get_db
from app.models import User
from app.schemas.admin import (
    SystemMetricsResponse,
    AdminUserListResponse,
    AdminUserSummary,
    UpdateQuotaRequest,
    UpdateStatusRequest,
    UpdateRoleRequest,
)
from app.services import activity as activity_service
from app.services import admin as admin_service
from app.services import backup as backup_service
from app.services import system as system_service
from app.services.object_store import get_storage_backend

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/metrics", response_model=SystemMetricsResponse)
def get_system_telemetry(
    admin: User = Depends(require_admin),
):
    """
    Get live system hardware and process metrics.
    Includes CPU %, RAM, storage partition capacity, uptime, and host specs.
    Requires administrator privileges.
    """
    return system_service.get_system_metrics()


@router.get("/users", response_model=AdminUserListResponse)
def list_all_users(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    List all registered user accounts with per-user storage consumption,
    file/folder counts, role, and active status, alongside system totals.
    Requires administrator privileges.
    """
    return admin_service.get_all_users_summary(db=db)


@router.put("/users/{user_id}/quota", response_model=AdminUserSummary)
def modify_user_quota(
    payload: UpdateQuotaRequest,
    user_id: int = Path(..., description="ID of the target user to modify"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Update the storage quota limit (in bytes) for a user.
    Logs an audit activity record of the change.
    Requires administrator privileges.
    """
    return admin_service.update_user_quota(
        db=db,
        admin=admin,
        user_id=user_id,
        new_quota_bytes=payload.storage_quota_bytes,
    )


@router.patch("/users/{user_id}/status", response_model=AdminUserSummary)
def toggle_user_account_status(
    payload: UpdateStatusRequest,
    user_id: int = Path(..., description="ID of the target user to modify"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Activate or suspend a user account.
    Self-suspension by the calling administrator is blocked.
    Logs an audit activity record of the change.
    Requires administrator privileges.
    """
    return admin_service.update_user_status(
        db=db,
        admin=admin,
        user_id=user_id,
        is_active=payload.is_active,
    )


@router.patch("/users/{user_id}/role", response_model=AdminUserSummary)
def modify_user_role(
    payload: UpdateRoleRequest,
    user_id: int = Path(..., description="ID of the target user to modify"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Elevate a user to 'admin' or demote an administrator to 'user'.
    Demoting the last remaining active administrator is prevented.
    Logs an audit activity record of the change.
    Requires administrator privileges.
    """
    return admin_service.update_user_role(
        db=db,
        admin=admin,
        user_id=user_id,
        role=payload.role,
    )


# ═══════════════════════════════════════════════════════════
# Backups & Infrastructure Management (Sprint 10)
# ═══════════════════════════════════════════════════════════

@router.get("/backups")
def list_system_backups(
    admin: User = Depends(require_admin),
):
    """List backup archives, summary metrics, and active storage backend."""
    summary = backup_service.get_backup_summary()
    return {
        "storage_backend": get_storage_backend().name,
        "summary": summary,
        "backups": backup_service.list_backups(),
    }


@router.post("/backups", status_code=status.HTTP_201_CREATED)
def trigger_system_backup(
    include_storage: bool = Query(
        default=True,
        description="Include uploaded file objects alongside the database snapshot",
    ),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a timestamped backup archive and apply retention pruning."""
    result = backup_service.create_backup(include_storage=include_storage)
    activity_service.log_activity(
        db=db,
        user_id=admin.id,
        action="ADMIN_BACKUP",
        item_name=result["filename"],
        details=(
            f"Created backup ({activity_service.format_file_size(result['size_bytes'])}, "
            f"{result['object_count']} objects, backend={result['storage_backend']})"
        ),
    )
    return result


@router.get("/backups/{filename}/download")
def download_system_backup(
    filename: str = Path(..., description="Backup archive filename"),
    admin: User = Depends(require_admin),
):
    """Download a backup archive (filename validated against traversal)."""
    try:
        path = backup_service.get_backup_path(filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    return FastAPIFileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/gzip",
    )


@router.delete("/backups/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_system_backup(
    filename: str = Path(..., description="Backup archive filename"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete an existing backup archive."""
    try:
        backup_service.delete_backup(filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    activity_service.log_activity(
        db=db,
        user_id=admin.id,
        action="ADMIN_DELETE_BACKUP",
        item_name=filename,
        details=f"Deleted backup archive '{filename}'",
    )
