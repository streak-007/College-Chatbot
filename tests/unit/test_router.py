"""Unit tests for jcetbot.core.router (S2-07)."""

from __future__ import annotations

import pytest

from jcetbot.core.lexical import Candidate
from jcetbot.core.router import (
    Thresholds,
    decide_hybrid,
    decide_lexical,
    is_compound,
    load_thresholds,
)


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(
    ("scores", "expected_route"),
    [
        ([], "fallback"),
        ([0.10, 0.05], "fallback"),
        ([0.249, 0.05], "fallback"),
        ([0.25, 0.20], "suggest"),
        ([0.50, 0.45], "suggest"),
        ([0.50, 0.42], "lexical"),
        ([0.45, 0.37], "lexical"),
        ([0.45], "lexical"),
    ],
)
def test_decide_lexical_thresholds_and_margin(scores: list[float], expected_route: str) -> None:
    """S2-07: Table tests at/below/above tau_direct, tau_suggest, and delta."""
    thresholds = Thresholds(tau_direct=0.45, tau_suggest=0.25, delta=0.08, lambda_weight=0.6)
    candidates = [
        Candidate(slug=f"slug-{i}", score=s, cos_word=s, cos_char=s) for i, s in enumerate(scores)
    ]
    decision = decide_lexical(candidates, thresholds)
    assert decision.route == expected_route
    if expected_route == "suggest":
        assert len(decision.suggestions) == min(3, len(candidates))


def test_load_thresholds_reads_json() -> None:
    """load_thresholds loads calibrated thresholds from data/thresholds.json."""
    th = load_thresholds()
    assert 0.0 < th.tau_suggest < th.tau_direct < 1.0
    assert th.delta > 0.0


@pytest.mark.req("FR-03")
@pytest.mark.req("FR-05")
@pytest.mark.parametrize(
    ("lex_scores", "sem_scores", "compound", "gen_allowed", "expected_route"),
    [
        # Step 1: lexical >= tau_direct and margin >= delta -> lexical (even if sem provided)
        ([0.60, 0.40], {"slug-0": 0.1, "slug-1": 0.9}, False, True, "lexical"),
        # Step 2: semantic available, combined >= tau_sem & margin >= delta, non-compound
        ([0.20, 0.15], {"slug-0": 0.90, "slug-1": 0.10}, False, True, "semantic"),
        # Step 3: semantic available, combined >= tau_sem & margin >= delta, compound & gen -> llm
        ([0.20, 0.15], {"slug-0": 0.90, "slug-1": 0.10}, True, True, "llm"),
        # Step 3b: compound but generation_allowed=False -> semantic (not llm)
        ([0.20, 0.15], {"slug-0": 0.90, "slug-1": 0.10}, True, False, "semantic"),
        # Step 4: combined < tau_sem (or narrow margin) but >= tau_suggest -> suggest
        ([0.30, 0.28], {"slug-0": 0.35, "slug-1": 0.33}, False, False, "suggest"),
        # Step 5: combined < tau_suggest -> fallback
        ([0.10, 0.05], {"slug-0": 0.10, "slug-1": 0.05}, False, False, "fallback"),
        # Step 5b: semantic_scores=None falls back to decide_lexical (suggest / fallback)
        ([0.30, 0.25], None, False, False, "suggest"),
        ([0.10, 0.05], None, False, False, "fallback"),
        ([], None, False, False, "fallback"),
    ],
)
def test_decide_hybrid_part34_rows(
    lex_scores: list[float],
    sem_scores: dict[str, float] | None,
    compound: bool,
    gen_allowed: bool,
    expected_route: str,
) -> None:
    """S6-01: Every row of the Part 3.4 hybrid router decision table."""
    th = Thresholds(
        tau_direct=0.45,
        tau_suggest=0.25,
        delta=0.08,
        lambda_weight=0.6,
        tau_sem=0.45,
        alpha=0.6,
    )
    cands = [
        Candidate(slug=f"slug-{i}", score=s, cos_word=s, cos_char=s)
        for i, s in enumerate(lex_scores)
    ]
    decision = decide_hybrid(
        cands,
        th,
        semantic_scores=sem_scores,
        generation_allowed=gen_allowed,
        compound=compound,
    )
    assert decision.route == expected_route
    if expected_route == "suggest":
        assert 1 <= len(decision.suggestions) <= 3


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(
    ("text", "scores", "expected"),
    [
        ("What is the fee? And where is the hostel?", [0.5, 0.2], True),
        ("Tell me about fees and hostel", [0.4, 0.2], True),
        ("Tell me about fees and hostel", [0.4], False),
        ("What is the fee?", [0.40, 0.38], True),
        ("What is the fee?", [0.50, 0.20], False),
    ],
)
def test_is_compound(text: str, scores: list[float], expected: bool) -> None:
    """S6-02: Compound query detection (>1 '?', close top-2, or joiner with >=2 cands)."""
    cands = [
        Candidate(slug=f"slug-{i}", score=s, cos_word=s, cos_char=s) for i, s in enumerate(scores)
    ]
    assert is_compound(text, cands, delta=0.08) is expected
