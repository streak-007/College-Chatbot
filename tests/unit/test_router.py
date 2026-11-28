"""Unit tests for jcetbot.core.router (S2-07)."""

from __future__ import annotations

import pytest

from jcetbot.core.lexical import Candidate
from jcetbot.core.router import Thresholds, decide_lexical, load_thresholds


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
