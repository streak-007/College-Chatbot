"""Playwright + axe-core E2E tests for the Stage 7 Admin Console (S7-12, S7-14, A7-5)."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import httpx
import pytest
from axe_playwright_python.sync_playwright import Axe  # type: ignore[import-untyped]
from playwright.sync_api import Page
from werkzeug.serving import make_server

from app import create_app
from jcetbot.config import Settings
from jcetbot.security.auth import AdminAuthService
from jcetbot.store.supabase_rest import SupabaseRestClient


class _FakeE2ESupabase(SupabaseRestClient):
    def __init__(self) -> None:
        super().__init__("https://example.supabase.co", "secret")
        faqs_seed: list[dict[str, Any]] = json.loads(
            Path("data/faq_seed.json").read_text(encoding="utf-8")
        )
        self.faqs: dict[str, dict[str, Any]] = {str(f["slug"]): dict(f) for f in faqs_seed}
        self.counters: dict[str, int] = {}

    def select(
        self,
        table: str,
        *,
        params: Mapping[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        if table == "faqs":
            rows = list(self.faqs.values())
            if params and "status" in params and params["status"].startswith("eq."):
                st = params["status"][3:]
                rows = [r for r in rows if r.get("status") == st]
            if params and "slug" in params and params["slug"].startswith("eq."):
                sl = params["slug"][3:]
                rows = [r for r in rows if r.get("slug") == sl]
            return sorted(rows, key=lambda r: str(r.get("slug", "")))
        if table == "unanswered_queries":
            return [{"question_redacted": "bus timing", "times_asked": 2}]
        if table == "feedback":
            return [{"id": "fb-1", "rating": 1, "comment_redacted": "helpful"}]
        return []

    def insert(
        self,
        table: str,
        rows: dict[str, Any] | list[dict[str, Any]],
        *,
        prefer: str = "return=representation",
    ) -> list[dict[str, Any]]:
        batch = rows if isinstance(rows, list) else [rows]
        if table == "faqs":
            for r in batch:
                self.faqs[str(r["slug"])] = dict(r)
        return batch

    def patch(
        self,
        table: str,
        values: dict[str, Any],
        *,
        params: Mapping[str, str],
    ) -> list[dict[str, Any]]:
        if table == "faqs" and params.get("slug", "").startswith("eq."):
            slug = params["slug"][3:]
            if slug in self.faqs:
                self.faqs[slug].update(values)
                return [dict(self.faqs[slug])]
        return []

    def rpc(self, fn_name: str, args: Mapping[str, Any] | None = None) -> Any:
        if fn_name == "incr_counter":
            key = str((args or {}).get("p_key", ""))
            limit = int((args or {}).get("p_limit", 5))
            nxt = self.counters.get(key, 0) + 1
            if nxt > limit:
                return False
            self.counters[key] = nxt
            return True
        return []


def _fake_e2e_auth() -> AdminAuthService:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/token":
            body = json.loads(request.content.decode("utf-8"))
            if body.get("email") == "admin@jcet.edu" and body.get("password") == "AdminPass!123":
                return httpx.Response(
                    200,
                    json={
                        "access_token": "e2e-jwt-token",
                        "expires_in": 3600,
                        "user": {
                            "id": "adm-e2e",
                            "email": "admin@jcet.edu",
                            "app_metadata": {"role": "admin"},
                        },
                    },
                )
            return httpx.Response(400, json={"error": "invalid_grant"})
        if request.url.path == "/auth/v1/user":
            if request.headers.get("Authorization") == "Bearer e2e-jwt-token":
                return httpx.Response(
                    200,
                    json={
                        "id": "adm-e2e",
                        "email": "admin@jcet.edu",
                        "app_metadata": {"role": "admin"},
                    },
                )
            return httpx.Response(401)
        return httpx.Response(404)

    return AdminAuthService(
        "https://example.supabase.co",
        "pub-key",
        transport=httpx.MockTransport(handler),
    )


@pytest.fixture(scope="module")
def admin_server_url() -> Iterator[str]:
    """Start local Flask server with fake store/auth for Admin E2E."""
    supa = _FakeE2ESupabase()
    app = create_app(
        Settings(app_env="local", rate_limit_per_min=1000),
        supabase_client=supa,
    )
    app.config["ADMIN_AUTH"] = _fake_e2e_auth()
    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.mark.e2e
@pytest.mark.req("FR-09")
@pytest.mark.req("NFR-03")
@pytest.mark.req("NFR-06")
def test_admin_e2e_login_edit_chat_storage_and_axe(page: Page, admin_server_url: str) -> None:
    """S7-12, S7-14, A7-5: Login, edit FAQ, verify chat & no token in storage, axe clean."""
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(f"{admin_server_url}/admin/", wait_until="networkidle")

    # A7-5: noindex meta + robots.txt
    robots_meta = page.locator('meta[name="robots"]').get_attribute("content") or ""
    assert "noindex" in robots_meta.lower()
    robots_resp = page.request.get(f"{admin_server_url}/robots.txt")
    assert robots_resp.status == 200
    assert "Disallow: /admin/" in robots_resp.text()

    # S7-14: axe-core on login screen
    axe_login = Axe().run(page)
    serious_login = [
        v
        for v in axe_login.response.get("violations", [])
        if v.get("impact") in {"serious", "critical"}
    ]
    assert serious_login == []

    # Login
    page.locator("#login-email").fill("admin@jcet.edu")
    page.locator("#login-password").fill("AdminPass!123")
    page.locator('#login-form button[type="submit"]').click()
    page.locator("#dashboard-section").wait_for(state="visible", timeout=5000)

    # S7-12: Token must NOT be in localStorage, sessionStorage, or cookies
    storage_dump = page.evaluate(
        "() => ({ ls: {...localStorage}, ss: {...sessionStorage}, ck: document.cookie })"
    )
    assert "e2e-jwt-token" not in json.dumps(storage_dump)

    # S7-14: axe-core on dashboard
    axe_dash = Axe().run(page)
    serious_dash = [
        v
        for v in axe_dash.response.get("violations", [])
        if v.get("impact") in {"serious", "critical"}
    ]
    assert serious_dash == []

    # Edit an existing FAQ (library-timings) and save
    page.locator("#faq-search").fill("library-timings")
    edit_btn = page.locator('#faq-tbody button[data-slug="library-timings"]')
    edit_btn.wait_for(state="visible", timeout=5000)
    edit_btn.click()
    page.locator("#f-answer").fill(
        "The JCET Central Library is open 8:30 AM to 6:00 PM on weekdays (updated via admin)."
    )
    page.locator("#save-faq-btn").click()
    page.locator("#status-banner").wait_for(state="visible", timeout=5000)
    assert "Updated FAQ library-timings" in page.locator("#status-banner").inner_text()

    # Ask the public chatbot and verify it serves the updated answer
    page.goto(admin_server_url, wait_until="networkidle")
    page.locator("#question-input").fill("When is the library open?")
    page.locator("#question-input").press("Enter")
    page.locator("#chat-log .msg-bot").first.wait_for(state="visible", timeout=5000)
    assert "updated via admin" in page.locator("#chat-log").inner_text()
