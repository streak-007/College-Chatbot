"""Unit tests for jcetbot.security.headers (S0-05)."""

from __future__ import annotations

import pytest

from app import create_app
from jcetbot.config import Settings
from jcetbot.security.headers import SECURITY_HEADERS


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize(
    ("method", "path", "expected_status"),
    [
        ("GET", "/api/health", 200),
        ("GET", "/nonexistent-route", 404),
        ("POST", "/api/health", 405),
    ],
)
def test_security_headers_present_on_all_responses(
    method: str, path: str, expected_status: int
) -> None:
    """S0-05: Security headers are attached to 200, 404, and 405 responses."""
    client = create_app(Settings(app_env="test")).test_client()
    resp = client.open(path, method=method)
    assert resp.status_code == expected_status
    for header, expected_val in SECURITY_HEADERS.items():
        assert resp.headers.get(header) == expected_val
