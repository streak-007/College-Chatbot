"""Unit tests for jcetbot.core.kb_validation (S7-05, S7-06)."""

from __future__ import annotations

import pytest

from jcetbot.core.kb_validation import load_facts_map, load_faq_schema, validate_faq_write


def _base_faq(**overrides: object) -> dict[str, object]:
    item: dict[str, object] = {
        "slug": "test-office-hours",
        "category": "contact",
        "question": "What are the college office hours?",
        "aliases": ["office timing"],
        "keywords": ["office", "hours"],
        "answer": "Call 0836-2002117 or email contactus@jcethbl.edu.in.",
        "facts": ["F-03", "F-04"],
        "source_type": "college_office",
        "source_url": None,
        "status": "approved",
        "last_verified": "2026-11-27",
    }
    item.update(overrides)
    return item


@pytest.mark.req("FR-09")
def test_validate_faq_write_accepts_grounded_and_rejects_hallucinated() -> None:
    """S7-05: Grounded FAQ passes; ungrounded number or bad schema fails."""
    schema = load_faq_schema()
    facts_map = load_facts_map()

    assert validate_faq_write(_base_faq(), schema=schema, facts_map=facts_map) == []

    bad_num = validate_faq_write(
        _base_faq(answer="Call 9999999999 for office hours."),
        schema=schema,
        facts_map=facts_map,
    )
    assert any("9999999999" in e for e in bad_num)

    bad_schema = validate_faq_write(
        _base_faq(category="invalid"), schema=schema, facts_map=facts_map
    )
    assert bad_schema


@pytest.mark.req("FR-09")
def test_validate_faq_write_provenance_and_transitions() -> None:
    """S7-06: Approving without provenance or invalid transition is rejected."""
    schema = load_faq_schema()
    facts_map = load_facts_map()

    no_prov = validate_faq_write(
        _base_faq(source_type="official_website", source_url=None, last_verified=None),
        schema=schema,
        facts_map=facts_map,
    )
    assert len(no_prov) >= 2

    bad_trans = validate_faq_write(
        _base_faq(status="approved"),
        schema=schema,
        facts_map=facts_map,
        current_status="archived",
    )
    assert any("Invalid status transition" in e for e in bad_trans)
