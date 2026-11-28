"""Unit tests for jcetbot.core.grounding (S5-06)."""

from __future__ import annotations

import json

import pytest

from jcetbot.core.grounding import validate_composer_output

_CONTEXTS = {
    "contact-phone-email": "Call 0836-2002117 or email contactus@jcethbl.edu.in.",
    "library-timings": "Library open Monday to Friday, 8:30 am to 6:00 pm. https://jcethbl.edu.in/library.php",
}


@pytest.mark.req("FR-07")
@pytest.mark.req("NFR-05")
@pytest.mark.parametrize(
    ("raw_json", "expected_ok"),
    [
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Library is open 8:30 am to 6:00 pm; call 0836-2002117.",
                    "used_faq_ids": ["library-timings", "contact-phone-email"],
                }
            ),
            True,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "See https://jcethbl.edu.in/library.php for library hours.",
                    "used_faq_ids": ["library-timings"],
                }
            ),
            True,
        ),
        ("not json", False),
        ("[]", False),
        (
            json.dumps({"answerable": False, "answer": "ok", "used_faq_ids": ["library-timings"]}),
            False,
        ),
        (
            json.dumps({"answerable": True, "answer": "", "used_faq_ids": ["library-timings"]}),
            False,
        ),
        (
            json.dumps(
                {"answerable": True, "answer": "x" * 601, "used_faq_ids": ["library-timings"]}
            ),
            False,
        ),
        (json.dumps({"answerable": True, "answer": "ok", "used_faq_ids": []}), False),
        (json.dumps({"answerable": True, "answer": "ok", "used_faq_ids": ["unknown-slug"]}), False),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Call 9876543210.",
                    "used_faq_ids": ["contact-phone-email"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Visit https://evil.example.com",
                    "used_faq_ids": ["library-timings"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {"answerable": True, "answer": "Fee is 50000.", "used_faq_ids": ["library-timings"]}
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Mail fake@evil.com",
                    "used_faq_ids": ["contact-phone-email"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "<b>8:30 am</b>",
                    "used_faq_ids": ["library-timings"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "[click](https://jcethbl.edu.in/library.php)",
                    "used_faq_ids": ["library-timings"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Open 8:30 am to 6:00 pm.",
                    "used_faq_ids": ["contact-phone-email"],
                }
            ),
            False,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Email contactus@jcethbl.edu.in",
                    "used_faq_ids": ["contact-phone-email"],
                }
            ),
            True,
        ),
        (
            json.dumps(
                {
                    "answerable": True,
                    "answer": "Phone 0836-2002117",
                    "used_faq_ids": ["contact-phone-email"],
                }
            ),
            True,
        ),
        (
            json.dumps({"answerable": None, "answer": "ok", "used_faq_ids": ["library-timings"]}),
            False,
        ),
        (
            json.dumps({"answerable": True, "answer": 123, "used_faq_ids": ["library-timings"]}),
            False,
        ),
    ],
)
def test_validate_composer_output_table(raw_json: str, expected_ok: bool) -> None:
    """S5-06: Table of >= 20 grounding validator cases."""
    ok, _reasons = validate_composer_output(raw_json, _CONTEXTS)
    assert ok is expected_ok
