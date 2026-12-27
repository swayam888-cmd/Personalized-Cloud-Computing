"""
Security & Rate-Limiting Middleware
===================================
Provides two dependency-free Starlette middlewares for production hardening:

1. SecurityHeadersMiddleware
   Attaches defensive HTTP headers to every response (including errors and
   429 rate-limit replies). Skips strict CSP on interactive docs routes
   (/docs, /redoc, /openapi.json) so Swagger UI and ReDoc continue to render.
   Emits HSTS only when the request arrived over HTTPS (so local HTTP LAN
   clients are never locked out).

2. RateLimitMiddleware
   Thread-safe sliding-window rate limiter keyed by (client_ip, bucket).
   - Tight limits on /api/auth/login and /api/auth/register (brute-force defense)
   - Moderate limits on /api/public/share/* (share password guessing defense)
   - General limit across remaining /api/* endpoints (/api/health exempt)
   Proxy headers (X-Real-IP / X-Forwarded-For) are trusted ONLY when
   TRUST_PROXY_HEADERS=true (e.g., behind Nginx in Docker Compose).
"""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings

DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")
EXEMPT_PATHS = ("/api/health", "/health", "/")


class InMemoryRateLimiter:
    """Thread-safe sliding-window rate limiter with bounded cleanup."""

    def __init__(self, cleanup_interval: float = 60.0):
        self._lock = threading.Lock()
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._last_cleanup = time.monotonic()
        self._cleanup_interval = cleanup_interval

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._last_cleanup = time.monotonic()

    def _cleanup(self, now: float, max_window: int) -> None:
        if now - self._last_cleanup < self._cleanup_interval:
            return
        cutoff = now - max_window
        stale_keys = [
            key
            for key, timestamps in self._hits.items()
            if not timestamps or timestamps[-1] <= cutoff
        ]
        for key in stale_keys:
            self._hits.pop(key, None)
        self._last_cleanup = now

    def allow(
        self, client_ip: str, bucket: str, limit: int, window_seconds: int
    ) -> tuple[bool, int, int]:
        """
        Check whether a request is allowed.

        Returns:
            (allowed, remaining_requests, retry_after_seconds)
        """
        now = time.monotonic()
        cutoff = now - window_seconds
        key = (client_ip, bucket)

        with self._lock:
            self._cleanup(now, window_seconds)
            timestamps = self._hits.get(key)
            if timestamps is None:
                timestamps = deque()
                self._hits[key] = timestamps

            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= limit:
                retry_after = max(1, int(timestamps[0] + window_seconds - now) + 1)
                return False, 0, retry_after

            timestamps.append(now)
            remaining = max(0, limit - len(timestamps))
            return True, remaining, 0


rate_limiter = InMemoryRateLimiter()


def reset_rate_limiter() -> None:
    """Clear all in-memory rate-limit counters (used by tests)."""
    rate_limiter.reset()


def _extract_client_ip(request: Request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _select_bucket(path: str) -> tuple[str, int] | None:
    if path in EXEMPT_PATHS or path.startswith(DOCS_PATHS):
        return None
    if path.startswith("/api/auth/login") or path.startswith("/api/auth/register"):
        return ("auth", settings.RATE_LIMIT_AUTH_REQUESTS)
    if path.startswith("/api/public/share/"):
        return ("public_share", settings.RATE_LIMIT_PUBLIC_SHARE_REQUESTS)
    if path.startswith("/api/ai/chat") or path.startswith("/api/ai/summarize"):
        return ("ai", settings.RATE_LIMIT_AI_REQUESTS)
    if path.startswith("/api/"):
        return ("default", settings.RATE_LIMIT_DEFAULT_REQUESTS)
    return None


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add baseline HTTP security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")

        if not request.url.path.startswith(DOCS_PATHS):
            response.headers.setdefault(
                "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
            )

        forwarded_proto = request.headers.get("x-forwarded-proto", "")
        is_https = request.url.scheme == "https" or (
            settings.TRUST_PROXY_HEADERS and forwarded_proto.lower() == "https"
        )
        if is_https:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforce per-IP sliding-window rate limits across API routes."""

    async def dispatch(self, request: Request, call_next):
        if not settings.RATE_LIMIT_ENABLED or request.method == "OPTIONS":
            return await call_next(request)

        selected = _select_bucket(request.url.path)
        if selected is None:
            return await call_next(request)

        bucket, limit = selected
        window = settings.RATE_LIMIT_WINDOW_SECONDS
        client_ip = _extract_client_ip(request)
        allowed, remaining, retry_after = rate_limiter.allow(
            client_ip, bucket, limit, window
        )

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
