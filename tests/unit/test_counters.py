"""Unit tests for jcetbot.store.counters (S4-10)."""

from __future__ import annotations

from datetime import date

import httpx

from jcetbot.store.counters import CountersRepository
from jcetbot.store.supabase_rest import SupabaseRestClient


def test_incr_counter_allows_and_fails_closed_on_error() -> None:
    """S4-10: Returns allowed=True/False from RPC and fails closed (allowed=False) on error."""
    fail = [False]

    def _handler(_req: httpx.Request) -> httpx.Response:
        if fail[0]:
            return httpx.Response(503)
        return httpx.Response(200, json=True)

    client = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "counter_test",
        transport=httpx.MockTransport(_handler),
        sleep_fn=lambda _s: None,
    )
    repo = CountersRepository(client)
    r1 = repo.incr_counter("gemini_daily", date(2026, 11, 28), 150)
    assert r1.allowed is True
    assert r1.degraded is False

    fail[0] = True
    r2 = repo.incr_counter("gemini_daily", date(2026, 11, 28), 150)
    assert r2.allowed is False
    assert r2.degraded is True
