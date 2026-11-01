"""
Sharing Service
===============
All file sharing business logic lives here.

PURPOSE:
Handles creating, validating, and managing share links for files.
Each share link is a unique UUID token that can optionally be
password-protected, time-limited, and download-count-limited.

PUBLIC DOWNLOAD FLOW:
1. Anonymous visitor opens /s/<token>
2. Frontend calls GET /api/public/share/<token> → gets file info
3. If password-protected, the visitor enters the password
4. Frontend calls POST /api/public/share/<token>/download → downloads file
5. Backend validates the token, password, expiry, and download count
6. If all checks pass, returns the file content

SECURITY:
- Tokens are UUID4 — random, unguessable (128-bit entropy)
- Passwords are hashed with bcrypt (same as user passwords)
- Expired links return 410 Gone
- Over-limit links return 410 Gone
- Revoked links (is_active=False) return 404 Not Found
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.share_link import ShareLink
from app.models.file import File
from app.services.auth import hash_password, verify_password


# ═══════════════════════════════════════════════════════════
# Create Share Link
# ═══════════════════════════════════════════════════════════

def create_share_link(
    db: Session,
    owner_id: int,
    file_id: int,
    password: str | None = None,
    expires_in_hours: int | None = None,
    max_downloads: int | None = None,
) -> ShareLink:
    """
    Create a new share link for a file.

    Args:
        db: Database session
        owner_id: ID of the user creating the share
        file_id: ID of the file to share
        password: Optional password to protect the link
        expires_in_hours: Hours until the link expires (None = never)
        max_downloads: Max number of downloads allowed (None = unlimited)

    Returns:
        The newly created ShareLink

    Raises:
        ValueError: If the file doesn't exist, isn't owned by the user,
                    or is a folder (only files can be shared)
    """
    # Verify the file exists and belongs to this user
    file = (
        db.query(File)
        .filter(File.id == file_id, File.owner_id == owner_id)
        .first()
    )
    if file is None:
        raise ValueError("File not found")
    if file.is_folder:
        raise ValueError("Folders cannot be shared — only files can be shared")

    # Generate a unique token
    token = str(uuid.uuid4())

    # Calculate expiry
    expires_at = None
    if expires_in_hours is not None:
        expires_at = datetime.now(timezone.utc) + timedelta(hours=expires_in_hours)

    # Hash the password if provided
    hashed_pw = None
    is_pw_protected = False
    if password:
        hashed_pw = hash_password(password)
        is_pw_protected = True

    share = ShareLink(
        token=token,
        file_id=file_id,
        owner_id=owner_id,
        is_password_protected=is_pw_protected,
        hashed_password=hashed_pw,
        expires_at=expires_at,
        max_downloads=max_downloads,
        download_count=0,
        is_active=True,
    )

    db.add(share)
    db.commit()
    db.refresh(share)

    return share


# ═══════════════════════════════════════════════════════════
# List / Get Share Links (for authenticated owner)
# ═══════════════════════════════════════════════════════════

def list_share_links(db: Session, owner_id: int) -> list[ShareLink]:
    """
    List all share links created by a user, newest first.

    Returns active and inactive links so the owner can see their history.
    """
    return (
        db.query(ShareLink)
        .filter(ShareLink.owner_id == owner_id)
        .order_by(ShareLink.created_at.desc())
        .all()
    )


def get_share_link_by_id(
    db: Session, owner_id: int, share_id: int
) -> ShareLink | None:
    """Get a specific share link by ID, with ownership check."""
    return (
        db.query(ShareLink)
        .filter(ShareLink.id == share_id, ShareLink.owner_id == owner_id)
        .first()
    )


# ═══════════════════════════════════════════════════════════
# Revoke / Delete Share Link (for authenticated owner)
# ═══════════════════════════════════════════════════════════

def revoke_share_link(db: Session, owner_id: int, share_id: int) -> ShareLink:
    """
    Revoke a share link (set is_active=False).

    This instantly prevents anyone from using the link, without
    deleting the record (so the owner can see it in their history).

    Raises:
        ValueError: If share link not found or not owned by user
    """
    share = get_share_link_by_id(db, owner_id, share_id)
    if share is None:
        raise ValueError("Share link not found")

    share.is_active = False
    db.commit()
    db.refresh(share)

    return share


def delete_share_link(db: Session, owner_id: int, share_id: int) -> bool:
    """
    Permanently delete a share link.

    Raises:
        ValueError: If share link not found or not owned by user
    """
    share = get_share_link_by_id(db, owner_id, share_id)
    if share is None:
        raise ValueError("Share link not found")

    db.delete(share)
    db.commit()
    return True


# ═══════════════════════════════════════════════════════════
# Public Access (for anonymous visitors)
# ═══════════════════════════════════════════════════════════

def get_share_by_token(db: Session, token: str) -> ShareLink | None:
    """
    Look up a share link by its public token.

    Returns None if the token doesn't exist or the link has been revoked.
    Does NOT check expiry or download limits — that's done in validate_share().
    """
    return (
        db.query(ShareLink)
        .filter(ShareLink.token == token, ShareLink.is_active == True)  # noqa: E712
        .first()
    )


def is_share_expired(share: ShareLink) -> bool:
    """Check if a share link has expired."""
    if share.expires_at is None:
        return False
    expires_at = share.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) > expires_at


def is_download_limit_reached(share: ShareLink) -> bool:
    """Check if a share link has exceeded its download limit."""
    if share.max_downloads is None:
        return False
    return share.download_count >= share.max_downloads


def validate_share_download(
    db: Session,
    token: str,
    password: str | None = None,
) -> tuple[ShareLink, File]:
    """
    Validate a public download request.

    Checks:
    1. Token exists and link is active
    2. Link hasn't expired
    3. Download limit hasn't been reached
    4. Password is correct (if required)

    Returns:
        Tuple of (ShareLink, File) if all checks pass

    Raises:
        ValueError: With a descriptive message if any check fails
    """
    share = get_share_by_token(db, token)
    if share is None:
        raise ValueError("Share link not found or has been revoked")

    if is_share_expired(share):
        raise ValueError("This share link has expired")

    if is_download_limit_reached(share):
        raise ValueError("Download limit has been reached for this link")

    # Check password
    if share.is_password_protected:
        if not password:
            raise ValueError("This share link requires a password")
        if not verify_password(password, share.hashed_password):
            raise ValueError("Incorrect password")

    # Get the associated file
    file = db.query(File).filter(File.id == share.file_id).first()
    if file is None:
        raise ValueError("The shared file no longer exists")

    # Increment download count
    share.download_count += 1
    db.commit()
    db.refresh(share)

    return share, file

