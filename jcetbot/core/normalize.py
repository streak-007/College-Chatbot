"""Deterministic Unicode, punctuation, and synonym normalization for queries and KB docs."""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Mapping, Sequence
from pathlib import Path

_KEEP_CHAR_RE = re.compile(r"[^\w\s\u0C80-\u0CFF]|_", re.UNICODE)


def load_synonyms(path: Path | None = None) -> dict[str, tuple[str, ...]]:
    """Load synonym map from JSON file into immutable tuple values."""
    target = path or Path("data/synonyms.json")
    if not target.exists():
        return {}
    raw: dict[str, list[str]] = json.loads(target.read_text(encoding="utf-8"))
    return {
        k.casefold().strip(): tuple(v.casefold().strip() for v in vals if v.strip())
        for k, vals in raw.items()
        if k.strip()
    }


def _strip_control_chars(text: str) -> str:
    if text.isprintable():
        return text
    return "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)


def normalize_text(
    text: str,
    synonyms: Mapping[str, Sequence[str]] | None = None,
) -> str:
    """Normalize text: NFKC, casefold, strip controls, punctuation->space, synonyms."""
    if not text:
        return ""
    cleaned = unicodedata.normalize("NFKC", text).casefold()
    cleaned = _strip_control_chars(cleaned)
    cleaned = _KEEP_CHAR_RE.sub(" ", cleaned)
    tokens = cleaned.split()
    if not tokens:
        return ""
    if not synonyms:
        return " ".join(tokens)

    expanded: list[str] = []
    for tok in tokens:
        expanded.append(tok)
        for syn in synonyms.get(tok, ()):
            for sub in syn.split():
                if sub not in expanded:
                    expanded.append(sub)
    return " ".join(expanded)
