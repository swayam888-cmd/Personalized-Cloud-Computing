"""
Pluggable Object Storage Abstraction
====================================
Decouples file persistence from any single storage engine so the platform
can seamlessly switch between:
  - local: user-isolated filesystem directory (default for dev / single node)
  - minio: S3-compatible MinIO object storage (for containerized / scalable cloud)

Every object is addressed by a logical key: "<user_id>/<uuid>".
Database rows (File.storage_path) remain identical across both backends.
"""

from __future__ import annotations

import io
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO

from app.core.config import settings

logger = logging.getLogger(__name__)

STREAM_CHUNK_SIZE = 64 * 1024  # 64 KB


class StorageBackendError(RuntimeError):
    """Raised when the configured storage backend fails an operation."""


class StorageBackend(ABC):
    """Contract implemented by all file storage backends."""

    name: str

    @abstractmethod
    def put_object(
        self,
        key: str,
        data: bytes | BinaryIO,
        size: int,
        content_type: str = "application/octet-stream",
    ) -> None:
        """Persist raw bytes or a binary stream under `key`."""

    @abstractmethod
    def get_object_bytes(self, key: str) -> bytes:
        """Read the complete content of `key` (used by backup archiving)."""

    @abstractmethod
    def iter_object_chunks(
        self, key: str, chunk_size: int = STREAM_CHUNK_SIZE
    ) -> Iterator[bytes]:
        """Stream `key` in fixed-size chunks for HTTP download responses."""

    @abstractmethod
    def delete_object(self, key: str) -> None:
        """Delete `key` if present (idempotent)."""

    @abstractmethod
    def object_exists(self, key: str) -> bool:
        """Return True if `key` exists in the backend."""

    @abstractmethod
    def list_objects(self, prefix: str = "") -> list[str]:
        """Return all object keys matching `prefix`."""

    def get_local_path(self, key: str) -> Path | None:
        """Return an absolute filesystem path when backed by local disk, else None."""
        return None

    @abstractmethod
    def health_check(self) -> dict:
        """Return non-sensitive connectivity status and latency."""


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage rooted at `settings.resolved_storage_dir`."""

    name = "local"

    def __init__(self, root_dir: Path | None = None):
        self.root_dir = (root_dir or settings.resolved_storage_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        """Resolve `key` inside `root_dir`, rejecting path traversal attempts."""
        clean_key = key.lstrip("/")
        candidate = (self.root_dir / clean_key).resolve()
        if candidate != self.root_dir and self.root_dir not in candidate.parents:
            raise ValueError(f"Invalid storage key (path traversal blocked): {key}")
        return candidate

    def put_object(
        self,
        key: str,
        data: bytes | BinaryIO,
        size: int,
        content_type: str = "application/octet-stream",
    ) -> None:
        target = self._safe_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "wb") as f:
            if isinstance(data, bytes):
                f.write(data)
            else:
                while chunk := data.read(STREAM_CHUNK_SIZE):
                    f.write(chunk)

    def get_object_bytes(self, key: str) -> bytes:
        target = self._safe_path(key)
        if not target.is_file():
            raise FileNotFoundError(f"Object not found: {key}")
        return target.read_bytes()

    def iter_object_chunks(
        self, key: str, chunk_size: int = STREAM_CHUNK_SIZE
    ) -> Iterator[bytes]:
        target = self._safe_path(key)
        if not target.is_file():
            raise FileNotFoundError(f"Object not found: {key}")
        with open(target, "rb") as f:
            while chunk := f.read(chunk_size):
                yield chunk

    def delete_object(self, key: str) -> None:
        target = self._safe_path(key)
        if target.is_file():
            target.unlink()

    def object_exists(self, key: str) -> bool:
        return self._safe_path(key).is_file()

    def list_objects(self, prefix: str = "") -> list[str]:
        if not self.root_dir.exists():
            return []
        keys: list[str] = []
        for path in sorted(self.root_dir.rglob("*")):
            if path.is_file():
                rel = path.relative_to(self.root_dir).as_posix()
                if not prefix or rel.startswith(prefix):
                    keys.append(rel)
        return keys

    def get_local_path(self, key: str) -> Path | None:
        target = self._safe_path(key)
        return target if target.is_file() else None

    def health_check(self) -> dict:
        start = time.perf_counter()
        try:
            self.root_dir.mkdir(parents=True, exist_ok=True)
            writable = self.root_dir.is_dir()
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return {
                "backend": self.name,
                "status": "connected" if writable else "disconnected",
                "latency_ms": latency_ms,
                "detail": str(self.root_dir),
            }
        except Exception as exc:
            logger.exception("Local storage health check failed")
            return {
                "backend": self.name,
                "status": "disconnected",
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
                "detail": str(exc),
            }


class MinioStorageBackend(StorageBackend):
    """S3-compatible MinIO object storage backend."""

    name = "minio"

    def __init__(
        self,
        endpoint: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        bucket: str | None = None,
        secure: bool | None = None,
        client=None,
    ):
        self.endpoint = endpoint or settings.MINIO_ENDPOINT
        self.bucket = bucket or settings.MINIO_BUCKET
        self.secure = settings.MINIO_SECURE if secure is None else secure
        self._bucket_ready = False

        if client is not None:
            self._client = client
        else:
            try:
                from minio import Minio
            except ImportError as exc:
                raise StorageBackendError(
                    "The 'minio' package is required when STORAGE_BACKEND=minio. "
                    "Install it with: pip install -r requirements.txt"
                ) from exc

            self._client = Minio(
                self.endpoint,
                access_key=access_key or settings.MINIO_ACCESS_KEY,
                secret_key=secret_key or settings.MINIO_SECRET_KEY,
                secure=self.secure,
            )

    def _ensure_bucket(self) -> None:
        if self._bucket_ready:
            return
        if not self._client.bucket_exists(self.bucket):
            self._client.make_bucket(self.bucket)
            logger.info("Created MinIO bucket '%s'", self.bucket)
        self._bucket_ready = True

    def put_object(
        self,
        key: str,
        data: bytes | BinaryIO,
        size: int,
        content_type: str = "application/octet-stream",
    ) -> None:
        self._ensure_bucket()
        stream = io.BytesIO(data) if isinstance(data, bytes) else data
        self._client.put_object(
            self.bucket,
            key.lstrip("/"),
            stream,
            length=size,
            content_type=content_type,
        )

    def get_object_bytes(self, key: str) -> bytes:
        response = self._client.get_object(self.bucket, key.lstrip("/"))
        try:
            return response.read()
        finally:
            response.close()
            if hasattr(response, "release_conn"):
                response.release_conn()

    def iter_object_chunks(
        self, key: str, chunk_size: int = STREAM_CHUNK_SIZE
    ) -> Iterator[bytes]:
        response = self._client.get_object(self.bucket, key.lstrip("/"))
        try:
            while chunk := response.read(chunk_size):
                yield chunk
        finally:
            response.close()
            if hasattr(response, "release_conn"):
                response.release_conn()

    def delete_object(self, key: str) -> None:
        self._client.remove_object(self.bucket, key.lstrip("/"))

    def object_exists(self, key: str) -> bool:
        try:
            self._client.stat_object(self.bucket, key.lstrip("/"))
            return True
        except Exception as exc:
            code = getattr(exc, "code", "")
            if code in ("NoSuchKey", "NoSuchObject", "NoSuchBucket", "NotFound"):
                return False
            logger.warning("MinIO stat_object failed for '%s': %s", key, exc)
            return False

    def list_objects(self, prefix: str = "") -> list[str]:
        if not self._client.bucket_exists(self.bucket):
            return []
        objects = self._client.list_objects(
            self.bucket,
            prefix=prefix,
            recursive=True,
        )
        return sorted(obj.object_name for obj in objects if not obj.is_dir)

    def health_check(self) -> dict:
        start = time.perf_counter()
        try:
            exists = self._client.bucket_exists(self.bucket)
            if not exists:
                self._client.make_bucket(self.bucket)
                self._bucket_ready = True
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return {
                "backend": self.name,
                "status": "connected",
                "latency_ms": latency_ms,
                "detail": f"{self.endpoint}/{self.bucket}",
            }
        except Exception as exc:
            logger.warning("MinIO health check failed: %s", exc)
            return {
                "backend": self.name,
                "status": "disconnected",
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
                "detail": str(exc),
            }


@lru_cache(maxsize=1)
def get_storage_backend() -> StorageBackend:
    """Return the configured singleton storage backend instance."""
    backend_name = settings.STORAGE_BACKEND.strip().lower()
    if backend_name == "local":
        return LocalStorageBackend()
    if backend_name == "minio":
        return MinioStorageBackend()
    raise StorageBackendError(
        f"Unsupported STORAGE_BACKEND '{settings.STORAGE_BACKEND}'. "
        "Expected 'local' or 'minio'."
    )


def reset_storage_backend_cache() -> None:
    """Clear the cached backend instance (useful for tests or config reloads)."""
    get_storage_backend.cache_clear()
