"""Evaluate lexical/hybrid retrieval against golden splits and tune thresholds on dev."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.core.lexical import Candidate, LexicalIndex  # noqa: E402
from jcetbot.core.normalize import load_synonyms  # noqa: E402
from jcetbot.core.router import (  # noqa: E402
    HybridDecision,
    Thresholds,
    decide_hybrid,
    is_compound,
    load_thresholds,
)
from scripts.eval_grounding import generate_grounding_report  # noqa: E402

_IN_SCOPE_TYPES = frozenset({"in_scope", "paraphrase", "typo", "abbreviation"})
_OOS_TYPES = frozenset({"oos_general"})
_DEV_TOP1_GATE = 0.80
_DEV_TOP3_GATE = 0.92
_DEV_OOS_GATE = 0.10
_TEST_TOP1_GATE = 0.90
_TEST_TOP3_GATE = 0.97
_TEST_OOS_GATE = 0.05


@dataclass(frozen=True)
class EvalMetrics:
    """Aggregated evaluation metrics for a golden split."""

    total: int
    in_scope_total: int
    top1_acc: float
    top3_acc: float
    oos_total: int
    oos_false_answer: float
    p95_latency_ms: float
    per_type: dict[str, dict[str, float]]
    misses: list[dict[str, Any]]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _cosine(a: list[float], b: list[float]) -> float:
    na = math.hypot(*a)
    nb = math.hypot(*b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return sum(x * y for x, y in zip(a, b, strict=True)) / (na * nb)


def _eval_one(
    item: dict[str, Any],
    index: LexicalIndex,
    thresholds: Thresholds,
    faq_vecs: dict[str, list[float]],
    query_vecs: dict[str, list[float]],
) -> tuple[str, list[Candidate], HybridDecision, float]:
    q = str(item["question"])
    t0 = time.perf_counter()
    cands = index.query(q, k=5)
    sem_scores: dict[str, float] | None = None
    if query_vecs and str(item["id"]) in query_vecs:
        qv = query_vecs[str(item["id"])]
        sem_scores = {slug: _cosine(qv, fv) for slug, fv in faq_vecs.items()}
    decision = decide_hybrid(
        cands,
        thresholds,
        semantic_scores=sem_scores,
        compound=is_compound(q, cands, thresholds.delta),
    )
    return q, cands, decision, (time.perf_counter() - t0) * 1000.0


def _miss_entry(
    item: dict[str, Any], expected: str, cands: list[Candidate], route: str, q: str
) -> dict[str, Any]:
    return {
        "id": item["id"],
        "type": str(item["type"]),
        "expected": expected,
        "got": cands[0].slug if cands else None,
        "route": route,
        "score": round(cands[0].score, 4) if cands else 0.0,
        "question": q,
    }


def evaluate_split(
    items: list[dict[str, Any]],
    index: LexicalIndex,
    thresholds: Thresholds,
    *,
    fixtures: dict[str, Any] | None = None,
) -> EvalMetrics:
    """Run lexical or fixture-based hybrid retrieval evaluation on items."""
    in_scope_hits1 = in_scope_hits3 = in_scope_total = oos_total = oos_false = 0
    latencies: list[float] = []
    type_counts: dict[str, list[int]] = {}
    misses: list[dict[str, Any]] = []
    faq_vecs: dict[str, list[float]] = (fixtures or {}).get("faqs", {})
    query_vecs: dict[str, list[float]] = (fixtures or {}).get("queries", {}) if fixtures else {}

    for item in items:
        q, cands, decision, lat_ms = _eval_one(item, index, thresholds, faq_vecs, query_vecs)
        latencies.append(lat_ms)
        qtype = str(item["type"])
        expected_slug = item.get("expected_slug")
        type_counts.setdefault(qtype, [0, 0])[0] += 1

        if qtype in _IN_SCOPE_TYPES and isinstance(expected_slug, str):
            in_scope_total += 1
            if cands and cands[0].slug == expected_slug:
                in_scope_hits1 += 1
                type_counts[qtype][1] += 1
            else:
                misses.append(_miss_entry(item, expected_slug, cands, decision.route, q))
            if expected_slug in [c.slug for c in cands[:3]]:
                in_scope_hits3 += 1
        elif qtype in _OOS_TYPES:
            oos_total += 1
            if decision.route in {"lexical", "semantic", "llm"}:
                oos_false += 1
                misses.append(_miss_entry(item, "fallback/suggest", cands, decision.route, q))
            else:
                type_counts[qtype][1] += 1

    sorted_lat = sorted(latencies)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat))) if sorted_lat else 0
    per_type = {
        k: {"total": float(v[0]), "pass": float(v[1]), "rate": (v[1] / v[0] if v[0] else 0.0)}
        for k, v in sorted(type_counts.items())
    }
    return EvalMetrics(
        total=len(items),
        in_scope_total=in_scope_total,
        top1_acc=(in_scope_hits1 / in_scope_total) if in_scope_total else 0.0,
        top3_acc=(in_scope_hits3 / in_scope_total) if in_scope_total else 0.0,
        oos_total=oos_total,
        oos_false_answer=(oos_false / oos_total) if oos_total else 0.0,
        p95_latency_ms=sorted_lat[p95_idx] if sorted_lat else 0.0,
        per_type=per_type,
        misses=misses[:15],
    )


def tune_thresholds(
    dev_items: list[dict[str, Any]],
    faqs: list[dict[str, Any]],
    synonyms: dict[str, tuple[str, ...]],
    dev_path: Path,
) -> tuple[Thresholds, EvalMetrics, dict[str, Any]]:
    """Grid-search thresholds on dev split only."""
    lambdas = [0.5, 0.6, 0.7]
    tau_directs = [0.22, 0.25, 0.28, 0.32, 0.36]
    tau_suggests = [0.12, 0.15, 0.18]
    deltas = [0.02, 0.04, 0.06]
    tau_sems = [0.45]
    alphas = [0.6]

    best_score = -1.0
    best_th = Thresholds(0.32, 0.12, 0.02, 0.5, tau_sem=0.45, alpha=0.6)
    best_metrics: EvalMetrics | None = None

    for lam in lambdas:
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=lam)
        for td in tau_directs:
            for ts in tau_suggests:
                if ts >= td:
                    continue
                for d in deltas:
                    th = Thresholds(td, ts, d, lam, tau_sem=tau_sems[0], alpha=alphas[0])
                    m = evaluate_split(dev_items, index, th)
                    if m.oos_false_answer <= _DEV_OOS_GATE:
                        obj = m.top1_acc + 0.5 * m.top3_acc - m.oos_false_answer
                        if obj > best_score:
                            best_score, best_th, best_metrics = obj, th, m

    if best_metrics is None:
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=best_th.lambda_weight)
        best_metrics = evaluate_split(dev_items, index, best_th)

    provenance = {
        "date": datetime.now(tz=UTC).strftime("%Y-%m-%d"),
        "split": "dev",
        "golden_sha256": hashlib.sha256(dev_path.read_bytes()).hexdigest(),
        "git_sha": _get_git_sha(),
        "grid": {
            "lambda_weight": lambdas,
            "tau_direct": tau_directs,
            "tau_suggest": tau_suggests,
            "delta": deltas,
            "tau_sem": tau_sems,
            "alpha": alphas,
        },
    }
    return best_th, best_metrics, provenance


def _get_git_sha() -> str:
    git_exe = shutil.which("git") or "git"
    try:
        res = subprocess.run(  # noqa: S603
            [git_exe, "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return "unknown"


def render_eval_report(
    split: str,
    metrics: EvalMetrics,
    thresholds: Thresholds,
    *,
    variant: str = "lexical",
) -> str:
    """Render markdown evaluation report."""
    top1_gate = _TEST_TOP1_GATE if split == "test" else _DEV_TOP1_GATE
    top3_gate = _TEST_TOP3_GATE if split == "test" else _DEV_TOP3_GATE
    oos_gate = _TEST_OOS_GATE if split == "test" else _DEV_OOS_GATE

    title = (
        f"# Final Frozen Test Evaluation (`{variant}`)"
        if split == "test"
        else f"# Stage 02/06 Retrieval Evaluation (`{split}` split, `{variant}`)"
    )
    lines = [
        title,
        "",
        "## Summary",
        "| Metric | Value | Gate |",
        "|---|---|---|",
        f"| In-scope Top-1 | {metrics.top1_acc:.2%} ({metrics.in_scope_total} items) "
        f"| >= {top1_gate:.0%} |",
        f"| In-scope Top-3 | {metrics.top3_acc:.2%} ({metrics.in_scope_total} items) "
        f"| >= {top3_gate:.0%} |",
        f"| OOS false-answer | {metrics.oos_false_answer:.2%} ({metrics.oos_total} items) "
        f"| <= {oos_gate:.0%} |",
        f"| Query p95 latency | {metrics.p95_latency_ms:.2f} ms | — |",
        "",
        f"Thresholds: `lambda={thresholds.lambda_weight}`, `alpha={thresholds.alpha}`, "
        f"`tau_direct={thresholds.tau_direct}`, `tau_sem={thresholds.tau_sem}`, "
        f"`tau_suggest={thresholds.tau_suggest}`, `delta={thresholds.delta}`.",
        "",
        "## Per-Type Breakdown",
        "| Type | Pass | Total | Rate |",
        "|---|---|---|---|",
    ]
    for qtype, stats in metrics.per_type.items():
        lines.append(
            f"| {qtype} | {int(stats['pass'])} | {int(stats['total'])} | {stats['rate']:.2%} |"
        )
    lines.extend(["", "## Worst Misses (up to 15)"])
    if not metrics.misses:
        lines.append("None.")
    else:
        for miss in metrics.misses:
            lines.append(
                f"- `{miss['id']}` ({miss['type']}): expected `{miss['expected']}`, "
                f"got `{miss['got']}` (route={miss['route']}, score={miss['score']})"
                f" — {miss['question']}"
            )
    lines.append("")
    return "\n".join(lines)


def _append_test_run_log(
    thresholds_path: Path,
    variant: str,
    metrics: EvalMetrics,
) -> None:
    th_sha = hashlib.sha256(thresholds_path.read_bytes()).hexdigest()
    now_iso = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = (
        f"{now_iso} | git={_get_git_sha()} | thresholds_sha256={th_sha} | "
        f"variant={variant} | top1={metrics.top1_acc:.4f} | top3={metrics.top3_acc:.4f} | "
        f"oos_false={metrics.oos_false_answer:.4f}\n"
    )
    log_path = Path("docs/eval/test-runs.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(line)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for retrieval evaluation and dev-only tuning."""
    parser = argparse.ArgumentParser(description="Evaluate retrieval on golden splits.")
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--variant", choices=["lexical", "hybrid"], default="lexical")
    parser.add_argument("--fixtures", type=Path, default=None)
    parser.add_argument("--gate", action="store_true", help="Fail if split gates not met")
    parser.add_argument("--tune", action="store_true", help="Grid-search thresholds on dev only")
    parser.add_argument("--grounding-report", action="store_true")
    args = parser.parse_args(argv)

    if args.tune and args.split != "dev":
        print("ERROR: --tune refuses to run on --split test (R-06.5)", file=sys.stderr)
        return 1

    if args.grounding_report:
        passed, false_accepts = generate_grounding_report(
            Path("data/golden/composer_cases.jsonl"),
            Path("docs/eval/grounding.md"),
        )
        print(f"grounding_report: matched={passed}, false_accepts={false_accepts}")
        return 1 if false_accepts > 0 else 0

    faqs: list[dict[str, Any]] = json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8"))
    synonyms = load_synonyms(Path("data/synonyms.json"))
    split_path = Path(f"data/golden/{args.split}.jsonl")
    items = _load_jsonl(split_path)
    thresholds_path = Path("data/thresholds.json")

    if args.tune:
        thresholds, metrics, provenance = tune_thresholds(items, faqs, synonyms, split_path)
        payload = {
            "tau_direct": thresholds.tau_direct,
            "tau_sem": thresholds.tau_sem,
            "tau_suggest": thresholds.tau_suggest,
            "delta": thresholds.delta,
            "lambda_weight": thresholds.lambda_weight,
            "alpha": thresholds.alpha,
            "calibrated_on": "dev",
            "provenance": provenance,
        }
        thresholds_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    else:
        thresholds = load_thresholds(thresholds_path)
        fixtures_data = (
            json.loads(args.fixtures.read_text(encoding="utf-8"))
            if args.variant == "hybrid" and args.fixtures and args.fixtures.exists()
            else None
        )
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=thresholds.lambda_weight)
        metrics = evaluate_split(items, index, thresholds, fixtures=fixtures_data)

    report_path = (
        Path("docs/eval/final-test.md")
        if args.split == "test"
        else Path(f"docs/eval/stage-02-{args.split}.md")
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        render_eval_report(args.split, metrics, thresholds, variant=args.variant),
        encoding="utf-8",
        newline="\n",
    )
    if args.split == "test":
        _append_test_run_log(thresholds_path, args.variant, metrics)

    print(
        f"eval_retrieval ({args.split}, {args.variant}): top1={metrics.top1_acc:.2%}, "
        f"top3={metrics.top3_acc:.2%}, oos_false={metrics.oos_false_answer:.2%}"
    )

    top1_gate = _TEST_TOP1_GATE if args.split == "test" else _DEV_TOP1_GATE
    top3_gate = _TEST_TOP3_GATE if args.split == "test" else _DEV_TOP3_GATE
    oos_gate = _TEST_OOS_GATE if args.split == "test" else _DEV_OOS_GATE
    if args.gate and (
        metrics.top1_acc < top1_gate
        or metrics.top3_acc < top3_gate
        or metrics.oos_false_answer > oos_gate
    ):
        print("EVAL GATE FAILED", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
