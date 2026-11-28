"""Unit tests for jcetbot.api.health (S0-03, S0-04)."""

from __future__ import annotations

import pytest

from app import create_app
from jcetbot.config import Settings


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
