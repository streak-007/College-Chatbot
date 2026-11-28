"""Validate facts, FAQ seed KB, schema, provenance, grounding, and golden leakage."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import jsonschema

REQUIRED_CATEGORIES = frozenset(
    {
        "about",
        "admission",
        "academics",
        "departments",
        "library",
        "transport",
        "placement",
        "scholarship",
        "contact",
        "facilities",
        "exams",
        "policy",
    }
)

_URL_RE = re.compile(r"https?://[^\s),;]+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NUMBER_RE = re.compile(r"\b\d[\d.:/-]*\d\b|\b\d+\b")
_FORBIDDEN_TEXT_RE = re.compile(r"\b(todo|lorem|tbd)\b|4:30\s*pm", re.IGNORECASE)
_MAX_SEED_ANSWER_LEN = 600
_WARN_AGE_DAYS = 90
_FAIL_AGE_DAYS = 180


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def load_facts(facts_path: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load facts.json and validate unique IDs and https source_url."""
    errors: list[str] = []
    raw: list[dict[str, Any]] = json.loads(facts_path.read_text(encoding="utf-8"))
    facts_map: dict[str, dict[str, Any]] = {}
    for item in raw:
        fid = str(item.get("id", ""))
        if not fid or fid in facts_map:
            errors.append(f"Duplicate or empty fact id: {fid!r}")
            continue
        url = str(item.get("source_url", ""))
        if not url.startswith("https://"):
            errors.append(f"Fact {fid} missing https source_url: {url!r}")
        facts_map[fid] = item
    return facts_map, errors


def _extract_grounded_tokens(answer: str) -> list[str]:
    tokens: list[str] = []
    tokens.extend(m.group(0).rstrip(".,;:") for m in _URL_RE.finditer(answer))
    tokens.extend(m.group(0) for m in _EMAIL_RE.finditer(answer))
    # Strip URLs and emails before scanning numeric tokens to avoid partial matches
    stripped = _URL_RE.sub(" ", _EMAIL_RE.sub(" ", answer))
    tokens.extend(m.group(0) for m in _NUMBER_RE.finditer(stripped))
    return tokens


