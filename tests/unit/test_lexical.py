"""Unit tests for jcetbot.core.lexical (S2-03..S2-06, S2-08, S2-09)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from jcetbot.core.lexical import LexicalIndex
from jcetbot.core.normalize import load_synonyms


def _load_seed() -> list[dict[str, object]]:
    return list(json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8")))


@pytest.mark.req("FR-02")
def test_index_returns_exact_question_as_top1() -> None:
    """S2-03: Every approved FAQ question retrieves its own slug as top-1."""
    faqs = _load_seed()
    syns = load_synonyms()
    index = LexicalIndex.build(faqs, synonyms=syns)

    for faq in faqs:
        if faq["status"] != "approved":
            continue
        results = index.query(str(faq["question"]), k=3)
        assert results, f"No results for {faq['slug']}"
        assert results[0].slug == faq["slug"]


def test_typo_tolerance() -> None:
    """S2-04: Typo 'libary timmings' retrieves library-timings."""
    index = LexicalIndex.build(_load_seed(), synonyms=load_synonyms())
    results = index.query("libary timmings", k=3)
    assert results
    assert results[0].slug == "library-timings"


def test_deterministic_ordering_and_tie_break() -> None:
    """S2-05: Identical queries produce identical ordering and tie-break by slug asc."""
    faqs = [
        {"slug": "zeta-faq", "question": "college bus route", "status": "approved"},
        {"slug": "alpha-faq", "question": "college bus route", "status": "approved"},
    ]
    index = LexicalIndex.build(faqs)
    r1 = index.query("college bus route", k=2)
    r2 = index.query("college bus route", k=2)
    assert r1 == r2
    assert [c.slug for c in r1] == ["alpha-faq", "zeta-faq"]
    assert index.query("   ") == []


def test_empty_index_raises_clear_error() -> None:
    """S2-06: Building an index with no approved FAQs raises ValueError."""
    with pytest.raises(ValueError, match="no approved FAQs"):
        LexicalIndex.build([])
    with pytest.raises(ValueError, match="no approved FAQs"):
        LexicalIndex.build([{"slug": "draft-1", "question": "q", "status": "draft"}])


@pytest.mark.req("FR-02")
@pytest.mark.req("FR-10")
def test_non_approved_faqs_never_returned() -> None:
    """S2-08: Non-approved FAQs are excluded from the index."""
    faqs = [
        {"slug": "approved-1", "question": "library hours", "status": "approved"},
        {"slug": "draft-1", "question": "secret draft faq", "status": "draft"},
        {"slug": "review-1", "question": "needs review faq", "status": "needs_review"},
        {"slug": "arch-1", "question": "archived faq", "status": "archived"},
    ]
    index = LexicalIndex.build(faqs)
    assert index.slugs == ("approved-1",)
    results = index.query("secret draft faq", k=5)
    assert all(c.slug == "approved-1" for c in results)


@pytest.mark.slow
def test_build_and_query_performance_200_synthetic_faqs() -> None:
    """S2-09: Build < 200 ms and query < 20 ms for 200 synthetic FAQs."""
    faqs = [
        {
            "slug": f"faq-{i:03d}",
            "question": f"What is topic number {i} at JCET Hubballi?",
            "aliases": [f"alias {i} info", f"details {i}"],
            "keywords": [f"kw{i}", "jcet"],
            "status": "approved",
        }
        for i in range(200)
    ]
    t0 = time.perf_counter()
    index = LexicalIndex.build(faqs)
    build_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    res = index.query("topic number 42 at jcet", k=5)
    query_ms = (time.perf_counter() - t1) * 1000.0

    assert res[0].slug == "faq-042"
    assert build_ms < 200.0, f"build took {build_ms:.1f} ms"
    assert query_ms < 20.0, f"query took {query_ms:.1f} ms"
