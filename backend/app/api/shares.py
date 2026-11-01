"""
Sharing API Routes
==================
Endpoints for file sharing — Sprint 7.

TWO SETS OF ROUTES:

1. AUTHENTICATED OWNER ENDPOINTS (/api/shares/...)
   - Create a share link for a file
   - List all share links the user has created
   - Revoke a share link
   - Delete a share link

2. PUBLIC ENDPOINTS (/api/public/share/...)
   - Get share link info (file name, size, whether password is needed)
   - Download the shared file (with optional password)

DESIGN:
The public endpoints do NOT require authentication. Anyone with the
share URL can access them. This is intentional — share links are
designed for sharing files with people who don't have accounts.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse as FastAPIFileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.share_link import ShareLink
from app.schemas.sharing import (
    ShareLinkCreate,
    ShareLinkResponse,
    ShareLinkPublicInfo,
    ShareDownloadRequest,
)
from app.services import sharing as sharing_service
from app.services import storage as storage_service
from app.services import activity as activity_service


# ═══════════════════════════════════════════════════════════
# Authenticated Owner Routes
# ═══════════════════════════════════════════════════════════

router = APIRouter(prefix="/shares", tags=["Sharing"])


@router.post("/", response_model=ShareLinkResponse, status_code=status.HTTP_201_CREATED)
def create_share(
    data: ShareLinkCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new share link for a file.

    POST /api/shares
    Body: {
        "file_id": 42,
        "password": "secret123",       // optional
        "expires_in_hours": 24,         // optional
        "max_downloads": 10             // optional
    }

    Returns the full share link metadata including the generated URL.
    """
    try:
        share = sharing_service.create_share_link(
            db=db,
            owner_id=user.id,
            file_id=data.file_id,
            password=data.password,
            expires_in_hours=data.expires_in_hours,
            max_downloads=data.max_downloads,
        )

        # Log the activity
        file = storage_service.get_file(db, user.id, data.file_id)
        file_name = file.name if file else "unknown"
        activity_service.log_activity(
            db=db,
            user_id=user.id,
            action="SHARE",
            item_name=file_name,
            details=f"Created share link for '{file_name}'",
        )

        return _share_to_response(share, request)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/", response_model=list[ShareLinkResponse])
def list_shares(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List all share links created by the current user.

    GET /api/shares
    Returns newest first, including both active and revoked links.
    """
    shares = sharing_service.list_share_links(db, user.id)
    return [_share_to_response(s, request) for s in shares]


@router.patch("/{share_id}/revoke", response_model=ShareLinkResponse)
def revoke_share(
    share_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Revoke a share link (make it inactive).

    PATCH /api/shares/5/revoke
    The link still exists in the user's history but can no longer be used.
    """
    try:
        share = sharing_service.revoke_share_link(db, user.id, share_id)

        activity_service.log_activity(
            db=db,
            user_id=user.id,
            action="REVOKE_SHARE",
            item_name=share.file.name if share.file else None,
            details=f"Revoked share link #{share_id}",
        )

        return _share_to_response(share, request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.delete("/{share_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_share(
    share_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Permanently delete a share link.

    DELETE /api/shares/5
    """
    try:
        sharing_service.delete_share_link(db, user.id, share_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# ═══════════════════════════════════════════════════════════
# Public Routes (no authentication required)
# ═══════════════════════════════════════════════════════════

public_router = APIRouter(prefix="/public/share", tags=["Public Sharing"])


@public_router.get("/{token}", response_model=ShareLinkPublicInfo)
def get_share_info(
    token: str,
    db: Session = Depends(get_db),
):
    """
    Get public info about a shared file.

    GET /api/public/share/<token>

    Returns file name, size, MIME type, and whether a password is needed.
    Does NOT return the file content — that requires a separate download call.

    This endpoint is used by the public share page to display file info
    before the user decides to download.
    """
    share = sharing_service.get_share_by_token(db, token)
    if share is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Share link not found or has been revoked",
        )

    # Check expiry and download limits
    expired = sharing_service.is_share_expired(share)
    limit_reached = sharing_service.is_download_limit_reached(share)

    file = share.file
    if file is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The shared file no longer exists",
        )

    return ShareLinkPublicInfo(
        file_name=file.name,
        file_size_bytes=file.size_bytes,
        mime_type=file.mime_type,
        is_password_protected=share.is_password_protected,
        is_expired=expired,
        is_download_limit_reached=limit_reached,
    )


@public_router.post("/{token}/download")
def download_shared_file(
    token: str,
    body: ShareDownloadRequest | None = None,
    db: Session = Depends(get_db),
):
    """
    Download a shared file.

    POST /api/public/share/<token>/download
    Body (optional): { "password": "secret123" }

    Validates the token, password, expiry, and download limit.
    If all checks pass, returns the file content as a download.

    POST is used instead of GET because:
    1. The request may include a password in the body
    2. It has side effects (incrementing the download counter)
    """
    password = body.password if body else None

    try:
        share, file = sharing_service.validate_share_download(db, token, password)
    except ValueError as e:
        error_msg = str(e)
        # Map specific errors to appropriate HTTP status codes
        if "expired" in error_msg.lower():
            raise HTTPException(status_code=status.HTTP_410_GONE, detail=error_msg)
        if "download limit" in error_msg.lower():
            raise HTTPException(status_code=status.HTTP_410_GONE, detail=error_msg)
        if "password" in error_msg.lower():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=error_msg)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error_msg,
        )

    # Resolve the physical file path
    # We need to use the file's storage_path directly since this is a
    # public download — we can't use get_file_path which requires owner_id.
    if not file.storage_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File content not found on disk",
        )

    file_path = settings.resolved_storage_dir / file.storage_path
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File content not found on disk",
        )

    return FastAPIFileResponse(
        path=str(file_path),
        filename=file.name,
        media_type=file.mime_type or "application/octet-stream",
    )


# ═══════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════

def _share_to_response(share: ShareLink, request: Request) -> ShareLinkResponse:
    """
    Convert a ShareLink model to a ShareLinkResponse schema.

    Adds computed fields: file_name, file_size_bytes, share_url.
    """
    # Build the share URL
    # In production this would use the configured domain;
    # for now, we derive it from the incoming request.
    base_url = str(request.base_url).rstrip("/")
    share_url = f"{base_url}/api/public/share/{share.token}"

    file_name = ""
    file_size = 0
    if share.file:
        file_name = share.file.name
        file_size = share.file.size_bytes

    return ShareLinkResponse(
        id=share.id,
        token=share.token,
        file_id=share.file_id,
        file_name=file_name,
        file_size_bytes=file_size,
        is_password_protected=share.is_password_protected,
        expires_at=share.expires_at,
        max_downloads=share.max_downloads,
        download_count=share.download_count,
        is_active=share.is_active,
        created_at=share.created_at,
        share_url=share_url,
    )
