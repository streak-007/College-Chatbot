"""Unit tests for jcetbot.api.cron (S4-11)."""

from __future__ import annotations

import httpx
import pytest

from app import create_app
from jcetbot.config import Settings
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-12")
@pytest.mark.req("NFR-04")
def test_cron_daily_auth_and_purge() -> None:
    """S4-11: 401 without/wrong Bearer, 200 with correct Bearer, returns purged and kb_count."""

    def _handler(req: httpx.Request) -> httpx.Response:
        if req.method == "DELETE":
            return httpx.Response(200, json=[{"id": "1"}])
        return httpx.Response(200, json=[{"slug": "a"}, {"slug": "b"}])

    client_sb = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "cron_test",
        transport=httpx.MockTransport(_handler),
    )
    secret = "cron_" + "secret_for_unit_test_only"
    app = create_app(Settings(app_env="test", cron_secret=secret), supabase_client=client_sb)
    client = app.test_client()

    assert client.get("/api/cron/daily").status_code == 401
    assert (
        client.get("/api/cron/daily", headers={"Authorization": "Bearer wrong"}).status_code == 401
    )
    ok = client.get("/api/cron/daily", headers={"Authorization": f"Bearer {secret}"})
    assert ok.status_code == 200
    assert ok.get_json() == {"purged": 1, "kb_count": 2}
