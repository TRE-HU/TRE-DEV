"""In-memory sliding-window rate limiter for abuse-prone authentication, onboarding, and proxy routes."""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import Request

from app.core.config import Settings
from app.core.exceptions import TooManyRequestsError


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter (OWASP API4 / A07)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}

    def check(
        self,
        key: str,
        *,
        max_requests: int,
        window_seconds: int,
        enabled: bool = True,
    ) -> None:
        if not enabled or max_requests <= 0 or window_seconds <= 0:
            return
        now = time.monotonic()
        cutoff = now - float(window_seconds)
        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise TooManyRequestsError("Too many requests. Please wait a moment and try again.")
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()


def client_ip(request: Request) -> str:
    """Extract client IP safely (first X-Forwarded-For hop if present, else direct socket peer)."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    request: Request,
    settings: Settings,
    *,
    scope: str,
    subject: str | None = None,
    max_requests: int | None = None,
    window_seconds: int | None = None,
) -> None:
    ident = subject or client_ip(request)
    rate_limiter.check(
        f"{scope}:{ident}",
        max_requests=max_requests or settings.rate_limit_max_requests,
        window_seconds=window_seconds or settings.rate_limit_window_seconds,
        enabled=settings.rate_limit_enabled,
    )
