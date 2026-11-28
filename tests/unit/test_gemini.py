"""Unit tests for jcetbot.llm.gemini (S5-02, S5-03, S5-04)."""

from __future__ import annotations

import logging
import math
from types import SimpleNamespace
from typing import Any

import pytest

from jcetbot.llm.gemini import (
    AuthError,
    CircuitBreaker,
    CircuitOpenError,
    GeminiAdapter,
    GeminiConfig,
    GeminiTimeoutError,
    InvalidResponseError,
    QuotaError,
    SafetyBlockError,
)


class _FakeHttpError(Exception):
    def __init__(self, code: int, msg: str) -> None:
        super().__init__(msg)
        self.code = code


class _FakeModels:
    def __init__(self, embed_fn: Any = None, gen_fn: Any = None) -> None:
        self._embed_fn = embed_fn
        self._gen_fn = gen_fn

    def embed_content(self, **kwargs: Any) -> Any:
        return self._embed_fn(**kwargs)

    def generate_content(self, **kwargs: Any) -> Any:
        return self._gen_fn(**kwargs)


class _FakeClient:
    def __init__(self, embed_fn: Any = None, gen_fn: Any = None) -> None:
        self.models = _FakeModels(embed_fn=embed_fn, gen_fn=gen_fn)


def test_gemini_embed_success_and_l2_normalized() -> None:
    """S5-02: Embedding returns L2-normalized vector."""

    def _embed(**_kwargs: Any) -> Any:
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[3.0, 4.0])])

    adapter = GeminiAdapter(
        GeminiConfig(api_key="fake-key", embedding_model="embed-model", embedding_dim=2),
        client=_FakeClient(embed_fn=_embed),
        sleep_fn=lambda _s: None,
    )
    vec = adapter.embed("hello")
    assert math.isclose(math.hypot(*vec), 1.0, rel_tol=1e-6)
    assert math.isclose(vec[0], 0.6, rel_tol=1e-6)


def test_gemini_retries_429_then_succeeds_and_exhausts() -> None:
    """S5-02: Retries 429 up to 2 times, then raises QuotaError if exhausted."""
    attempts = [0]

    def _flaky_embed(**_kwargs: Any) -> Any:
        attempts[0] += 1
        if attempts[0] < 3:
            raise _FakeHttpError(429, "rate limit")
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, 0.0])])

    adapter = GeminiAdapter(
        GeminiConfig(api_key="fake-key", embedding_model="embed-model"),
        client=_FakeClient(embed_fn=_flaky_embed),
        sleep_fn=lambda _s: None,
    )
    assert adapter.embed("q") == [1.0, 0.0]
    assert attempts[0] == 3

    def _always_429(**_kwargs: Any) -> Any:
        raise _FakeHttpError(429, "exhausted")

    adapter2 = GeminiAdapter(
        GeminiConfig(api_key="fake-key", embedding_model="embed-model"),
        client=_FakeClient(embed_fn=_always_429),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(QuotaError):
        adapter2.embed("q")


def test_gemini_compose_errors_and_fallback_chain() -> None:
    """S5-02: Tests fallback chain order, timeout, safety block, malformed, and auth error."""
    tried: list[str] = []

    def _gen_fallback(**kwargs: Any) -> Any:
        tried.append(kwargs["model"])
        if kwargs["model"] == "m1":
            raise _FakeHttpError(503, "unavailable")
        return SimpleNamespace(text='{"answerable": true, "answer": "ok", "used_faq_ids": ["a"]}')

    adapter = GeminiAdapter(
        GeminiConfig(api_key="fake-key", generation_models=("m1", "m2")),
        client=_FakeClient(gen_fn=_gen_fallback),
        sleep_fn=lambda _s: None,
    )
    out = adapter.compose("sys", "user")
    assert '"answerable": true' in out
    assert tried[0] == "m1"
    assert tried[-1] == "m2"

    def _gen_timeout(**_kwargs: Any) -> Any:
        raise TimeoutError("timed out")

    with pytest.raises(GeminiTimeoutError):
        GeminiAdapter(
            GeminiConfig(api_key="fake-key", generation_models=("m1",)),
            client=_FakeClient(gen_fn=_gen_timeout),
            sleep_fn=lambda _s: None,
        ).compose("sys", "user")

    def _gen_safety(**_kwargs: Any) -> Any:
        return SimpleNamespace(candidates=[SimpleNamespace(finish_reason="SAFETY")], text="")

    with pytest.raises(SafetyBlockError):
        GeminiAdapter(
            GeminiConfig(api_key="fake-key", generation_models=("m1",)),
            client=_FakeClient(gen_fn=_gen_safety),
            sleep_fn=lambda _s: None,
        ).compose("sys", "user")

    def _gen_empty(**_kwargs: Any) -> Any:
        return SimpleNamespace(candidates=[], text="   ")

    with pytest.raises(InvalidResponseError):
        GeminiAdapter(
            GeminiConfig(api_key="fake-key", generation_models=("m1",)),
            client=_FakeClient(gen_fn=_gen_empty),
            sleep_fn=lambda _s: None,
        ).compose("sys", "user")


def test_circuit_breaker_open_half_open_close() -> None:
    """S5-03: CircuitBreaker transitions closed -> open -> half_open -> closed."""
    now = [100.0]
    cb = CircuitBreaker(failure_threshold=2, reset_seconds=60.0, clock=lambda: now[0])
    assert cb.state == "closed"
    cb.record_failure()
    assert cb.state == "closed"
    cb.record_failure()
    assert cb.state == "open"
    with pytest.raises(CircuitOpenError):
        cb.ensure_closed()

    now[0] = 161.0
    assert cb.state == "half_open"
    cb.record_failure()
    assert cb.state == "open"

    now[0] = 222.0
    assert cb.state == "half_open"
    cb.record_success()
    assert cb.state == "closed"


def test_gemini_never_logs_key_or_prompt(caplog: pytest.LogCaptureFixture) -> None:
    """S5-04: API key and prompt never appear in logs or exception messages."""
    secret_key = "AIza" + "SecretKeyShouldNeverAppearInLogs12345"
    secret_prompt = "SENSITIVE_PROMPT_TEXT_999"

    def _auth_fail(**_kwargs: Any) -> Any:
        raise _FakeHttpError(401, f"bad key {secret_key}")

    adapter = GeminiAdapter(
        GeminiConfig(api_key=secret_key, generation_models=("m1",)),
        client=_FakeClient(gen_fn=_auth_fail),
        sleep_fn=lambda _s: None,
    )
    with caplog.at_level(logging.DEBUG), pytest.raises(AuthError) as exc_info:
        adapter.compose("sys", secret_prompt)

    assert secret_key not in str(exc_info.value)
    assert secret_key not in caplog.text
    assert secret_prompt not in caplog.text
