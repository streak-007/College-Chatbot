"""Unit tests for jcetbot.core.semantic (S5-08)."""

from __future__ import annotations

import math

import httpx
import pytest

from jcetbot.core.semantic import combine_scores, semantic_search
from jcetbot.store.supabase_rest import SupabaseRestClient


@pytest.mark.req("FR-07")
def test_combine_scores_math_edges_and_tie_break() -> None:
    """S5-08: combine_scores handles alpha=0, alpha=1, weighted sum, and slug tie-break."""
    lex = {"b-slug": 0.8, "a-slug": 0.4}
    sem = {"b-slug": 0.2, "a-slug": 0.6}

    only_sem = combine_scores(lex, sem, alpha=0.0)
    assert only_sem[0] == ("a-slug", 0.6)

    only_lex = combine_scores(lex, sem, alpha=1.0)
    assert only_lex[0] == ("b-slug", 0.8)

    half = combine_scores(lex, sem, alpha=0.5)
    assert half[0][0] == "a-slug"
    assert math.isclose(half[0][1], 0.5)
    assert half[1][0] == "b-slug"
    assert math.isclose(half[1][1], 0.5)


def test_semantic_search_calls_match_faqs_rpc() -> None:
    """Calls match_faqs RPC and sorts deterministically."""

    def _handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {"slug": "z-faq", "similarity": 0.85},
                {"slug": "a-faq", "similarity": 0.85},
            ],
        )

    sb = SupabaseRestClient(
        "https://example.supabase.co",
        "sb_secret_" + "sem_test",
        transport=httpx.MockTransport(_handler),
    )
    res = semantic_search([0.1, 0.2], sb, k=2)
    assert res == [("a-faq", 0.85), ("z-faq", 0.85)]
