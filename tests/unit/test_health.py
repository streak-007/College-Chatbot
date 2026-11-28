"""Unit tests for jcetbot.api.health (S0-03, S0-04)."""

from __future__ import annotations

import httpx
import pytest

from app import create_app
from jcetbot.config import Settings
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-11")
def test_health_returns_200_with_exact_keys() -> None:
    """S0-03: /api/health returns 200 with exact documented keys."""
    client = create_app(Settings(app_env="test", version="abc1234")).test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data == {
        "status": "ok",
        "version": "abc1234",
        "db": "off",
        "llm": "off",
    }


@pytest.mark.req("FR-11")
def test_health_never_exposes_env_secrets() -> None:
    """S0-04: /api/health response never contains any secret value."""
    fake_secret = "sb_secret_" + "unit_test_secret_value_999"
    fake_gemini = "AIza" + "UnitTestFakeGeminiKey1234567890123"
    settings = Settings(
        app_env="test",
        supabase_secret_key=fake_secret,
        gemini_api_key=fake_gemini,
        cron_secret="cron_" + "unit_test",
        ip_hash_salt="salt_" + "unit_test",
    )
    client = create_app(settings).test_client()
    resp = client.get("/api/health")
    raw = resp.get_data(as_text=True)
    for secret in settings.secret_values():
        assert secret not in raw


@pytest.mark.req("FR-11")
def test_health_db_ok_and_degraded_without_leaking_url() -> None:
    """S4-12: /api/health reports db=ok or db=degraded without leaking Supabase URLs/keys."""
    sb_url = "https://secretref.supabase.co"
    sb_key = "sb_secret_" + "health_test_key"

    def _ok(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"slug": "a"}])

    app_ok = create_app(
        Settings(app_env="test"),
        supabase_client=SupabaseRestClient(sb_url, sb_key, transport=httpx.MockTransport(_ok)),
    )
    r_ok = app_ok.test_client().get("/api/health")
    assert r_ok.status_code == 200
    assert r_ok.get_json()["db"] == "ok"
    assert sb_url not in r_ok.get_data(as_text=True)
    assert sb_key not in r_ok.get_data(as_text=True)

    def _fail(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    app_deg = create_app(
        Settings(app_env="test"),
        supabase_client=SupabaseRestClient(
            sb_url, sb_key, transport=httpx.MockTransport(_fail), sleep_fn=lambda _s: None
        ),
    )
    r_deg = app_deg.test_client().get("/api/health")
    assert r_deg.status_code == 200
    assert r_deg.get_json()["db"] == "degraded"
