"""Optional Ollama local AI assistant tests (Sprint 12)."""

from unittest.mock import patch

from app.core.config import settings
from app.core.middleware import reset_rate_limiter
from app.services import ai as ai_service
from tests.test_helpers import CloudTestCase


class TestAIAssistant(CloudTestCase):
    def test_disabled_by_default(self):
        _, token = self.register_and_login()
        settings.AI_ENABLED = False

        status_res = self.client.get(
            "/api/ai/status", headers=self.auth_headers(token)
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertFalse(status_res.json()["enabled"])
        self.assertFalse(status_res.json()["reachable"])

        chat_res = self.client.post(
            "/api/ai/chat",
            json={"prompt": "Hello"},
            headers=self.auth_headers(token),
        )
        self.assertEqual(chat_res.status_code, 503)

    def test_status_chat_summarize_and_isolation(self):
        _, token_a = self.register_and_login("alice", "alice@example.com")
        _, token_b = self.register_and_login("bob", "bob@example.com")
        settings.AI_ENABLED = True
        settings.AI_MAX_CONTEXT_CHARS = 25

        upload = self.client.post(
            "/api/files/upload",
            files={
                "file": (
                    "notes.md",
                    b"# Cloud Lecture\nThis document explains distributed storage in detail.",
                    "text/markdown",
                )
            },
            headers=self.auth_headers(token_a),
        )
        self.assertEqual(upload.status_code, 201)
        file_id = upload.json()["id"]

        bin_upload = self.client.post(
            "/api/files/upload",
            files={"file": ("photo.png", b"\x89PNG\r\n\x1a\n", "image/png")},
            headers=self.auth_headers(token_a),
        )
        bin_id = bin_upload.json()["id"]

        def fake_request(url, payload=None, timeout=None):
            if url.endswith("/api/tags"):
                return {"models": [{"name": "llama3.2:3b"}, {"name": "mistral:7b"}]}
            assert "Cloud Lecture" in payload["messages"][-1]["content"]
            return {
                "model": payload["model"],
                "message": {"content": "Summary of lecture notes."},
            }

        with patch.object(ai_service, "_request_json", side_effect=fake_request):
            st = self.client.get("/api/ai/status", headers=self.auth_headers(token_a))
            self.assertEqual(st.status_code, 200)
            self.assertTrue(st.json()["reachable"])
            self.assertEqual(st.json()["models"], ["llama3.2:3b", "mistral:7b"])

            summ = self.client.post(
                f"/api/ai/summarize/{file_id}",
                json={"model": "mistral:7b"},
                headers=self.auth_headers(token_a),
            )
            self.assertEqual(summ.status_code, 200, summ.text)
            self.assertEqual(summ.json()["answer"], "Summary of lecture notes.")
            self.assertTrue(summ.json()["context_truncated"])
            self.assertEqual(summ.json()["file_name"], "notes.md")

            # Cross-user file access blocked (404)
            other = self.client.post(
                f"/api/ai/summarize/{file_id}", headers=self.auth_headers(token_b)
            )
            self.assertEqual(other.status_code, 404)

            # Unsupported binary file rejected (400)
            bad_type = self.client.post(
                f"/api/ai/summarize/{bin_id}", headers=self.auth_headers(token_a)
            )
            self.assertEqual(bad_type.status_code, 400)

    def test_unreachable_ollama_and_rate_limit(self):
        _, token = self.register_and_login()
        settings.AI_ENABLED = True
        settings.RATE_LIMIT_AI_REQUESTS = 1
        reset_rate_limiter()

        with patch.object(
            ai_service,
            "_request_json",
            side_effect=ai_service.AIUnavailableError("Ollama offline"),
        ):
            r1 = self.client.post(
                "/api/ai/chat",
                json={"prompt": "Hi"},
                headers=self.auth_headers(token),
            )
            self.assertEqual(r1.status_code, 502)

            r2 = self.client.post(
                "/api/ai/chat",
                json={"prompt": "Hi again"},
                headers=self.auth_headers(token),
            )
            self.assertEqual(r2.status_code, 429)
