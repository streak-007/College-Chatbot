"""Lexical and hybrid routing decision logic (Part 3.4) and threshold loader."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from jcetbot.core.lexical import Candidate
from jcetbot.core.semantic import combine_scores

LexicalRoute = Literal["lexical", "suggest", "fallback"]
HybridRoute = Literal["lexical", "semantic", "llm", "suggest", "fallback"]

_JOINER_RE = re.compile(r"(?:\band\b|\balso\b|&)", re.IGNORECASE)


@dataclass(frozen=True)
class Thresholds:
    """Calibrated retrieval thresholds loaded from data/thresholds.json."""

    tau_direct: float
    tau_suggest: float
    delta: float
    lambda_weight: float
    tau_sem: float = 0.45
    alpha: float = 0.6


@dataclass(frozen=True)
class Decision:
    """Router decision for a lexical-only retrieval pass."""

    route: LexicalRoute
    top: Candidate | None
    suggestions: tuple[Candidate, ...]


@dataclass(frozen=True)
class HybridDecision:
    """Router decision for the full Part 3.4 hybrid pipeline."""

    route: HybridRoute
    top: Candidate | None
    suggestions: tuple[Candidate, ...]
    combined_scores: tuple[tuple[str, float], ...]


def load_thresholds(path: Path | None = None) -> Thresholds:
    """Load calibrated thresholds from JSON."""
    target = path or Path("data/thresholds.json")
    raw = json.loads(target.read_text(encoding="utf-8"))
    return Thresholds(
        tau_direct=float(raw["tau_direct"]),
        tau_suggest=float(raw["tau_suggest"]),
        delta=float(raw["delta"]),
        lambda_weight=float(raw["lambda_weight"]),
        tau_sem=float(raw.get("tau_sem", 0.45)),
        alpha=float(raw.get("alpha", 0.6)),
    )


_MIN_COMPOUND_CANDIDATES = 2


def is_compound(text: str, candidates: Sequence[Candidate], delta: float) -> bool:
    """Detect compound queries (>1 '?', close top-2 candidates, or joiners connecting intents)."""
    if text.count("?") > 1:
        return True
    if (
        len(candidates) >= _MIN_COMPOUND_CANDIDATES
        and (candidates[0].score - candidates[1].score) < delta
    ):
        return True
    return bool(_JOINER_RE.search(text) and len(candidates) >= _MIN_COMPOUND_CANDIDATES)


def decide_lexical(candidates: Sequence[Candidate], thresholds: Thresholds) -> Decision:
    """Route candidates to lexical answer, top-3 suggestions, or fallback."""
    if not candidates:
        return Decision(route="fallback", top=None, suggestions=())

    top = candidates[0]
    second_score = candidates[1].score if len(candidates) > 1 else 0.0
    margin = top.score - second_score

    if top.score >= thresholds.tau_direct and margin >= thresholds.delta:
        return Decision(route="lexical", top=top, suggestions=())
    if top.score >= thresholds.tau_suggest:
        return Decision(route="suggest", top=top, suggestions=tuple(candidates[:3]))
    return Decision(route="fallback", top=top, suggestions=())


def decide_hybrid(
    candidates: Sequence[Candidate],
    thresholds: Thresholds,
    *,
    semantic_scores: Mapping[str, float] | None = None,
    generation_allowed: bool = False,
    compound: bool = False,
) -> HybridDecision:
    """Execute full Part 3.4 router decision table."""
    if candidates:
        top = candidates[0]
        second = candidates[1].score if len(candidates) > 1 else 0.0
        if top.score >= thresholds.tau_direct and (top.score - second) >= thresholds.delta:
            return HybridDecision(route="lexical", top=top, suggestions=(), combined_scores=())

    if semantic_scores is not None:
        lex_map = {c.slug: c.score for c in candidates}
        cand_by_slug = {c.slug: c for c in candidates}
        combined = combine_scores(lex_map, semantic_scores, thresholds.alpha)
        if combined:
            s_top_slug, s_top = combined[0]
            s_second = combined[1][1] if len(combined) > 1 else 0.0
            top_cand = cand_by_slug.get(
                s_top_slug, Candidate(slug=s_top_slug, score=s_top, cos_word=0.0, cos_char=0.0)
            )
            top3_cands = tuple(
                cand_by_slug.get(slug, Candidate(slug=slug, score=sc, cos_word=0.0, cos_char=0.0))
                for slug, sc in combined[:3]
            )
            if s_top >= thresholds.tau_sem and (s_top - s_second) >= thresholds.delta:
                if compound and generation_allowed:
                    return HybridDecision(
                        route="llm",
                        top=top_cand,
                        suggestions=top3_cands,
                        combined_scores=tuple(combined),
                    )
                return HybridDecision(
                    route="semantic",
                    top=top_cand,
                    suggestions=(),
                    combined_scores=tuple(combined),
                )
            if s_top >= thresholds.tau_suggest:
                return HybridDecision(
                    route="suggest",
                    top=top_cand,
                    suggestions=top3_cands,
                    combined_scores=tuple(combined),
                )
            return HybridDecision(
                route="fallback", top=top_cand, suggestions=(), combined_scores=tuple(combined)
            )

    lex_dec = decide_lexical(candidates, thresholds)
    return HybridDecision(
        route=lex_dec.route,
        top=lex_dec.top,
        suggestions=lex_dec.suggestions,
        combined_scores=(),
    )
