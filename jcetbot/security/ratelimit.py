"""In-memory sliding-window rate limiter keyed by salted HMAC-SHA256 of client IP."""

from __future__ import annotations

import hashlib
import hmac
import math
import time
from collections import deque
from collections.abc import Callable

from flask import Request


def extract_client_ip(request: Request) -> str:
    """Extract trustworthy client IP (Vercel edge headers first, then remote_addr)."""
    for header in ("X-Vercel-Forwarded-For", "X-Forwarded-For"):
        raw = request.headers.get(header, "").strip()
        if raw:
            first = raw.split(",", 1)[0].strip()
            if first:
                return first
    return (request.remote_addr or "").strip() or "unknown"


def hash_ip(ip: str, salt: str) -> str:
    """Return 64-char hex salted HMAC-SHA256 of client IP."""
    key = (salt or "local-dev-default-salt").encode("utf-8")
    return hmac.new(key, ip.encode("utf-8"), hashlib.sha256).hexdigest()


class SlidingWindowRateLimiter:
    """Per-key sliding-window rate limiter with injectable clock."""

    def __init__(
        self,
        *,
        limit: int = 20,
        window_seconds: float = 60.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if limit <= 0:
            raise ValueError("limit must be > 0")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        self._limit = limit
        self._window = window_seconds
        self._clock = clock or time.monotonic
        self._buckets: dict[str, deque[float]] = {}

    def check(self, key: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = self._clock()
        cutoff = now - self._window
        bucket = self._buckets.setdefault(key, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self._limit:
            retry_after = max(1, math.ceil(bucket[0] + self._window - now))
            return False, retry_after

        bucket.append(now)
        return True, 0
