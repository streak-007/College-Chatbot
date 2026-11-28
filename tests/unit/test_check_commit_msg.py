"""Unit tests for scripts.check_commit_msg (S0-07)."""

from __future__ import annotations

from scripts.check_commit_msg import validate_commit_message


def test_accepts_valid_commit_message() -> None:
    """S0-07: Accepts Conventional Commit with required trailers."""
    msg = "feat(api): add health check endpoint\n\nStage: 00\nAgent: antigravity/gemini\n"
    assert validate_commit_message(msg) == []


def test_rejects_bad_subject_and_missing_trailers() -> None:
    """S0-07: Rejects uppercase/period/overlong subjects and missing trailers."""
    bad_msg = "Updated stuff."
    errors = validate_commit_message(bad_msg)
    assert len(errors) >= 3


def test_rejects_overlong_subject() -> None:
    """S0-07: Rejects subject lines longer than 72 characters."""
    long_subject = "feat(core): " + ("a" * 70) + "\n\nStage: 00\nAgent: test/model\n"
    errors = validate_commit_message(long_subject)
    assert any("72" in err for err in errors)
