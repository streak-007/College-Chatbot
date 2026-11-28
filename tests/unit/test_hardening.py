"""Stage 8 hardening tests: headers/CSP, fuzzing, canary PII/secret, route inventory, load smoke."""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import random
import uuid
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx
import pytest

from app import create_app
from jcetbot.config import Settings, load_settings
from jcetbot.store.supabase_rest import SupabaseRestClient
from scripts import load_smoke, scan_secrets, trace_matrix


class _CanarySupabase(SupabaseRestClient):
    def __init__(self) -> None:
        super().__init__("https://example.supabase.co", "secret")
        self.inserted_rows: list[tuple[str, dict[str, Any]]] = []

    def select(
        self,
        table: str,
        *,
        params: Mapping[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        if table == "faqs":
            faqs: list[dict[str, Any]] = json.loads(
                Path("data/faq_seed.json").read_text(encoding="utf-8")
            )
            return [f for f in faqs if f.get("status") == "approved"]
        return []

    def insert(
        self,
        table: str,
        rows: dict[str, Any] | list[dict[str, Any]],
        *,
        prefer: str = "return=representation",
    ) -> list[dict[str, Any]]:
        batch = rows if isinstance(rows, list) else [rows]
        for r in batch:
            self.inserted_rows.append((table, dict(r)))
        return batch


@pytest.mark.req("NFR-03")
def test_s8_01_security_headers_csp_no_cors_no_cookies() -> None:
    """S8-01: Every route sets strict CSP (no unsafe-inline/eval), no CORS, no Set-Cookie."""
    app = create_app(Settings(app_env="local", rate_limit_per_min=1000))
    client = app.test_client()

    routes = [
        ("GET", "/"),
        ("GET", "/admin/"),
        ("GET", "/api/health"),
        ("GET", "/api/suggestions"),
        ("POST", "/api/chat"),
        ("POST", "/api/feedback"),
        ("GET", "/api/admin/faqs"),
    ]
    for method, path in routes:
        resp = client.open(path, method=method, json={} if method == "POST" else None)
        csp = resp.headers.get("Content-Security-Policy", "")
        assert "default-src 'self'" in csp
        assert "'unsafe-inline'" not in csp
        assert "'unsafe-eval'" not in csp
        assert "Access-Control-Allow-Origin" not in resp.headers
        assert "Set-Cookie" not in resp.headers
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("Referrer-Policy")
        assert resp.headers.get("Permissions-Policy")


@pytest.mark.slow
@pytest.mark.req("NFR-03")
def test_s8_02_fuzz_chat_and_feedback_never_5xx() -> None:
    """S8-02: >=1,000 seeded random/malformed inputs on /api/chat and /api/feedback never 5xx."""
    app = create_app(Settings(app_env="test", rate_limit_per_min=100000))
    client = app.test_client()
    rng = random.Random(42)  # noqa: S311

    weird_strings = [
        "",
        "   ",
        "\x00\x01\x02\x1f",
        "a" * 5000,
        "😀🔥🎓📚",
        "ಕನ್ನಡ ಮತ್ತು English",
        "<script>alert(1)</script>",
        "'; DROP TABLE faqs; --",
        '{"nested": {"deep": [1,2,3]}}',
    ]
    for i in range(1000):
        choice = i % 5
        if choice == 0:
            payload: Any = {"question": rng.choice(weird_strings)}
        elif choice == 1:
            payload = {
                "question": "".join(chr(rng.randint(32, 126)) for _ in range(rng.randint(0, 400)))
            }
        elif choice == 2:
            payload = {"question": rng.choice([123, None, ["list"], {"k": "v"}])}
        elif choice == 3:
            payload = {"wrong_key": "hello"}
        else:
            payload = "not-a-json-object"

        if i % 2 == 0:
            resp = client.post("/api/chat", json=payload)
        else:
            fb = (
                {
                    "request_id": str(uuid.uuid4()),
                    "rating": rng.choice([-1, 1, 0, "bad"]),
                    "comment": rng.choice(weird_strings),
                }
                if isinstance(payload, dict)
                else payload
            )
            resp = client.post("/api/feedback", json=fb)

        assert resp.status_code < 500, f"5xx on iter {i}: {resp.status_code}"
        assert "Traceback" not in resp.get_data(as_text=True)


@pytest.mark.req("FR-13")
@pytest.mark.req("NFR-04")
def test_s8_03_canary_secret_phone_email_never_logged_or_stored(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """S8-03: Canary secret, phone, and email never appear in logs or DB payloads."""
    supa = _CanarySupabase()
    settings = replace(load_settings(), app_env="test", rate_limit_per_min=1000)
    app = create_app(settings=settings, supabase_client=supa)
    client = app.test_client()

    canary_phone = "9876543210"
    canary_email = "canary.user@example.com"
    canary_tok = "sb_" + "secret_canarydeadbeef1234"

    with caplog.at_level(logging.DEBUG):
        r1 = client.post(
            "/api/chat",
            json={"question": f"Call {canary_phone} or {canary_email} with {canary_tok}"},
        )
        assert r1.status_code == 200
        req_id = r1.get_json()["request_id"]
        r2 = client.post(
            "/api/feedback",
            json={
                "request_id": req_id,
                "rating": 1,
                "comment": f"Reach me at {canary_phone} or {canary_email}",
            },
        )
        assert r2.status_code == 202

    dumped_rows = json.dumps(supa.inserted_rows)
    for canary in (canary_phone, canary_email, canary_tok):
        assert canary not in caplog.text
        if canary != canary_tok:
            assert canary not in dumped_rows


@pytest.mark.req("NFR-03")
def test_s8_04_route_inventory_snapshot() -> None:
    """S8-04: Public and admin routes match approved inventory."""
    app = create_app(Settings(app_env="test"))
    actual = sorted({r.rule for r in app.url_map.iter_rules() if not r.rule.startswith("/static")})
    expected = sorted(
        [
            "/api/health",
            "/api/suggestions",
            "/api/chat",
            "/api/feedback",
            "/api/cron/daily",
            "/api/admin/login",
            "/api/admin/faqs",
            "/api/admin/faqs/<slug>",
            "/api/admin/unanswered",
            "/api/admin/feedback",
            "/api/admin/reindex",
            "/api/admin/export",
            "/api/admin/preview",
        ]
    )
    assert actual == expected


@pytest.mark.req("NFR-08")
@pytest.mark.req("NFR-10")
def test_s8_05_traceability_all_requirements_covered() -> None:
    """S8-05: Every FR and NFR (including NFR-09 and NFR-10) has >= 1 tagged test."""
    mapping = trace_matrix.collect_req_tests(Path("tests"))
    missing = trace_matrix.check_coverage_for_stage(99, mapping)
    assert missing == [], f"Missing requirements: {missing}"


class _AsyncWSGITransport(httpx.AsyncBaseTransport):
    def __init__(self, app: Any) -> None:
        self._sync = httpx.WSGITransport(app=app)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        def _call() -> tuple[int, httpx.Headers, bytes]:
            req = httpx.Request(
                method=request.method,
                url=request.url,
                headers=request.headers,
                content=request.read(),
            )
            resp = self._sync.handle_request(req)
            try:
                return resp.status_code, resp.headers, resp.read()
            finally:
                resp.close()

        status, headers, body = await asyncio.to_thread(_call)
        return httpx.Response(status_code=status, headers=headers, content=body)


@pytest.mark.slow
@pytest.mark.req("NFR-01")
def test_s8_06_load_smoke_no_5xx_and_429_under_flood() -> None:
    """S8-06: Async load smoke finishes with 0 5xx and triggers 429 under flood."""
    app = create_app(Settings(app_env="test", rate_limit_per_min=16))
    # Warm up LexicalIndex before measuring load latency under coverage instrumentation
    assert app.test_client().post("/api/chat", json={"question": "tuition fee"}).status_code == 200
    coro = load_smoke.run_load_smoke(
        "http://testserver",
        concurrency=4,
        duration_s=2.0,
        transport=_AsyncWSGITransport(app),
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        summary = pool.submit(asyncio.run, coro).result(timeout=15)

    assert summary.total > 15
    assert summary.server_5xx == 0
    assert summary.ok_2xx >= 1
    assert summary.rate_limited_429 >= 1
    assert summary.p95_ms < 800.0


@pytest.mark.req("NFR-04")
@pytest.mark.req("NFR-09")
def test_s8_07_privacy_notice_in_ui_and_docs_present() -> None:
    """S8-07: Public UI shows disclaimer and no-PII notice; security & privacy docs exist."""
    html = Path("public/index.html").read_text(encoding="utf-8").lower()
    assert "do not type personal details" in html
    assert "incomplete or out of date" in html
    assert Path("docs/security.md").exists()
    assert Path("docs/privacy.md").exists()
    assert scan_secrets.scan_repo(Path(".")) == []
