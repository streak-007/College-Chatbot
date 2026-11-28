"""Unit tests for scripts.validate_kb and Stage 1 KB integrity (S1-01..S1-06, S1-10)."""

from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import jsonschema
import pytest

from scripts.validate_kb import load_facts, validate_kb

_SCHEMA_PATH = Path("data/schema/faq.schema.json")
_FACTS_PATH = Path("data/facts.json")
_SEED_PATH = Path("data/faq_seed.json")


def _sample_faq() -> dict[str, object]:
    return {
        "slug": "sample-faq",
        "category": "contact",
        "question": "What is the sample contact number?",
        "aliases": ["sample phone", "office phone", "contact number"],
        "keywords": ["phone", "contact"],
        "answer": "You can call the college office at 0836-2002117.",
        "facts": ["F-03"],
        "source_type": "official_website",
        "source_url": "https://jcethbl.edu.in/contact.php",
        "status": "approved",
        "last_verified": "2026-11-27",
    }


def test_schema_accepts_valid_and_rejects_invalid_faq() -> None:
    """S1-01: JSON Schema accepts valid FAQ and rejects missing/invalid fields."""
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    valid = _sample_faq()
    assert list(validator.iter_errors(valid)) == []

    for bad_field, bad_val in (
        ("slug", "Bad_Slug"),
        ("category", "unknown_category"),
        ("question", "hi"),
        ("source_url", "http://insecure.example.com"),
        ("status", "published"),
    ):
        invalid = copy.deepcopy(valid)
        invalid[bad_field] = bad_val
        assert len(list(validator.iter_errors(invalid))) >= 1

    missing_field = copy.deepcopy(valid)
    del missing_field["answer"]
    assert len(list(validator.iter_errors(missing_field))) >= 1


@pytest.mark.req("FR-10")
def test_grounding_fails_on_ungrounded_phone_number(tmp_path: Path) -> None:
    """S1-02: Grounding check fails when answer has a phone number not in cited facts."""
    faq = _sample_faq()
    faq["answer"] = "Call us at 9999999999 for details."
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps([faq]), encoding="utf-8")

    errors, _, _ = validate_kb(
        facts_path=_FACTS_PATH,
        seed_path=seed,
        schema_path=_SCHEMA_PATH,
        today=date(2026, 11, 28),
    )
    assert any("ungrounded token" in err and "9999999999" in err for err in errors)


@pytest.mark.req("FR-10")
def test_approved_entry_without_provenance_fails(tmp_path: Path) -> None:
    """S1-03: Approved entry without last_verified or source_url/college_office fails."""
    faq = _sample_faq()
    faq["last_verified"] = None
    faq["source_url"] = None
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps([faq]), encoding="utf-8")

    errors, _, _ = validate_kb(
        facts_path=_FACTS_PATH,
        seed_path=seed,
        schema_path=_SCHEMA_PATH,
        today=date(2026, 11, 28),
    )
    assert any("missing provenance" in err for err in errors)


def test_leakage_check_fails_when_golden_question_equals_alias(tmp_path: Path) -> None:
    """S1-04: Leakage check fails if a golden test question equals an alias."""
    faq = _sample_faq()
    golden = tmp_path / "test.jsonl"
    golden.write_text(
        json.dumps({"id": "test-x", "question": "Sample Phone"}) + "\n",
        encoding="utf-8",
    )
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps([faq]), encoding="utf-8")

    errors, _, _ = validate_kb(
        facts_path=_FACTS_PATH,
        seed_path=seed,
        schema_path=_SCHEMA_PATH,
        golden_paths=[golden],
        today=date(2026, 11, 28),
    )
    assert any("leakage" in err for err in errors)


def test_seed_kb_covers_all_categories_and_avoids_wrong_hours() -> None:
    """S1-05 & S1-10: Every category has >= 1 approved entry and no answer has '4:30 PM'."""
    errors, _, stats = validate_kb(
        facts_path=_FACTS_PATH,
        seed_path=_SEED_PATH,
        schema_path=_SCHEMA_PATH,
        golden_paths=[Path("data/golden/test.jsonl"), Path("data/golden/dev.jsonl")],
        today=date(2026, 11, 28),
    )
    assert errors == []
    assert stats["entries"] >= 40
    assert stats["categories"] == 12

    entries = json.loads(_SEED_PATH.read_text(encoding="utf-8"))
    for entry in entries:
        assert "4:30" not in entry["answer"]


def test_facts_json_unique_ids_and_https_sources() -> None:
    """S1-06: facts.json IDs are unique and every fact has an https source_url."""
    facts_map, errors = load_facts(_FACTS_PATH)
    assert errors == []
    assert len(facts_map) >= 40
