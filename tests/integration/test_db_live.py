"""Live Supabase integration tests (run only with --live when .env is configured)."""

from __future__ import annotations

from datetime import date

import pytest

from jcetbot.config import load_settings
from jcetbot.store.counters import CountersRepository
from jcetbot.store.supabase_rest import AuthError, SupabaseRestClient


@pytest.mark.live
@pytest.mark.req("NFR-03")
def test_live_rls_blocks_publishable_key_and_allows_secret_key() -> None:
    """S4-14: Publishable key cannot read/call RPCs; secret key can."""
    settings = load_settings()
    if not settings.supabase_url or not settings.supabase_publishable_key:
        pytest.skip("SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY not configured")

    pub_client = SupabaseRestClient(settings.supabase_url, settings.supabase_publishable_key)
    for table in ("faqs", "chat_logs", "feedback", "usage_counters", "admin_audit"):
        with pytest.raises(AuthError):
            pub_client.select(table, params={"limit": "1"})

    sec_client = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)
    rows = sec_client.select("faqs", params={"select": "slug", "limit": "1"})
    assert isinstance(rows, list)


@pytest.mark.live
def test_live_incr_counter_respects_limit() -> None:
    """S4-16: incr_counter allows exactly limit calls then returns False."""
    settings = load_settings()
    if not settings.supabase_url or not settings.supabase_secret_key:
        pytest.skip("SUPABASE_URL / SUPABASE_SECRET_KEY not configured")
    sec_client = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)
    repo = CountersRepository(sec_client)
    key = "live_smoke_counter"
    today = date.today()
    r1 = repo.incr_counter(key, today, 1)
    r2 = repo.incr_counter(key, today, 1)
    assert r1.allowed is True
    assert r2.allowed is False
