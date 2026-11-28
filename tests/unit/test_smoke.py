"""Unit tests for Stage 9 smoke script, deployment env parity, flags, and runbook (S9-01..S9-04)."""

from __future__ import annotations

import ast
import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from scripts import smoke


class _FakeSmokeState:
    health_status = 200
    health_db = "ok"
    include_headers = True
    chat_status = 200
    chat_slug: str | None = None
    oos_phone = "0836-2002117"
    cron_status = 401
    admin_status = 401
    robots_text = "User-agent: *\nDisallow: /admin/\n"
    inject_traceback = False


def _route_get(state: _FakeSmokeState, path: str) -> tuple[int, str, str]:
    if state.inject_traceback and path == "/":
        return 200, "Traceback (most recent call last):", "text/html"
    routes = {
        "/api/health": (
            state.health_status,
            json.dumps({"status": "ok", "version": "dev", "db": state.health_db, "llm": "off"}),
            "application/json",
        ),
        "/": (200, "<html><body>JCET FAQ</body></html>", "text/html"),
        "/api/cron/daily": (
            state.cron_status,
            json.dumps({"error": "unauthorized"}),
            "application/json",
        ),
        "/api/admin/faqs": (
            state.admin_status,
            json.dumps({"error": "unauthorized"}),
            "application/json",
        ),
        "/robots.txt": (200, state.robots_text, "text/plain"),
    }
    return routes.get(path, (404, "{}", "application/json"))


def _start_fake_server(state: _FakeSmokeState) -> Iterator[str]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send(self, code: int, body: str, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            if state.include_headers:
                self.send_header("Content-Security-Policy", "default-src 'self'")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
                self.send_header("Permissions-Policy", "geolocation=()")
                self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def do_GET(self) -> None:
            code, body, ctype = _route_get(state, self.path)
            self._send(code, body, ctype)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            req = json.loads(raw)
            q = str(req.get("question", ""))
            if q == smoke.OOS_QUESTION:
                self._send(
                    200,
                    json.dumps({"route": "fallback", "answer": f"Call {state.oos_phone}"}),
                )
                return
            mapping = dict(smoke.KNOWN_QA_CASES)
            slug = state.chat_slug or mapping.get(q, "unknown")
            self._send(
                state.chat_status,
                json.dumps({"route": "lexical", "faq_ids": [slug], "answer": "ok"}),
            )

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{srv.server_port}"
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(timeout=5)


@pytest.mark.req("NFR-02")
@pytest.mark.req("FR-11")
def test_s9_01_smoke_pass_and_failure_modes() -> None:
    """S9-01: smoke.py passes on healthy fake server and fails on every fault."""
    state = _FakeSmokeState()
    gen = _start_fake_server(state)
    url = next(gen)
    try:
        assert smoke.main(["--base-url", url]) == 0

        state.health_db = "degraded"
        assert smoke.main(["--base-url", url]) == 1
        state.health_db = "ok"

        state.include_headers = False
        assert smoke.main(["--base-url", url]) == 1
        state.include_headers = True

        state.inject_traceback = True
        assert smoke.main(["--base-url", url]) == 1
        state.inject_traceback = False

        state.chat_slug = "wrong-slug"
        assert smoke.main(["--base-url", url]) == 1
        state.chat_slug = None

        state.oos_phone = "000000"
        assert smoke.main(["--base-url", url]) == 1
        state.oos_phone = "0836-2002117"

        state.admin_status = 200
        assert smoke.main(["--base-url", url]) == 1
        state.admin_status = 401

        state.robots_text = "User-agent: *\nAllow: /\n"
        assert smoke.main(["--base-url", url]) == 1
    finally:
        gen.close()


@pytest.mark.req("NFR-08")
def test_s9_02_deployment_env_var_parity() -> None:
    """S9-02: docs/deployment.md documents every env var read in jcetbot/config.py."""
    tree = ast.parse(Path("jcetbot/config.py").read_text(encoding="utf-8"))
    config_vars: set[str] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            config_vars.add(node.args[0].value)

    dep_text = Path("docs/deployment.md").read_text(encoding="utf-8")
    missing = sorted(v for v in config_vars if f"`{v}`" not in dep_text)
    assert missing == [], f"Missing from docs/deployment.md: {missing}"


@pytest.mark.req("NFR-07")
def test_s9_03_no_gemini_flag_true_in_committed_env_or_docs() -> None:
    """S9-03: No committed .env* or doc example sets GEMINI_*_ENABLED=true."""
    for path in (Path(".env.example"), Path("docs/deployment.md")):
        text = path.read_text(encoding="utf-8").lower()
        assert "gemini_embeddings_enabled=true" not in text
        assert "gemini_generation_enabled=true" not in text


@pytest.mark.req("NFR-02")
def test_s9_04_runbook_has_all_required_incident_headings() -> None:
    """S9-04: docs/runbook.md contains all required incident and operational headings."""
    text = Path("docs/runbook.md").read_text(encoding="utf-8").lower()
    for heading in (
        "supabase paused",
        "gemini quota",
        "vercel usage near limits",
        "bad kb answer",
        "key rotation",
        "ip_hash_salt",
        "rollback",
        "dependency update",
        "monthly kb review",
        "quarterly quota",
    ):
        assert heading in text, f"Missing runbook section: {heading}"
