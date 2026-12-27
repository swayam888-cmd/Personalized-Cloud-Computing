"""Admin RBAC, detailed health, and backup archive tests (Sprint 11)."""

import json
import tarfile

from tests.test_helpers import CloudTestCase


class TestAdminAndBackups(CloudTestCase):
    def test_admin_rbac_and_self_suspend_guard(self):
        admin, admin_token = self.register_and_login(
            "admin", "admin@example.com", role="admin"
        )
        member, member_token = self.register_and_login("bob", "bob@example.com")

        # Regular user blocked from admin & detailed health endpoints
        self.assertEqual(
            self.client.get(
                "/api/admin/users", headers=self.auth_headers(member_token)
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/admin/backups", headers=self.auth_headers(member_token)
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/health/detailed", headers=self.auth_headers(member_token)
            ).status_code,
            403,
        )

        # Admin can inspect detailed health & update member quota
        detailed = self.client.get(
            "/api/health/detailed", headers=self.auth_headers(admin_token)
        )
        self.assertEqual(detailed.status_code, 200)
        self.assertEqual(detailed.json()["database"]["dialect"], "sqlite")
        self.assertEqual(detailed.json()["storage"]["backend"], "local")

        quota = self.client.put(
            f"/api/admin/users/{member['id']}/quota",
            json={"storage_quota_bytes": 2 * 1024 * 1024 * 1024},
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(quota.status_code, 200)

        # Admin cannot suspend self
        self_suspend = self.client.patch(
            f"/api/admin/users/{admin['id']}/status",
            json={"is_active": False},
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(self_suspend.status_code, 400)

    def test_backup_api_lifecycle_and_traversal_guard(self):
        _, admin_token = self.register_and_login(
            "admin", "admin@example.com", role="admin"
        )
        upload = self.client.post(
            "/api/files/upload",
            files={"file": ("thesis.txt", b"chapter 1", "text/plain")},
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(upload.status_code, 201)

        created = self.client.post(
            "/api/admin/backups", headers=self.auth_headers(admin_token)
        )
        self.assertEqual(created.status_code, 201, created.text)
        filename = created.json()["filename"]
        self.assertEqual(created.json()["object_count"], 1)

        # Archive contains manifest, database snapshot, and stored file
        archive_path = self.backup_dir / filename
        with tarfile.open(archive_path, "r:gz") as tar:
            names = tar.getnames()
            self.assertIn("manifest.json", names)
            self.assertIn("database/cloud.db", names)
            self.assertTrue(any(n.startswith("storage/") for n in names))
            manifest = json.loads(tar.extractfile("manifest.json").read().decode())
            self.assertEqual(manifest["table_counts"]["users"], 1)

        # List & download work
        listing = self.client.get(
            "/api/admin/backups", headers=self.auth_headers(admin_token)
        )
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()["backups"]), 1)

        dl = self.client.get(
            f"/api/admin/backups/{filename}/download",
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(dl.status_code, 200)
        self.assertTrue(len(dl.content) > 0)

        # Invalid filename rejected (traversal defense)
        bad = self.client.get(
            "/api/admin/backups/not-a-valid-backup.tar.gz/download",
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(bad.status_code, 400)

        # Delete removes archive
        deleted = self.client.delete(
            f"/api/admin/backups/{filename}",
            headers=self.auth_headers(admin_token),
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(archive_path.exists())
