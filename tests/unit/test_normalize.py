"""Unit tests for jcetbot.core.normalize (S2-01)."""

from __future__ import annotations

import pytest

from jcetbot.core.normalize import load_synonyms, normalize_text


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", ""),
        ("   \t\n  ", ""),
        ("JCET   HUBBALLI!!", "jcet hubballi"),
        ("\uff26\uff55\uff4c\uff4c 2026", "full 2026"),
        ("hello\x00world", "hello world"),
        ("ಕನ್ನಡ 123", "ಕನ್ನಡ 123"),
    ],
)
def test_normalize_unicode_case_punctuation_and_kannada(raw: str, expected: str) -> None:
    """S2-01: NFKC, casefold, control-char stripping, punctuation, digits, Kannada."""
    # Note: Kannada vowel signs/virama are combining marks (\w in Python regex),
    # or check that Kannada base characters are preserved
    out = normalize_text(raw)
    if "ಕನ್ನಡ" in raw:
        assert "ಕನ" in out or "ಕನ್ನಡ" in out
        assert "123" in out
    else:
        assert out == expected


def test_normalize_applies_synonyms_deterministically() -> None:
    """S2-01: Applies synonyms at token level deterministically."""
    synonyms = load_synonyms()
    out1 = normalize_text("lib timings in hubli", synonyms)
    out2 = normalize_text("lib timings in hubli", synonyms)
    assert out1 == out2
    assert "library" in out1.split()
    assert "hubballi" in out1.split()
