"""Unit tests for jcetbot.core.stopwords."""

from __future__ import annotations

from jcetbot.core.stopwords import STOPWORDS


def test_stopwords_bounded_and_preserves_domain_terms() -> None:
    """Stopword list has <= 60 words and never drops domain tokens."""
    assert len(STOPWORDS) <= 60
    for domain_word in ("cse", "ece", "vtu", "mba", "hostel", "fee", "library", "bus"):
        assert domain_word not in STOPWORDS
