"""Semantic search via Supabase pgvector RPC and hybrid score combination."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from jcetbot.store.supabase_rest import SupabaseRestClient


def semantic_search(
    query_vector: Sequence[float],
    client: SupabaseRestClient,
    *,
    k: int = 5,
) -> list[tuple[str, float]]:
    """Call match_faqs RPC and return [(slug, similarity)] sorted deterministically."""
    if not query_vector or k <= 0:
        return []
    rows = client.rpc(
        "match_faqs",
        {"query_embedding": list(query_vector), "match_count": k},
    )
    if not isinstance(rows, list):
        return []
    results = [(str(row["slug"]), float(row["similarity"])) for row in rows]
    results.sort(key=lambda item: (-item[1], item[0]))
    return results


def combine_scores(
    lex_scores: Mapping[str, float],
    sem_scores: Mapping[str, float],
    alpha: float,
) -> list[tuple[str, float]]:
    """Combine lexical and semantic scores: alpha * lex + (1 - alpha) * sem."""
    if not 0.0 <= alpha <= 1.0:
        raise ValueError(f"alpha must be in [0, 1], got {alpha}")
    all_slugs = set(lex_scores.keys()) | set(sem_scores.keys())
    combined = [
        (slug, alpha * lex_scores.get(slug, 0.0) + (1.0 - alpha) * sem_scores.get(slug, 0.0))
        for slug in all_slugs
    ]
    combined.sort(key=lambda item: (-item[1], item[0]))
    return combined
