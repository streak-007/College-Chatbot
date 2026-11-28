"""Unit and integration tests for /api/admin/* endpoints (S7-01..S7-11, S7-15)."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx
import pytest

from app import create_app
from jcetbot.config import load_settings
from jcetbot.security.auth import AdminAuthService
from jcetbot.store.supabase_rest import SupabaseRestClient
from scripts import check_rules


class _FakeAdminSupabase(SupabaseRestClient):
    def __init__(self) -> None:
        super().__init__("https://example.supabase.co", "secret")
        faqs_seed: list[dict[str, Any]] = json.loads(
            Path("data/faq_seed.json").read_text(encoding="utf-8")
        )
        self.faqs: dict[str, dict[str, Any]] = {str(f["slug"]): dict(f) for f in faqs_seed}
        self.audits: list[dict[str, Any]] = []
        self.chat_logs: list[dict[str, Any]] = []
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
            return [{"question_redacted": "bus route to gokul road", "times_asked": 4}]
        if table == "feedback":
            return [{"id": "fb-1", "rating": -1, "comment_redacted": "outdated fee"}]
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
        elif table == "admin_audit":
            self.audits.extend(dict(r) for r in batch)
        elif table == "chat_logs":
            self.chat_logs.extend(dict(r) for r in batch)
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


def _fake_auth_service() -> AdminAuthService:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/token":
            body = json.loads(request.content.decode("utf-8"))
            if body.get("email") == "admin@jcet.edu" and body.get("password") == "AdminPass!123":
                return httpx.Response(
                    200,
                    json={
                        "access_token": "tok-admin",
                        "expires_in": 3600,
                        "user": {
                            "id": "adm-1",
                            "email": "admin@jcet.edu",
                            "app_metadata": {"role": "admin"},
                        },
                    },
                )
            return httpx.Response(400, json={"error": "invalid_grant"})
        if request.url.path == "/auth/v1/user":
            auth = request.headers.get("Authorization", "")
            if auth == "Bearer tok-admin":
                return httpx.Response(
                    200,
                    json={
                        "id": "adm-1",
                        "email": "admin@jcet.edu",
                        "app_metadata": {"role": "admin"},
                    },
                )
            if auth == "Bearer tok-user":
                return httpx.Response(
                    200,
                    json={
                        "id": "usr-1",
                        "email": "user@jcet.edu",
                        "app_metadata": {"role": "viewer"},
                    },
                )
            return httpx.Response(401, json={"message": "expired"})
        return httpx.Response(404)

    return AdminAuthService(
        "https://example.supabase.co",
        "pub-key",
        transport=httpx.MockTransport(handler),
    )


def _make_admin_app() -> tuple[Any, _FakeAdminSupabase]:
    supa = _FakeAdminSupabase()
    settings = replace(
        load_settings(),
        app_env="test",
        gemini_embeddings_enabled=False,
        gemini_generation_enabled=False,
        rate_limit_per_min=10000,
    )
    app = create_app(settings=settings, supabase_client=supa)
    app.config["ADMIN_AUTH"] = _fake_auth_service()
    return app, supa


@pytest.mark.req("NFR-03")
def test_admin_url_map_meta_test() -> None:
    """S7-02: Every /api/admin/* route except /api/admin/login must have @admin_required."""
    app, _ = _make_admin_app()
    missing: list[str] = []
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith("/api/admin/") and rule.rule != "/api/admin/login":
            view_fn = app.view_functions[rule.endpoint]
            if not getattr(view_fn, "_admin_required", False):
                missing.append(f"{rule.rule} ({rule.endpoint})")
    assert missing == [], f"Unprotected admin routes: {missing}"


@pytest.mark.req("FR-09")
@pytest.mark.req("NFR-03")
@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/api/admin/faqs", None),
        ("POST", "/api/admin/faqs", None),
        ("GET", "/api/admin/faqs/tuition-fee-structure", None),
        ("PUT", "/api/admin/faqs/tuition-fee-structure", None),
        ("DELETE", "/api/admin/faqs/tuition-fee-structure", None),
        ("GET", "/api/admin/unanswered", None),
        ("GET", "/api/admin/feedback", None),
        ("POST", "/api/admin/reindex", None),
        ("GET", "/api/admin/export", None),
        ("GET", "/api/admin/preview?q=tuition", None),
    ],
)
def test_admin_authz_matrix(method: str, path: str, body: dict[str, Any] | None) -> None:
    """S7-01: Every /api/admin/* route enforces 401/401/401/403/non-401-403."""
    app, _ = _make_admin_app()
    client = app.test_client()

    r_none = client.open(path, method=method, json=body)
    assert r_none.status_code == 401

    r_bad_hdr = client.open(path, method=method, headers={"Authorization": "Basic abc"}, json=body)
    assert r_bad_hdr.status_code == 401

    r_exp = client.open(path, method=method, headers={"Authorization": "Bearer bad-tok"}, json=body)
    assert r_exp.status_code == 401

    r_user = client.open(
        path, method=method, headers={"Authorization": "Bearer tok-user"}, json=body
    )
    assert r_user.status_code == 403

    r_admin = client.open(
        path, method=method, headers={"Authorization": "Bearer tok-admin"}, json=body
    )
    assert r_admin.status_code not in {401, 403}


@pytest.mark.req("FR-09")
def test_admin_login_audit_validation_archive_cache_preview_reindex(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """S7-04..S7-11: Validation, provenance, archive, audit, cache, preview, reindex."""
    app, supa = _make_admin_app()
    client = app.test_client()

    with caplog.at_level(logging.INFO):
        login_resp = client.post(
            "/api/admin/login",
            json={"email": "admin@jcet.edu", "password": "AdminPass!123"},
        )
    assert login_resp.status_code == 200
    token = login_resp.get_json()["access_token"]
    assert "AdminPass!123" not in caplog.text
    assert token not in caplog.text

    hdr = {"Authorization": f"Bearer {token}"}

    # S7-05: ungrounded number -> 422
    bad_faq = {
        "slug": "new-bus-info",
        "category": "transport",
        "question": "Does JCET have bus route 99?",
        "aliases": [],
        "keywords": ["bus"],
        "answer": "Bus route 99999 costs Rs 50000 per year.",
        "facts": ["F-03"],
        "source_type": "college_office",
        "source_url": None,
        "status": "draft",
        "last_verified": None,
    }
    assert client.post("/api/admin/faqs", headers=hdr, json=bad_faq).status_code == 422

    # S7-06: approving without provenance -> 422
    no_prov = dict(bad_faq)
    no_prov["answer"] = "Contact 0836-2002117 for transport details."
    no_prov["source_type"] = "official_website"
    no_prov["status"] = "approved"
    assert client.post("/api/admin/faqs", headers=hdr, json=no_prov).status_code == 422

    # S7-08 & S7-09: valid create -> 201, audit written, cache invalidated for /api/chat
    valid_faq = dict(bad_faq)
    valid_faq["slug"] = "office-contact-hours"
    valid_faq["question"] = "What is the unique xylophone contact desk?"
    valid_faq["answer"] = "Call 0836-2002117 for xylophone desk assistance."
    valid_faq["status"] = "approved"
    valid_faq["last_verified"] = "2026-11-27"
    assert client.post("/api/admin/faqs", headers=hdr, json=valid_faq).status_code == 201
    assert any(
        a["action"] == "create_faq" and a["target"] == "office-contact-hours" for a in supa.audits
    )

    # S7-09: Next /api/chat sees the newly created FAQ immediately
    chat_resp = client.post("/api/chat", json={"question": "xylophone contact desk"})
    assert chat_resp.status_code == 200
    assert "0836-2002117" in chat_resp.get_json()["answer"]

    # S7-11: Preview does not write chat_logs
    logs_before = len(supa.chat_logs)
    prev_resp = client.get("/api/admin/preview?q=xylophone+contact+desk", headers=hdr)
    assert prev_resp.status_code == 200
    assert len(supa.chat_logs) == logs_before

    # S7-07: DELETE archives instead of deleting + audit
    del_resp = client.delete("/api/admin/faqs/office-contact-hours", headers=hdr)
    assert del_resp.status_code == 200
    assert supa.faqs["office-contact-hours"]["status"] == "archived"
    assert any(
        a["action"] == "archive_faq" and a["target"] == "office-contact-hours" for a in supa.audits
    )

    # S7-10: Reindex returns 409 when flags off
    assert client.post("/api/admin/reindex", headers=hdr).status_code == 409

    # Export / unanswered / feedback
    assert client.get("/api/admin/export", headers=hdr).status_code == 200
    assert client.get("/api/admin/unanswered", headers=hdr).status_code == 200
    assert client.get("/api/admin/feedback", headers=hdr).status_code == 200


@pytest.mark.req("NFR-03")
def test_admin_ui_passes_check_rules_no_inline_js_or_css() -> None:
    """S7-15: public/admin/* contains no inline JS/CSS, innerHTML, or CDN links."""
    errors: list[str] = []
    check_rules._check_public(Path("."), errors)
    assert errors == []
