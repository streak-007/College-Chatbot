"""Unit tests for jcetbot.api.feedback (S3-11)."""

from __future__ import annotations

import uuid

from app import create_app
from jcetbot.config import Settings


def test_feedback_endpoint_accepts_valid_and_rejects_invalid() -> None:
    """S3-11: Valid feedback returns 202; invalid rating/comment returns 400."""
    client = create_app(Settings(app_env="test")).test_client()
    rid = str(uuid.uuid4())
    r_ok = client.post(
        "/api/feedback",
        json={"request_id": rid, "rating": 1, "comment": "Very clear"},
    )
    assert r_ok.status_code == 202
    assert r_ok.get_json()["status"] == "accepted"

    r_bad = client.post("/api/feedback", json={"request_id": rid, "rating": 2})
    assert r_bad.status_code == 400
