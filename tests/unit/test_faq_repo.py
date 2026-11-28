"""Unit tests for jcetbot.store.faq_repo (S4-05)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from jcetbot.store.faq_repo import FaqRepository
from jcetbot.store.snapshot import SnapshotError
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-08")
def test_faq_repo_cache_ttl_and_degraded_fallback(tmp_path: Path) -> None:
    """S4-05: Cache hit, TTL expiry, store error -> cache -> snapshot -> typed error."""
    now = [100.0]
    fail_db = [False]

    def _handler(_req: httpx.Request) -> httpx.Response:
        if fail_db[0]:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json=[{"slug": "db-faq", "status": "approved", "question": "Q?", "answer": "A."}],
        )

    client = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "faq_repo_test",
        transport=httpx.MockTransport(_handler),
        sleep_fn=lambda _s: None,
    )
    repo = FaqRepository(client, ttl_seconds=60, clock=lambda: now[0])

    r1 = repo.load_approved()
    assert r1.source == "db"
    assert r1.degraded is False
    assert r1.faqs[0]["slug"] == "db-faq"

    # Within TTL -> cache hit
    now[0] = 120.0
    r2 = repo.load_approved()
    assert r2.source == "cache"
    assert r2.degraded is False

    # Past TTL + DB error -> stale cache with degraded=True
    now[0] = 200.0
    fail_db[0] = True
    r3 = repo.load_approved()
    assert r3.source == "cache"
    assert r3.degraded is True

    # Invalidate cache + DB error -> snapshot fallback with degraded=True
    repo.invalidate()
    r4 = repo.load_approved()
    assert r4.source == "snapshot"
    assert r4.degraded is True
    assert len(r4.faqs) >= 40

    # Both DB and snapshot fail -> SnapshotError
    bad_repo = FaqRepository(
        client,
        ttl_seconds=60,
        snapshot_path=tmp_path / "missing.json",
        clock=lambda: now[0],
    )
    with pytest.raises(SnapshotError):
        bad_repo.load_approved()
