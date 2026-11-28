"""Lexical-only routing decision logic and threshold schema loader."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from jcetbot.core.lexical import Candidate

LexicalRoute = Literal["lexical", "suggest", "fallback"]


@dataclass(frozen=True)
class Thresholds:
    """Calibrated retrieval thresholds loaded from data/thresholds.json."""

    tau_direct: float
    tau_suggest: float
    delta: float
    lambda_weight: float


@dataclass(frozen=True)
class Decision:
    """Router decision for a lexical retrieval pass."""

    route: LexicalRoute
    top: Candidate | None
    suggestions: tuple[Candidate, ...]


def load_thresholds(path: Path | None = None) -> Thresholds:
    """Load calibrated thresholds from JSON."""
    target = path or Path("data/thresholds.json")
    raw = json.loads(target.read_text(encoding="utf-8"))
    return Thresholds(
        tau_direct=float(raw["tau_direct"]),
        tau_suggest=float(raw["tau_suggest"]),
        delta=float(raw["delta"]),
        lambda_weight=float(raw["lambda_weight"]),
    )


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