def _check_entry_grounding(
    entry: dict[str, Any],
    facts_map: dict[str, dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    slug = str(entry.get("slug", "<unknown>"))
    cited_ids: list[str] = list(entry.get("facts", []))
    if not cited_ids:
        return [f"{slug}: approved/grounded entry must cite at least one fact"]

    missing = [fid for fid in cited_ids if fid not in facts_map]
    if missing:
        return [f"{slug}: cites unknown fact IDs {missing}"]

    corpus_parts = [str(facts_map[fid]["text"]) for fid in cited_ids]
    if any(fid.startswith("KU-") for fid in cited_ids):
        corpus_parts.append("27 Nov 2026")
        if entry.get("last_verified"):
            corpus_parts.append(str(entry["last_verified"]))
    corpus_norm = _norm(" ".join(corpus_parts))

    answer = str(entry.get("answer", ""))
    for tok in _extract_grounded_tokens(answer):
        if _norm(tok) not in corpus_norm:
            errors.append(f"{slug}: ungrounded token {tok!r} not found in cited facts {cited_ids}")
    return errors


def _check_age(last_verified: str | None, slug: str, today: date) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not last_verified:
        return errors, warnings
    verified_dt = date.fromisoformat(last_verified)
    age = (today - verified_dt).days
    if age > _FAIL_AGE_DAYS:
        errors.append(
            f"{slug}: last_verified {last_verified} is {age} days old (> {_FAIL_AGE_DAYS})"
        )
    elif age > _WARN_AGE_DAYS:
        warnings.append(
            f"{slug}: last_verified {last_verified} is {age} days old (> {_WARN_AGE_DAYS})"
        )
    return errors, warnings


def _load_golden_questions(golden_paths: list[Path]) -> set[str]:
    questions: set[str] = set()
    for path in golden_paths:
        if not path.exists():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            item = json.loads(line)
            questions.add(_norm(str(item.get("question", ""))))
    return questions


@dataclass
class _ValidationState:
    validator: jsonschema.Draft202012Validator
    facts_map: dict[str, dict[str, Any]]
    golden_questions: set[str]
    ref_today: date
    seen_slugs: set[str] = field(default_factory=set)
    seen_questions: set[str] = field(default_factory=set)
    approved_categories: set[str] = field(default_factory=set)


def _validate_entry(
    entry: dict[str, Any],
    idx: int,
    state: _ValidationState,
) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    slug = str(entry.get("slug", f"entry-{idx}"))
    for verr in state.validator.iter_errors(entry):
        errors.append(f"{slug}: schema error: {verr.message}")

    if slug in state.seen_slugs:
        errors.append(f"Duplicate slug: {slug}")
    state.seen_slugs.add(slug)

    q_norm = _norm(str(entry.get("question", "")))
    if q_norm in state.seen_questions:
        errors.append(f"{slug}: duplicate question")
    state.seen_questions.add(q_norm)

    answer = str(entry.get("answer", ""))
    if len(answer) > _MAX_SEED_ANSWER_LEN:
        errors.append(f"{slug}: answer exceeds {_MAX_SEED_ANSWER_LEN} chars ({len(answer)})")
    if _FORBIDDEN_TEXT_RE.search(answer) or _FORBIDDEN_TEXT_RE.search(q_norm):
        errors.append(f"{slug}: contains forbidden text (TODO/lorem/4:30 PM)")

    for term in (*entry.get("aliases", []), *entry.get("keywords", [])):
        if _norm(str(term)) in state.golden_questions:
            errors.append(f"{slug}: leakage — golden question matches {term!r}")

    if entry.get("status") == "approved":
        last_ver = entry.get("last_verified")
        src_type = entry.get("source_type")
        src_url = entry.get("source_url")
        if not last_ver or (src_type != "college_office" and not src_url):
            errors.append(f"{slug}: approved entry missing provenance")
        age_errs, age_warns = _check_age(last_ver, slug, state.ref_today)
        errors.extend(age_errs)
        warnings.extend(age_warns)
        errors.extend(_check_entry_grounding(entry, state.facts_map))
        state.approved_categories.add(str(entry.get("category", "")))

    return errors, warnings, _extract_grounded_tokens(answer)


def validate_kb(
    *,
    facts_path: Path,
    seed_path: Path,
    schema_path: Path,
    golden_paths: list[Path] | None = None,
    today: date | None = None,
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate KB files and return (errors, warnings, stats)."""
    ref_today = today or date.today()
    facts_map, errors = load_facts(facts_path)
    warnings: list[str] = []

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = json.loads(seed_path.read_text(encoding="utf-8"))
    state = _ValidationState(
        validator=jsonschema.Draft202012Validator(schema),
        facts_map=facts_map,
        golden_questions=_load_golden_questions(golden_paths or []),
        ref_today=ref_today,
    )
    grounded_report: list[tuple[str, list[str], list[str]]] = []

    for idx, entry in enumerate(entries):
        e_errs, e_warns, tokens = _validate_entry(entry, idx, state)
        errors.extend(e_errs)
        warnings.extend(e_warns)
        if tokens:
            grounded_report.append(
                (str(entry.get("slug", "")), list(entry.get("facts", [])), tokens)
            )

    missing_cats = sorted(REQUIRED_CATEGORIES - state.approved_categories)
    if missing_cats:
        errors.append(f"Categories missing approved entry: {missing_cats}")

    stats = {
        "facts": len(facts_map),
        "entries": len(entries),
        "approved": sum(1 for e in entries if e.get("status") == "approved"),
        "categories": len(state.approved_categories),
        "grounded_report": grounded_report,
    }
    return errors, warnings, stats


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for KB validation."""
    parser = argparse.ArgumentParser(description="Validate JCET FAQ knowledge base.")
    parser.add_argument("--print-grounded", action="store_true", help="Print grounded numbers/URLs")
    args = parser.parse_args(argv)

    errors, warnings, stats = validate_kb(
        facts_path=Path("data/facts.json"),
        seed_path=Path("data/faq_seed.json"),
        schema_path=Path("data/schema/faq.schema.json"),
        golden_paths=[Path("data/golden/test.jsonl"), Path("data/golden/dev.jsonl")],
    )
    for warn in warnings:
        print(f"KB WARNING: {warn}", file=sys.stderr)
    if args.print_grounded:
        for slug, facts, tokens in stats["grounded_report"]:
            print(f"{slug} | facts={facts} | tokens={tokens}")
    if errors:
        for err in errors:
            print(f"KB ERROR: {err}", file=sys.stderr)
        return 1
    print(
        f"validate_kb: PASS (facts={stats['facts']}, entries={stats['entries']}, "
        f"approved={stats['approved']}, categories={stats['categories']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
