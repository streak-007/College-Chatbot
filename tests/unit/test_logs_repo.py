"""Unit tests for jcetbot.store.logs_repo (S4-07, S4-08, S4-09)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from jcetbot.store.logs_repo import ChatLogEntry, LogsRepository
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-13")
@pytest.mark.req("NFR-04")
def test_logs_repo_redacts_pii_and_hashes_ip() -> None:
    """S4-07 & S4-08: Stores redacted question only and salted 64-hex ip_hash."""
    sent_payloads: list[dict[str, object]] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        sent_payloads.append(json.loads(req.content.decode("utf-8")))
        return httpx.Response(201, json=[])

    client = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "logs_test",
        transport=httpx.MockTransport(_handler),
    )
    repo1 = LogsRepository(client, ip_hash_salt="salt-one")
    repo2 = LogsRepository(client, ip_hash_salt="salt-two")

    ok = repo1.insert_chat_log(
        ChatLogEntry(
            request_id="req-1",
            session_id="sess-1",
            client_ip="203.0.113.9",
            question="My phone is 9876543210, when is library open?",
            route="lexical",
            faq_slug="library-timings",
            score=0.9,
            latency_ms=4,
        )
    )
    assert ok is True
    p1 = sent_payloads[0]
    assert "9876543210" not in str(p1["question_redacted"])
    assert "[PHONE]" in str(p1["question_redacted"])
    assert "203.0.113.9" not in str(p1)
    assert len(str(p1["ip_hash"])) == 64

    repo2.insert_chat_log(
        ChatLogEntry(
            request_id="req-2",
            session_id=None,
            client_ip="203.0.113.9",
            question="Hello",
            route="fallback",
            faq_slug=None,
            score=0.1,
            latency_ms=2,
        )
    )
    assert sent_payloads[1]["ip_hash"] != p1["ip_hash"]


@pytest.mark.req("FR-06")
def test_logs_repo_feedback_redacts_and_purges_by_retention() -> None:
    """S4-09: Feedback comment is redacted; purge uses retention_days with fake clock."""
    requests_seen: list[httpx.Request] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        requests_seen.append(req)
        if req.method == "DELETE":
            return httpx.Response(200, json=[{"id": "old-1"}, {"id": "old-2"}])
        return httpx.Response(201, json=[])

    client = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "fb_test",
        transport=httpx.MockTransport(_handler),
    )
    repo = LogsRepository(client)
    assert repo.insert_feedback(chat_log_id="req-1", rating=1, comment="Email me a@b.com") is True
    fb_body = json.loads(requests_seen[0].content.decode("utf-8"))
    assert "a@b.com" not in fb_body["comment_redacted"]
    assert "[EMAIL]" in fb_body["comment_redacted"]

    fixed_now = datetime(2026, 11, 28, 2, 30, tzinfo=UTC)
    purged = repo.purge(30, now=fixed_now)
    assert purged == 2
    assert "2026-10-29" in requests_seen[1].url.params["created_at"]
