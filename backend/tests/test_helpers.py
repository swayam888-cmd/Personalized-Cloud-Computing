"""
Shared Isolated Test Harness
============================
Provides `CloudTestCase` (usable with both `python -m unittest` and `pytest`)
with an isolated temporary SQLite database, storage directory, backup folder,
and clean rate-limiter state so tests never touch live `cloud.db` or `storage/`.
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.middleware import reset_rate_limiter
from app.database.session import Base, get_db
from app.main import app
from app.models import Activity, File, ShareLink, User  # noqa: F401
from app.services import backup as backup_service
from app.services import object_store


class CloudTestCase(unittest.TestCase):
    """Base test case provisioning isolated DB, storage, backups, and client."""

    def setUp(self) -> None:
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="cloud_test_"))
        self.db_path = self.tmp_dir / "test_cloud.db"
        self.storage_dir = self.tmp_dir / "storage"
        self.backup_dir = self.tmp_dir / "backups"
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        self._orig_settings = {
            "DATABASE_URL": settings.DATABASE_URL,
            "STORAGE_BACKEND": settings.STORAGE_BACKEND,
            "STORAGE_DIR": settings.STORAGE_DIR,
            "BACKUP_DIR": settings.BACKUP_DIR,
            "BACKUP_RETENTION_COUNT": settings.BACKUP_RETENTION_COUNT,
            "MAX_FILE_SIZE_MB": settings.MAX_FILE_SIZE_MB,
            "DEFAULT_QUOTA_MB": settings.DEFAULT_QUOTA_MB,
            "RATE_LIMIT_ENABLED": settings.RATE_LIMIT_ENABLED,
            "RATE_LIMIT_AUTH_REQUESTS": settings.RATE_LIMIT_AUTH_REQUESTS,
            "RATE_LIMIT_PUBLIC_SHARE_REQUESTS": settings.RATE_LIMIT_PUBLIC_SHARE_REQUESTS,
            "RATE_LIMIT_DEFAULT_REQUESTS": settings.RATE_LIMIT_DEFAULT_REQUESTS,
            "RATE_LIMIT_AI_REQUESTS": settings.RATE_LIMIT_AI_REQUESTS,
            "TRUST_PROXY_HEADERS": settings.TRUST_PROXY_HEADERS,
            "AI_ENABLED": settings.AI_ENABLED,
            "OLLAMA_BASE_URL": settings.OLLAMA_BASE_URL,
            "OLLAMA_MODEL": settings.OLLAMA_MODEL,
            "AI_MAX_CONTEXT_CHARS": settings.AI_MAX_CONTEXT_CHARS,
        }
        self._orig_backup_engine = backup_service.engine
        self._orig_overrides = dict(app.dependency_overrides)

        settings.DATABASE_URL = f"sqlite:///{self.db_path}"
        settings.STORAGE_BACKEND = "local"
        settings.STORAGE_DIR = str(self.storage_dir)
        settings.BACKUP_DIR = str(self.backup_dir)
        settings.BACKUP_RETENTION_COUNT = 2
        settings.MAX_FILE_SIZE_MB = 1
        settings.RATE_LIMIT_ENABLED = True
        settings.RATE_LIMIT_AUTH_REQUESTS = 20
        settings.RATE_LIMIT_PUBLIC_SHARE_REQUESTS = 30
        settings.RATE_LIMIT_DEFAULT_REQUESTS = 120
        settings.TRUST_PROXY_HEADERS = False

        self.engine = create_engine(
            settings.DATABASE_URL,
            connect_args={"check_same_thread": False},
        )
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        Base.metadata.create_all(bind=self.engine)
        backup_service.engine = self.engine
        object_store.reset_storage_backend_cache()
        reset_rate_limiter()

        def _override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = _override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self._orig_overrides)
        backup_service.engine = self._orig_backup_engine
        self.engine.dispose()

        for key, value in self._orig_settings.items():
            setattr(settings, key, value)
        object_store.reset_storage_backend_cache()
        reset_rate_limiter()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def register_and_login(
        self,
        username: str = "alice",
        email: str = "alice@example.com",
        password: str = "StrongPass123!",
        role: str = "user",
    ) -> tuple[dict, str]:
        reg = self.client.post(
            "/api/auth/register",
            json={"username": username, "email": email, "password": password},
        )
        self.assertEqual(reg.status_code, 201, reg.text)
        user_data = reg.json()

        if role != "user":
            db = self.SessionLocal()
            try:
                db_user = db.query(User).filter(User.id == user_data["id"]).first()
                db_user.role = role
                db.commit()
            finally:
                db.close()

        login = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        return user_data, token

    @staticmethod
    def auth_headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}
