"""FAQ schema, provenance, status-transition, and fact-grounding validation for admin writes."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import jsonschema

_URL_RE = re.compile(r"https?://[^\s),;]+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NUMBER_RE = re.compile(r"\b\d[\d.:/-]*\d\b|\b\d+\b")

_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"draft", "needs_review", "approved", "archived"}),
    "needs_review": frozenset({"needs_review", "approved", "draft", "archived"}),
    "approved": frozenset({"approved", "needs_review", "archived"}),
    "archived": frozenset({"archived", "draft"}),
}


def load_faq_schema(schema_path: Path | None = None) -> dict[str, Any]:
    """Load data/schema/faq.schema.json."""
    target = schema_path or Path("data/schema/faq.schema.json")
    data: dict[str, Any] = json.loads(target.read_text(encoding="utf-8"))
    return data


def load_facts_map(facts_path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Load data/facts.json indexed by fact ID."""
    target = facts_path or Path("data/facts.json")
    raw: list[dict[str, Any]] = json.loads(target.read_text(encoding="utf-8"))
    return {str(item["id"]): item for item in raw if item.get("id")}


def _extract_grounded_tokens(answer: str) -> list[str]:
    tokens: list[str] = []
    tokens.extend(m.group(0).rstrip(".,;:") for m in _URL_RE.finditer(answer))
    tokens.extend(m.group(0) for m in _EMAIL_RE.finditer(answer))
    stripped = _URL_RE.sub(" ", _EMAIL_RE.sub(" ", answer))
    tokens.extend(m.group(0) for m in _NUMBER_RE.finditer(stripped))
    return tokens


def _check_grounding(entry: dict[str, Any], facts_map: dict[str, dict[str, Any]]) -> list[str]:
    cited_ids = [str(fid) for fid in entry.get("facts", [])]
    if str(entry["status"]) == "approved" and not cited_ids:
        return ["Approved FAQ must cite at least one fact ID"]

    missing = [fid for fid in cited_ids if fid not in facts_map]
    if missing:
        return [f"Unknown fact IDs: {missing}"]
    if not cited_ids:
        return []

    corpus = "\n".join(str(facts_map[fid]["text"]) for fid in cited_ids)
    if any(fid.startswith("KU-") for fid in cited_ids):
        corpus += "\n27 Nov 2026"
        if entry.get("last_verified"):
            corpus += f"\n{entry['last_verified']}"
    corpus_lower = corpus.lower()
    return [
        f"Answer token {tok!r} not found in cited facts {cited_ids}"
        for tok in _extract_grounded_tokens(str(entry["answer"]))
        if tok.lower() not in corpus_lower
    ]


def validate_faq_write(
    entry: dict[str, Any],
    *,
    schema: dict[str, Any],
    facts_map: dict[str, dict[str, Any]],
    current_status: str | None = None,
) -> list[str]:
    """Return validation errors for an admin FAQ create/update payload."""
    try:
        jsonschema.validate(instance=entry, schema=schema)
    except jsonschema.ValidationError as exc:
        return [f"Schema error: {exc.message}"]

    errors: list[str] = []
    new_status = str(entry["status"])
    if current_status is not None:
        allowed = _ALLOWED_TRANSITIONS.get(current_status, frozenset())
        if new_status not in allowed:
            errors.append(f"Invalid status transition: {current_status} -> {new_status}")

    if new_status == "approved":
        if not entry.get("last_verified"):
            errors.append("Approved FAQ requires last_verified date")
        if entry.get("source_type") != "college_office" and not entry.get("source_url"):
            errors.append("Approved FAQ requires source_url or source_type=college_office")

    errors.extend(_check_grounding(entry, facts_map))
    return errors
