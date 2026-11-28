"""Unit tests for jcetbot.store.supabase_rest (S4-01..S4-04)."""

from __future__ import annotations

import logging

import httpx
import pytest

from jcetbot.store.supabase_rest import (
    AuthError,
    BadRequestError,
    SupabaseRestClient,
    UnavailableError,
)


def test_client_sends_apikey_only_and_params_for_filters() -> None:
    """S4-01 & S4-04: Sends apikey header (never Authorization Bearer) and query params."""
    captured: list[httpx.Request] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        captured.append(req)
        return httpx.Response(200, json=[{"slug": "library-timings"}])

    fake_key = "sb_secret_" + "test_only_key_12345"
    client = SupabaseRestClient(
        "https://example.supabase.co",
        fake_key,
        transport=httpx.MockTransport(_handler),
    )
    rows = client.select("faqs", params={"select": "slug", "status": "eq.approved"})
    assert len(rows) == 1
    req = captured[0]
    assert req.headers.get("apikey") == fake_key
    assert "authorization" not in {k.lower() for k in req.headers}
    assert req.url.params["status"] == "eq.approved"


def test_client_never_leaks_key_in_exceptions_or_logs(caplog: pytest.LogCaptureFixture) -> None:
    """S4-02: API key never appears in any log record or exception message."""
    fake_key = "sb_secret_" + "super_secret_do_not_leak"

    def _handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "invalid"})

    client = SupabaseRestClient(
        "https://example.supabase.co",
        fake_key,
        transport=httpx.MockTransport(_handler),
    )
    with caplog.at_level(logging.DEBUG), pytest.raises(AuthError) as exc_info:
        client.select("faqs")

    assert fake_key not in str(exc_info.value)
    assert fake_key not in caplog.text


def test_client_retries_only_on_429_5xx_max_2() -> None:
    """S4-03: Retries max 2 times on 429/5xx, and does not retry on 400."""
    calls_503 = [0]

    def _handler_503(_req: httpx.Request) -> httpx.Response:
        calls_503[0] += 1
        return httpx.Response(503)

    client_503 = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "retry_test",
        transport=httpx.MockTransport(_handler_503),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(UnavailableError):
        client_503.select("faqs")
    assert calls_503[0] == 3  # 1 initial + 2 retries

    calls_400 = [0]

    def _handler_400(_req: httpx.Request) -> httpx.Response:
        calls_400[0] += 1
        return httpx.Response(400)

    client_400 = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "no_retry_400",
        transport=httpx.MockTransport(_handler_400),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(BadRequestError):
        client_400.select("faqs")
    assert calls_400[0] == 1
