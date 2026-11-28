"""Grounding validator for LLM composer JSON outputs (R-04.1, FR-07, NFR-05)."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping

_URL_RE = re.compile(r"https?://[^\s),;]+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NUMBER_RE = re.compile(r"\b\d[\d.:/-]*\d\b|\b\d+\b")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\([^)]+\)")
_MAX_ANSWER_LEN = 600


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _extract_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    tokens.extend(m.group(0).rstrip(".,;:") for m in _URL_RE.finditer(text))
    tokens.extend(m.group(0) for m in _EMAIL_RE.finditer(text))
    stripped = _URL_RE.sub(" ", _EMAIL_RE.sub(" ", text))
    tokens.extend(m.group(0) for m in _NUMBER_RE.finditer(stripped))
    return tokens


def _validate_structure(
    data: object,
    provided_contexts: Mapping[str, str],
) -> tuple[str, list[str], list[str]]:
    reasons: list[str] = []
    if not isinstance(data, dict):
        return "", [], ["Response JSON must be an object"]
    if data.get("answerable") is not True:
        reasons.append("answerable is not true")

    answer = data.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        reasons.append("answer must be a non-empty string")
        answer = ""
    elif len(answer) > _MAX_ANSWER_LEN:
        reasons.append(f"answer exceeds {_MAX_ANSWER_LEN} characters")

    raw_ids = data.get("used_faq_ids")
    if not isinstance(raw_ids, list) or not raw_ids or not all(isinstance(i, str) for i in raw_ids):
        reasons.append("used_faq_ids must be a non-empty list of strings")
        return answer, [], reasons

    unknown_ids = [fid for fid in raw_ids if fid not in provided_contexts]
    if unknown_ids:
        reasons.append(f"used_faq_ids contains unknown IDs: {unknown_ids}")
    return answer, list(raw_ids), reasons


def validate_composer_output(
    raw_json: str,
    provided_contexts: Mapping[str, str],
) -> tuple[bool, tuple[str, ...]]:
    """Validate composer JSON output against schema, formatting, and grounding rules."""
    try:
        data = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError):
        return False, ("Invalid JSON",)

    answer, used_ids, reasons = _validate_structure(data, provided_contexts)
    if answer and _HTML_TAG_RE.search(answer):
        reasons.append("answer contains HTML tags")
    if answer and _MD_LINK_RE.search(answer):
        reasons.append("answer contains markdown links")

    if answer and used_ids and all(fid in provided_contexts for fid in used_ids):
        corpus = _norm(" ".join(provided_contexts[fid] for fid in used_ids))
        for tok in _extract_tokens(answer):
            if _norm(tok) not in corpus:
                reasons.append(f"ungrounded token {tok!r} not in provided contexts")

    return len(reasons) == 0, tuple(reasons)
