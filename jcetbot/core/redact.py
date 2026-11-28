"""PII redaction for Indian mobile numbers, emails, Aadhaar-like numbers, and USNs."""

from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_USN_RE = re.compile(r"(?i)\b\d[A-Z]{2}\d{2}[A-Z]{2,3}\d{3}\b")
_AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("email", _EMAIL_RE, "[EMAIL]"),
    ("usn", _USN_RE, "[ID]"),
    ("aadhaar", _AADHAAR_RE, "[ID]"),
    ("phone", _PHONE_RE, "[PHONE]"),
)


def redact_pii(text: str) -> tuple[str, tuple[str, ...]]:
    """Redact PII-like substrings and return (redacted_text, found_kinds)."""
    if not text:
        return "", ()
    current = text
    found: list[str] = []
    for kind, pattern, replacement in _RULES:
        current, count = pattern.subn(replacement, current)
        if count > 0:
            found.append(kind)
    return current, tuple(found)
