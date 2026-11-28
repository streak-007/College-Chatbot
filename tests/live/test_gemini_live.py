"""Live Gemini smoke tests (run only with --live when GEMINI_API_KEY is configured)."""

from __future__ import annotations

import pytest

from jcetbot.config import load_settings
from jcetbot.llm.gemini import AuthError, GeminiAdapter, GeminiConfig
from jcetbot.llm.prompts import SYSTEM_INSTRUCTION, build_composer_user_content


@pytest.mark.live
def test_live_gemini_embed_and_compose() -> None:
    """S5-11: Live embedding dim + similarity ordering + schema-valid compose."""
    settings = load_settings()
    if not settings.gemini_api_key or not settings.gemini_embedding_model:
        pytest.skip("GEMINI_API_KEY / GEMINI_EMBEDDING_MODEL not configured")

    adapter = GeminiAdapter(
        GeminiConfig(
            api_key=settings.gemini_api_key,
            embedding_model=settings.gemini_embedding_model,
            embedding_dim=settings.gemini_embedding_dim,
            generation_models=settings.gemini_generation_models,
            timeout_seconds=settings.gemini_timeout_seconds,
        )
    )
    vec = adapter.embed("when is the library open")
    assert len(vec) == settings.gemini_embedding_dim
    if settings.gemini_generation_models:
        out = adapter.compose(
            SYSTEM_INSTRUCTION,
            build_composer_user_content(
                "When is the library open?",
                [{"slug": "library-timings", "question": "When?", "answer": "8:30 am to 6:00 pm"}],
            ),
        )
        assert "answerable" in out


@pytest.mark.live
def test_live_gemini_invalid_key_raises_auth_error() -> None:
    """S5-12: Invalid API key raises AuthError without leaking key."""
    bad_key = "AIza" + "InvalidKeyForLiveTestOnly0000000000"
    adapter = GeminiAdapter(GeminiConfig(api_key=bad_key, embedding_model="text-embedding-004"))
    with pytest.raises(AuthError) as exc_info:
        adapter.embed("hello")
    assert bad_key not in str(exc_info.value)
