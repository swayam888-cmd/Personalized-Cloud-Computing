"""
Backup & Archive Service
========================
Creates, lists, downloads, and prunes portable `.tar.gz` backup archives
covering both database metadata and stored file objects (local or MinIO).

ARCHIVE LAYOUT (`backup-YYYYMMDDTHHMMSSZ.tar.gz`):
    manifest.json             Metadata (timestamp, backend, dialect, counts)
    database/cloud.db         SQLite atomic backup (when using SQLite)
    database/tables.json      Portable JSON table dump (when using PostgreSQL
                              without pg_dump, ensuring backups always work)
    database/cloud.dump       PostgreSQL custom-format dump (when pg_dump exists)
    storage/<user_id>/<uuid>  All objects retrieved via the active StorageBackend

WHY sqlite3.Connection.backup()?
Copying a live SQLite file with shutil.copy can capture a half-written page.
SQLite's online backup API produces a transactionally consistent snapshot
even while the API server handles requests.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.database.session import Base, engine
from app.models import Activity, File, ShareLink, User  # noqa: F401
from app.services.object_store import get_storage_backend

BACKUP_NAME_PATTERN = re.compile(r"^backup-\d{8}T\d{6}(?:-\d+)?Z\.tar\.gz$")


def _get_backup_dir() -> Path:
    backup_dir = settings.resolved_backup_dir.resolve()
    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def _validate_backup_filename(filename: str) -> Path:
    """Reject traversal attempts and return a safe absolute archive path."""
    if not BACKUP_NAME_PATTERN.match(filename):
        raise ValueError("Invalid backup filename")
    backup_dir = _get_backup_dir()
    candidate = (backup_dir / filename).resolve()
    if backup_dir not in candidate.parents:
        raise ValueError("Invalid backup filename")
    return candidate


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _export_tables_json(dest_path: Path) -> dict[str, int]:
    """Export all SQLAlchemy tables in dependency order to portable JSON."""
    data: dict[str, list[dict[str, Any]]] = {}
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            rows = conn.execute(table.select()).mappings().all()
            data[table.name] = [
                {k: _serialize_value(v) for k, v in row.items()}
                for row in rows
            ]
            counts[table.name] = len(rows)
    dest_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return counts


def _backup_sqlite(db_path: Path, dest_path: Path) -> None:
    """Create a consistent online snapshot of a SQLite database file."""
    with closing(sqlite3.connect(str(db_path))) as src, closing(
        sqlite3.connect(str(dest_path))
    ) as dst:
        src.backup(dst)


def _backup_postgres(db_url: str, db_dir: Path) -> tuple[str, dict[str, int]]:
    """Use pg_dump when available; always fall back to portable JSON export."""
    pg_dump = shutil.which("pg_dump")
    if pg_dump:
        dump_file = db_dir / "cloud.dump"
        result = subprocess.run(
            [pg_dump, "--format=custom", "--no-owner", "--file", str(dump_file), db_url],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0 and dump_file.exists():
            # Also record row counts without dumping duplicate payloads
            counts: dict[str, int] = {}
            with engine.connect() as conn:
                for table in Base.metadata.sorted_tables:
                    counts[table.name] = len(conn.execute(table.select()).all())
            return "pg_dump", counts

    counts = _export_tables_json(db_dir / "tables.json")
    return "json_export", counts


def _add_bytes_to_tar(tar: tarfile.TarFile, arcname: str, payload: bytes) -> None:
    info = tarfile.TarInfo(name=arcname)
    info.size = len(payload)
    info.mtime = int(datetime.now(timezone.utc).timestamp())
    tar.addfile(info, io.BytesIO(payload))


def create_backup(include_storage: bool = True) -> dict[str, Any]:
    """
    Create a timestamped `.tar.gz` backup archive and enforce retention policy.

    Returns metadata for the newly created backup archive.
    """
    backup_dir = _get_backup_dir()
    now = datetime.now(timezone.utc)
    base_stamp = now.strftime("%Y%m%dT%H%M%S")
    filename = f"backup-{base_stamp}Z.tar.gz"
    suffix = 1
    while (backup_dir / filename).exists():
        filename = f"backup-{base_stamp}-{suffix}Z.tar.gz"
        suffix += 1
    archive_path = backup_dir / filename

    backend = get_storage_backend()
    db_url = settings.resolved_database_url
    db_dialect = engine.dialect.name
    table_counts: dict[str, int] = {}
    object_count = 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        db_dir = tmp_path / "database"
        db_dir.mkdir(parents=True, exist_ok=True)

        with tarfile.open(archive_path, "w:gz") as tar:
            # 1. Database snapshot
            if settings.is_sqlite:
                sqlite_file = Path(db_url.replace("sqlite:///", "", 1))
                if sqlite_file.is_file():
                    snapshot_path = db_dir / "cloud.db"
                    _backup_sqlite(sqlite_file, snapshot_path)
                    tar.add(snapshot_path, arcname="database/cloud.db")
                    db_method = "sqlite_backup"
                else:
                    db_method = "missing"
                with engine.connect() as conn:
                    for table in Base.metadata.sorted_tables:
                        table_counts[table.name] = len(conn.execute(table.select()).all())
            else:
                db_method, table_counts = _backup_postgres(db_url, db_dir)
                for db_file in sorted(db_dir.iterdir()):
                    tar.add(db_file, arcname=f"database/{db_file.name}")

            # 2. Stored file objects (works for both local disk and MinIO)
            if include_storage:
                for key in backend.list_objects():
                    payload = backend.get_object_bytes(key)
                    _add_bytes_to_tar(tar, f"storage/{key}", payload)
                    object_count += 1

            # 3. Manifest
            manifest = {
                "format_version": 1,
                "created_at": now.isoformat(),
                "app_version": settings.APP_VERSION,
                "database_dialect": db_dialect,
                "database_backup_method": db_method,
                "storage_backend": backend.name,
                "include_storage": include_storage,
                "table_counts": table_counts,
                "object_count": object_count,
            }
            _add_bytes_to_tar(
                tar,
                "manifest.json",
                json.dumps(manifest, indent=2).encode("utf-8"),
            )

    pruned = prune_old_backups(settings.BACKUP_RETENTION_COUNT)
    stat = archive_path.stat()
    return {
        "filename": filename,
        "size_bytes": stat.st_size,
        "created_at": now.isoformat(),
        "storage_backend": backend.name,
        "database_dialect": db_dialect,
        "database_backup_method": manifest["database_backup_method"],
        "table_counts": table_counts,
        "object_count": object_count,
        "pruned_count": len(pruned),
    }


def list_backups() -> list[dict[str, Any]]:
    """List existing backup archives newest-first."""
    backup_dir = _get_backup_dir()
    archives = []
    for path in backup_dir.iterdir():
        if path.is_file() and BACKUP_NAME_PATTERN.match(path.name):
            stat = path.stat()
            created_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
            archives.append(
                {
                    "filename": path.name,
                    "size_bytes": stat.st_size,
                    "created_at": created_at,
                }
            )
    archives.sort(key=lambda item: item["filename"], reverse=True)
    return archives


def get_backup_summary() -> dict[str, Any]:
    """Return lightweight summary metrics for health endpoints."""
    archives = list_backups()
    total_size = sum(a["size_bytes"] for a in archives)
    return {
        "count": len(archives),
        "total_size_bytes": total_size,
        "latest_backup": archives[0]["created_at"] if archives else None,
        "retention_count": settings.BACKUP_RETENTION_COUNT,
    }


def get_backup_path(filename: str) -> Path:
    """Return verified absolute path for an existing backup archive."""
    path = _validate_backup_filename(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Backup '{filename}' not found")
    return path


def delete_backup(filename: str) -> bool:
    """Delete a backup archive after validating its filename."""
    path = get_backup_path(filename)
    path.unlink()
    return True


def prune_old_backups(keep: int | None = None) -> list[str]:
    """Delete archives beyond the newest `keep` backups."""
    limit = settings.BACKUP_RETENTION_COUNT if keep is None else keep
    if limit <= 0:
        return []
    archives = list_backups()
    to_remove = archives[limit:]
    removed: list[str] = []
    for item in to_remove:
        path = _validate_backup_filename(item["filename"])
        if path.is_file():
            path.unlink()
            removed.append(item["filename"])
    return removed
