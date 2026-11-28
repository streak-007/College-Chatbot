"""Unit tests for jcetbot.api.suggestions (S3-10)."""

from __future__ import annotations

import pytest

from app import create_app
from jcetbot.config import Settings


@pytest.mark.req("FR-05")
def test_suggestions_returns_at_least_six_questions_and_contacts() -> None:
    """S3-10: /api/suggestions returns >= 6 starter questions and verified contacts."""
    client = create_app(Settings(app_env="test")).test_client()
    resp = client.get("/api/suggestions")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data["questions"]) >= 6
    assert len(data["categories"]) == 12
    assert data["contacts"]["phone"] == "0836-2002117"
    assert data["contacts"]["email"] == "contactus@jcethbl.edu.in"
