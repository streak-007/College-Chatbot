"""Unit tests for jcetbot.config (S0-01, S0-02)."""

from __future__ import annotations

import pytest

from jcetbot.config import ConfigError, load_settings


def test_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """S0-01: Default settings load cleanly without optional env vars."""
    for key in (
        "APP_ENV",
        "LOG_LEVEL",
        "GEMINI_EMBEDDINGS_ENABLED",
        "GEMINI_GENERATION_ENABLED",
        "GEMINI_DAILY_BUDGET",
        "GEMINI_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = load_settings()
    assert settings.app_env == "local"
    assert settings.log_level == "INFO"
    assert settings.gemini_embeddings_enabled is False
    assert settings.gemini_generation_enabled is False
    assert settings.gemini_daily_budget == 150


@pytest.mark.parametrize("bad_bool", ["maybe", "2", "truthy"])
def test_config_invalid_boolean_fails_fast(monkeypatch: pytest.MonkeyPatch, bad_bool: str) -> None:
    """S0-01: Invalid boolean env var raises ConfigError."""
    monkeypatch.setenv("GEMINI_EMBEDDINGS_ENABLED", bad_bool)
    with pytest.raises(ConfigError, match="Invalid boolean"):
        load_settings()


@pytest.mark.parametrize("bad_int", ["abc", "-5", "1.5"])
def test_config_invalid_int_fails_fast(monkeypatch: pytest.MonkeyPatch, bad_int: str) -> None:
    """S0-01: Invalid or negative integer env var raises ConfigError."""
    monkeypatch.setenv("GEMINI_DAILY_BUDGET", bad_int)
    with pytest.raises(ConfigError):
        load_settings()


def test_config_gemini_embeddings_requires_key_and_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S0-02: Enabling Gemini embeddings without key/model raises ConfigError."""
    monkeypatch.setenv("GEMINI_EMBEDDINGS_ENABLED", "true")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_EMBEDDING_MODEL", raising=False)
    with pytest.raises(ConfigError, match="GEMINI_EMBEDDINGS_ENABLED"):
        load_settings()


def test_config_gemini_generation_requires_key_and_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S0-02: Enabling Gemini generation without key/model raises ConfigError."""
    monkeypatch.setenv("GEMINI_GENERATION_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_GENERATION_MODELS", raising=False)
    with pytest.raises(ConfigError, match="GEMINI_GENERATION_ENABLED"):
        load_settings()


def test_config_repr_hides_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Secrets are excluded from Settings repr."""
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "super_secret_value_123")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini_secret_value_456")
    settings = load_settings()
    rendered = repr(settings)
    assert "super_secret_value_123" not in rendered
    assert "gemini_secret_value_456" not in rendered
