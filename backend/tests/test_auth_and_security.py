"""Authentication, security header, and rate-limiting tests (Sprint 11)."""

from app.core.config import settings
from app.core.middleware import reset_rate_limiter
from tests.test_helpers import CloudTestCase


class TestAuthAndSecurity(CloudTestCase):
    def test_register_login_and_me_flow(self):
        user, token = self.register_and_login()
        self.assertEqual(user["username"], "alice")
        self.assertNotIn("hashed_password", user)

        # Duplicate registration rejected
        dup = self.client.post(
            "/api/auth/register",
            json={
                "username": "alice",
                "email": "alice@example.com",
                "password": "StrongPass123!",
            },
        )
        self.assertEqual(dup.status_code, 400)

        # Wrong password rejected
        bad = self.client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "WrongPassword!"},
        )
        self.assertEqual(bad.status_code, 401)

        # Authenticated profile lookup succeeds
        me = self.client.get("/api/users/me", headers=self.auth_headers(token))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "alice@example.com")

        # Missing & invalid tokens rejected
        self.assertEqual(self.client.get("/api/users/me").status_code, 401)
        self.assertEqual(
            self.client.get("/api/users/me", headers=self.auth_headers("invalid")).status_code,
            401,
        )

    def test_security_headers_and_docs_csp_exception(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(
            res.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin"
        )
        self.assertIn("default-src 'none'", res.headers.get("Content-Security-Policy", ""))
        # Plain HTTP requests must not emit HSTS (keeps local HTTP LAN working)
        self.assertNotIn("Strict-Transport-Security", res.headers)

        # Docs route skips strict CSP so Swagger UI renders
        docs = self.client.get("/docs")
        self.assertEqual(docs.status_code, 200)
        self.assertNotIn("Content-Security-Policy", docs.headers)

        # Trusted HTTPS reverse-proxy header triggers HSTS
        settings.TRUST_PROXY_HEADERS = True
        https_res = self.client.get(
            "/api/health", headers={"X-Forwarded-Proto": "https"}
        )
        self.assertIn("Strict-Transport-Security", https_res.headers)

    def test_auth_rate_limiting_returns_429_with_headers(self):
        settings.RATE_LIMIT_AUTH_REQUESTS = 2
        reset_rate_limiter()

        payload = {"email": "nobody@example.com", "password": "wrong"}
        first = self.client.post("/api/auth/login", json=payload)
        second = self.client.post("/api/auth/login", json=payload)
        third = self.client.post("/api/auth/login", json=payload)

        self.assertEqual(first.status_code, 401)
        self.assertEqual(second.status_code, 401)
        self.assertEqual(third.status_code, 429)
        self.assertIn("Retry-After", third.headers)
        self.assertEqual(third.headers.get("X-RateLimit-Remaining"), "0")
        # Even 429 responses must carry security headers
        self.assertEqual(third.headers.get("X-Content-Type-Options"), "nosniff")

    def test_proxy_headers_ignored_when_untrusted(self):
        settings.RATE_LIMIT_AUTH_REQUESTS = 1
        settings.TRUST_PROXY_HEADERS = False
        reset_rate_limiter()

        r1 = self.client.post(
            "/api/auth/login",
            json={"email": "x@example.com", "password": "bad"},
            headers={"X-Forwarded-For": "1.1.1.1"},
        )
        r2 = self.client.post(
            "/api/auth/login",
            json={"email": "x@example.com", "password": "bad"},
            headers={"X-Forwarded-For": "2.2.2.2"},
        )
        self.assertEqual(r1.status_code, 401)
        # Same underlying client IP -> still blocked despite spoofed X-Forwarded-For
        self.assertEqual(r2.status_code, 429)
