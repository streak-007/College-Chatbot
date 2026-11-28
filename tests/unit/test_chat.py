"""Integration/unit tests for jcetbot.api.chat (S3-01..S3-09, S3-12)."""

from __future__ import annotations

import uuid
from pathlib import Path

import httpx
import pytest

from app import create_app
from jcetbot.config import Settings
from jcetbot.security.headers import SECURITY_HEADERS
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-01")
@pytest.mark.req("FR-02")
@pytest.mark.parametrize(
    ("question", "expected_slug"),
    [
        ("When is the library open?", "library-timings"),
        ("What are the college visiting hours?", "contact-visiting-hours"),
        ("Which bus routes does the college have?", "transport-bus-routes"),
        ("How do I contact the college office?", "contact-phone-email"),
        ("Who is the Principal of JCET Hubballi?", "departments-principal"),
    ],
)
def test_chat_happy_path_returns_documented_json(question: str, expected_slug: str) -> None:
    """S3-01 & S3-12: Happy path returns 200, unique UUID request_id, and expected FAQ."""
    client = create_app(Settings(app_env="test")).test_client()
    r1 = client.post("/api/chat", json={"question": question})
    r2 = client.post("/api/chat", json={"question": question})
    assert r1.status_code == 200
    d1 = r1.get_json()
    d2 = r2.get_json()

    assert uuid.UUID(d1["request_id"])
    assert d1["request_id"] != d2["request_id"]
    assert d1["route"] == "lexical"
    assert d1["faq_ids"] == [expected_slug]
    assert d1["sources"][0]["url"].startswith("https://")
    assert d1["last_verified"] == "2026-11-27"
    assert d1["degraded"] is False
    assert "disclaimer" in d1


@pytest.mark.req("FR-04")
def test_chat_rejects_invalid_inputs_without_tracebacks() -> None:
    """S3-02/03/04/07: 400, 413, 415 responses never contain Tracebacks or file paths."""
    client = create_app(Settings(app_env="test")).test_client()

    r_415 = client.post("/api/chat", data="{}", content_type="text/plain")
    assert r_415.status_code == 415

    r_413 = client.post("/api/chat", json={"question": "a" * 2500})
    assert r_413.status_code == 413

    for bad in ({}, {"question": "   "}, {"question": 123}, {"question": "x" * 301}):
        r_400 = client.post("/api/chat", json=bad)
        assert r_400.status_code == 400
        body = r_400.get_data(as_text=True)
        assert "Traceback" not in body
        assert "jcetbot" not in body


def test_chat_rate_limit_returns_429_with_retry_after() -> None:
    """S3-05: Exceeding rate_limit_per_min returns 429 with Retry-After."""
    client = create_app(Settings(app_env="test", rate_limit_per_min=2)).test_client()
    assert client.post("/api/chat", json={"question": "library timings"}).status_code == 200
    assert client.post("/api/chat", json={"question": "library timings"}).status_code == 200
    r_429 = client.post("/api/chat", json={"question": "library timings"})
    assert r_429.status_code == 429
    assert int(r_429.headers["Retry-After"]) >= 1


@pytest.mark.req("FR-03")
def test_chat_oos_returns_fallback_with_verified_contacts() -> None:
    """S3-09: Out-of-scope question returns fallback with verified office contacts."""
    client = create_app(Settings(app_env="test")).test_client()
    resp = client.post("/api/chat", json={"question": "who won the cricket match yesterday"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["route"] == "fallback"
    assert "0836-2002117" in data["answer"]
    assert "contactus@jcethbl.edu.in" in data["answer"]


@pytest.mark.req("NFR-03")
def test_chat_xss_and_static_security_headers() -> None:
    """S3-06 & S3-08: XSS payload handled safely and static files include security headers."""
    client = create_app(Settings(app_env="local")).test_client()
    r_chat = client.post("/api/chat", json={"question": "<script>alert(1)</script> library"})
    assert r_chat.status_code == 200
    for path in ("/", "/css/app.css", "/js/app.js"):
        r_static = client.get(path)
        assert r_static.status_code == 200
        for hdr, val in SECURITY_HEADERS.items():
            assert r_static.headers.get(hdr) == val


def test_chat_returns_503_when_snapshot_missing(tmp_path: Path) -> None:
    """Missing snapshot degrades chat to 503 unavailable."""
    client = create_app(
        Settings(app_env="test"), snapshot_path=tmp_path / "missing.json"
    ).test_client()
    resp = client.post("/api/chat", json={"question": "When is the library open?"})
    assert resp.status_code == 503
    assert resp.get_json()["error"]["code"] == "unavailable"


@pytest.mark.req("FR-08")
def test_chat_degraded_true_when_supabase_unavailable() -> None:
    """S4-06: When Supabase fails, /api/chat still returns 200 from snapshot with degraded=True."""

    def _fail(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    sb = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "chat_degraded_test",
        transport=httpx.MockTransport(_fail),
        sleep_fn=lambda _s: None,
    )
    client = create_app(Settings(app_env="test"), supabase_client=sb).test_client()
    resp = client.post("/api/chat", json={"question": "When is the library open?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["degraded"] is True
    assert data["route"] == "lexical"
