"""Unit tests for jcetbot.security.ratelimit (S3-05)."""

from __future__ import annotations

import pytest
from flask import Flask, request

from jcetbot.security.ratelimit import SlidingWindowRateLimiter, extract_client_ip, hash_ip


def test_sliding_window_rate_limiter_with_fake_clock() -> None:
    """S3-05: Blocks after limit with Retry-After and recovers after window elapses."""
    now = [100.0]
    limiter = SlidingWindowRateLimiter(limit=2, window_seconds=60.0, clock=lambda: now[0])

    assert limiter.check("ip1") == (True, 0)
    assert limiter.check("ip1") == (True, 0)
    allowed, retry_after = limiter.check("ip1")
    assert allowed is False
    assert retry_after >= 1

    # Different key still allowed
    assert limiter.check("ip2") == (True, 0)

    # Advance clock past window -> recovers
    now[0] = 161.0
    assert limiter.check("ip1") == (True, 0)


def test_extract_client_ip_and_hash_ip() -> None:
    """Extracts Vercel edge headers first, falls back to remote_addr, and hashes with HMAC."""
    app = Flask(__name__)
    with app.test_request_context(
        "/",
        headers={"X-Vercel-Forwarded-For": "203.0.113.5, 10.0.0.1"},
        environ_base={"REMOTE_ADDR": "127.0.0.1"},
    ):
        assert extract_client_ip(request) == "203.0.113.5"

    with app.test_request_context("/", environ_base={"REMOTE_ADDR": "127.0.0.1"}):
        assert extract_client_ip(request) == "127.0.0.1"

    digest = hash_ip("203.0.113.5", "my-salt")
    assert len(digest) == 64
    assert digest != "203.0.113.5"

    with pytest.raises(ValueError, match="limit"):
        SlidingWindowRateLimiter(limit=0)
    with pytest.raises(ValueError, match="window_seconds"):
        SlidingWindowRateLimiter(window_seconds=0)
