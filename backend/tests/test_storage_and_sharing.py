"""Storage, user isolation, sharing, and MinIO backend tests (Sprint 11)."""

import io
from types import SimpleNamespace

from fastapi.responses import StreamingResponse

from app.models.file import File
from app.models.user import User
from app.services import object_store, storage
from tests.test_helpers import CloudTestCase


class TestStorageAndSharing(CloudTestCase):
    def test_file_lifecycle_and_user_isolation(self):
        _, token_a = self.register_and_login("alice", "alice@example.com")
        _, token_b = self.register_and_login("bob", "bob@example.com")

        # Create folder & upload nested file
        folder = self.client.post(
            "/api/files/folder",
            json={"name": "Lectures"},
            headers=self.auth_headers(token_a),
        )
        self.assertEqual(folder.status_code, 201, folder.text)
        folder_id = folder.json()["id"]

        upload = self.client.post(
            f"/api/files/upload?parent_id={folder_id}",
            files={"file": ("notes.txt", b"university cloud notes", "text/plain")},
            headers=self.auth_headers(token_a),
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        file_id = upload.json()["id"]

        # Rename & download
        renamed = self.client.put(
            f"/api/files/{file_id}/rename",
            json={"name": "week1.txt"},
            headers=self.auth_headers(token_a),
        )
        self.assertEqual(renamed.status_code, 200)
        self.assertEqual(renamed.json()["name"], "week1.txt")

        dl = self.client.get(
            f"/api/files/{file_id}/download", headers=self.auth_headers(token_a)
        )
        self.assertEqual(dl.status_code, 200)
        self.assertEqual(dl.content, b"university cloud notes")

        # User B cannot read or delete User A's file
        self.assertEqual(
            self.client.get(
                f"/api/files/{file_id}", headers=self.auth_headers(token_b)
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/files/{file_id}", headers=self.auth_headers(token_b)
            ).status_code,
            404,
        )

        # Delete removes DB record and physical object on disk
        stored_before = list(self.storage_dir.rglob("*"))
        self.assertTrue(any(p.is_file() for p in stored_before))
        deleted = self.client.delete(
            f"/api/files/{file_id}", headers=self.auth_headers(token_a)
        )
        self.assertEqual(deleted.status_code, 204)
        stored_after = [p for p in self.storage_dir.rglob("*") if p.is_file()]
        self.assertEqual(stored_after, [])

    def test_quota_enforcement(self):
        user, token = self.register_and_login("alice", "alice@example.com")
        db = self.SessionLocal()
        try:
            db_user = db.query(User).filter(User.id == user["id"]).first()
            db_user.storage_quota_bytes = 10
            db.commit()
        finally:
            db.close()

        res = self.client.post(
            "/api/files/upload",
            files={"file": ("big.txt", b"0123456789ABCDEF", "text/plain")},
            headers=self.auth_headers(token),
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("quota", res.json()["detail"].lower())

    def test_share_link_password_limit_and_revoke(self):
        _, token = self.register_and_login("alice", "alice@example.com")
        upload = self.client.post(
            "/api/files/upload",
            files={"file": ("lab.pdf", b"%PDF-1.4 sample", "application/pdf")},
            headers=self.auth_headers(token),
        )
        file_id = upload.json()["id"]

        share = self.client.post(
            "/api/shares/",
            json={
                "file_id": file_id,
                "password": "sharepass",
                "expires_in_hours": 1,
                "max_downloads": 1,
            },
            headers=self.auth_headers(token),
        )
        self.assertEqual(share.status_code, 201, share.text)
        share_id = share.json()["id"]
        share_token = share.json()["token"]

        # Public info works anonymously
        info = self.client.get(f"/api/public/share/{share_token}")
        self.assertEqual(info.status_code, 200)
        self.assertTrue(info.json()["is_password_protected"])

        # Wrong password -> 403
        wrong = self.client.post(
            f"/api/public/share/{share_token}/download",
            json={"password": "nope"},
        )
        self.assertEqual(wrong.status_code, 403)

        # Valid password -> 200 and streams content
        ok = self.client.post(
            f"/api/public/share/{share_token}/download",
            json={"password": "sharepass"},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.content, b"%PDF-1.4 sample")

        # Second download exceeds max_downloads=1 -> 410 Gone
        over = self.client.post(
            f"/api/public/share/{share_token}/download",
            json={"password": "sharepass"},
        )
        self.assertEqual(over.status_code, 410)

        # Revoke -> 404
        rev = self.client.patch(
            f"/api/shares/{share_id}/revoke", headers=self.auth_headers(token)
        )
        self.assertEqual(rev.status_code, 200)
        self.assertEqual(
            self.client.get(f"/api/public/share/{share_token}").status_code, 404
        )

    def test_local_path_traversal_blocked_and_minio_streaming(self):
        local = object_store.LocalStorageBackend(self.storage_dir)
        with self.assertRaises(ValueError):
            local.put_object("../../escape.txt", b"bad", 3)

        class FakeResp:
            def __init__(self, payload: bytes):
                self._buf = io.BytesIO(payload)
            def read(self, n=-1):
                return self._buf.read(n)
            def close(self):
                pass
            def release_conn(self):
                pass

        class FakeMinio:
            def __init__(self):
                self.buckets = {}
                self.objects = {}
            def bucket_exists(self, b):
                return b in self.buckets
            def make_bucket(self, b):
                self.buckets[b] = True
            def put_object(self, b, k, stream, length, content_type):
                self.objects[(b, k)] = stream.read(length)
            def get_object(self, b, k):
                return FakeResp(self.objects[(b, k)])
            def remove_object(self, b, k):
                self.objects.pop((b, k), None)
            def stat_object(self, b, k):
                if (b, k) not in self.objects:
                    err = Exception("missing")
                    err.code = "NoSuchKey"
                    raise err
                return True
            def list_objects(self, b, prefix="", recursive=True):
                return [
                    SimpleNamespace(object_name=k, is_dir=False)
                    for (bk, k) in self.objects
                    if bk == b and k.startswith(prefix)
                ]

        fake = object_store.MinioStorageBackend(
            endpoint="minio:9000", bucket="test", client=FakeMinio()
        )
        fake.put_object("1/obj", b"minio-payload", 13, "text/plain")
        orig_fn = storage.get_storage_backend
        storage.get_storage_backend = lambda: fake
        try:
            fobj = File(
                id=1,
                name="demo.txt",
                is_folder=False,
                mime_type="text/plain",
                size_bytes=13,
                storage_path="1/obj",
                owner_id=1,
            )
            resp = storage.get_download_response(fobj)
            self.assertIsInstance(resp, StreamingResponse)
            self.assertIn("demo.txt", resp.headers["Content-Disposition"])
            self.assertEqual(resp.headers["Content-Length"], "13")
        finally:
            storage.get_storage_backend = orig_fn
