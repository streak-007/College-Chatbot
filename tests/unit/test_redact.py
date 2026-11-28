"""Unit tests for jcetbot.core.redact (S2-02)."""

from __future__ import annotations

import pytest

from jcetbot.core.redact import redact_pii


@pytest.mark.req("FR-13")
@pytest.mark.parametrize(
    ("text", "expected_token", "expected_kind"),
    [
        ("Call 9876543210 now", "[PHONE]", "phone"),
        ("Reach +91 98765 43210", "[PHONE]", "phone"),
        ("Email student@example.com for info", "[EMAIL]", "email"),
        ("Aadhaar 1234 5678 9012 attached", "[ID]", "aadhaar"),
        ("My USN is 2JH23CS001", "[ID]", "usn"),
    ],
)
def test_redact_patterns(text: str, expected_token: str, expected_kind: str) -> None:
    """S2-02: Redacts Indian mobile, email, Aadhaar-like, and USN-like strings."""
    redacted, kinds = redact_pii(text)
    assert expected_token in redacted
    assert expected_kind in kinds


@pytest.mark.req("FR-13")
def test_redact_mixed_idempotent_and_no_false_positives() -> None:
    """S2-02: Mixed PII, idempotence, and no false positive on 'CSE 2026' or 'Room 101'."""
    raw = "USN 2JH23CS001, phone 9876543210, email a@b.in, Room 101, CSE 2026"
    once, kinds = redact_pii(raw)
    twice, kinds2 = redact_pii(once)
    assert once == twice
    assert kinds2 == ()
    assert set(kinds) == {"usn", "phone", "email"}
    assert "Room 101" in once
    assert "CSE 2026" in once
    assert redact_pii("") == ("", ())
