"""Unit tests for jcetbot.llm.base (S5-01, S5-10)."""

from __future__ import annotations

from jcetbot.config import Settings
from jcetbot.llm.base import NullProvider


def test_null_provider_returns_none_and_flags_default_false() -> None:
    """S5-01 & S5-10: NullProvider makes zero network calls and flags default to False."""
    settings = Settings()
    assert settings.gemini_embeddings_enabled is False
    assert settings.gemini_generation_enabled is False

    provider = NullProvider()
    assert provider.embed("when is library open") is None
    assert provider.compose("sys", "user") is None
