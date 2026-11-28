"""Unit tests for jcetbot.llm.budget (S5-05)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from jcetbot.llm.budget import BudgetGuard
from jcetbot.store.counters import CountersRepository
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("NFR-07")
def test_budget_guard_caps_and_fails_closed() -> None:
    """S5-05: Enforces per-IP cap, global cap, and fails closed on counter error."""
    counts: dict[str, int] = {}
    fail = [False]

    def _handler(req: httpx.Request) -> httpx.Response:
        if fail[0]:
            return httpx.Response(503)

        body = json.loads(req.content.decode("utf-8"))
        key = body["p_key"]
        limit = body["p_limit"]
        cur = counts.get(key, 0)
        if cur < limit:
            counts[key] = cur + 1
            return httpx.Response(200, json=True)
        return httpx.Response(200, json=False)

    sb = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "budget_test",
        transport=httpx.MockTransport(_handler),
        sleep_fn=lambda _s: None,
    )
    guard = BudgetGuard(CountersRepository(sb), per_ip_daily=2, global_daily=3)
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)

    assert guard.allowed("embedding", "ip-a", now=now) is True
    assert guard.allowed("embedding", "ip-a", now=now) is True
    assert guard.allowed("embedding", "ip-a", now=now) is False  # per-IP cap hit

    assert guard.allowed("embedding", "ip-b", now=now) is True  # global = 3
    assert guard.allowed("embedding", "ip-b", now=now) is False  # global cap hit

    fail[0] = True
    assert guard.allowed("generation", "ip-c", now=now) is False  # fail closed
