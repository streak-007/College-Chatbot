"""Unit tests for scripts.seed_faqs (S4-13)."""

from __future__ import annotations

from pathlib import Path

import httpx

from jcetbot.store.supabase_rest import SupabaseRestClient
from scripts.seed_faqs import seed_faqs


def test_seed_faqs_dry_run_makes_zero_writes() -> None:
    """S4-13: seed_faqs --dry-run processes all entries with zero HTTP calls."""
    calls: list[httpx.Request] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        calls.append(req)
        return httpx.Response(200, json=[])

    client = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "seed_test",
        transport=httpx.MockTransport(_handler),
    )
    count = seed_faqs(Path("data/faq_seed.json"), client, dry_run=True)
    assert count >= 40
    assert calls == []
