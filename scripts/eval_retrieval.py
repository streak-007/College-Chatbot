"""Evaluate lexical retrieval against golden splits and tune thresholds on dev."""

from __future__ import annotations

import argparse
import hashlib
import json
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

from jcetbot.core.lexical import LexicalIndex  # noqa: E402
from jcetbot.core.normalize import load_synonyms  # noqa: E402
from jcetbot.core.router import Thresholds, decide_lexical, load_thresholds  # noqa: E402

_IN_SCOPE_TYPES = frozenset({"in_scope", "paraphrase", "typo", "abbreviation"})
_OOS_TYPES = frozenset({"oos_general"})
_DEV_TOP1_GATE = 0.80
_DEV_TOP3_GATE = 0.92
_DEV_OOS_GATE = 0.10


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


def evaluate_split(
    items: list[dict[str, Any]],
    index: LexicalIndex,
    thresholds: Thresholds,
) -> EvalMetrics:
    """Run retrieval evaluation on items using index and thresholds."""
    in_scope_hits1 = 0
    in_scope_hits3 = 0
    in_scope_total = 0
    oos_total = 0
    oos_false = 0
    latencies: list[float] = []
    type_counts: dict[str, list[int]] = {}
    misses: list[dict[str, Any]] = []

    for item in items:
        q = str(item["question"])
        qtype = str(item["type"])
        expected_slug = item.get("expected_slug")

        t0 = time.perf_counter()
        cands = index.query(q, k=5)
        decision = decide_lexical(cands, thresholds)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        type_counts.setdefault(qtype, [0, 0])
        type_counts[qtype][0] += 1

        if qtype in _IN_SCOPE_TYPES and isinstance(expected_slug, str):
            in_scope_total += 1
            top1_slug = cands[0].slug if cands else None
            top3_slugs = [c.slug for c in cands[:3]]
            if top1_slug == expected_slug:
                in_scope_hits1 += 1
                type_counts[qtype][1] += 1
            else:
                misses.append(
                    {
                        "id": item["id"],
                        "type": qtype,
                        "expected": expected_slug,
                        "got": top1_slug,
                        "route": decision.route,
                        "score": round(cands[0].score, 4) if cands else 0.0,
                        "question": q,
                    }
                )
            if expected_slug in top3_slugs:
                in_scope_hits3 += 1
        elif qtype in _OOS_TYPES:
            oos_total += 1
            if decision.route == "lexical":
                oos_false += 1
                misses.append(
                    {
                        "id": item["id"],
                        "type": qtype,
                        "expected": "fallback/suggest",
                        "got": cands[0].slug if cands else None,
                        "route": decision.route,
                        "score": round(cands[0].score, 4) if cands else 0.0,
                        "question": q,
                    }
                )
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

    best_score = -1.0
    best_th = Thresholds(0.28, 0.15, 0.04, 0.6)
    best_metrics: EvalMetrics | None = None

    for lam in lambdas:
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=lam)
        for td in tau_directs:
            for ts in tau_suggests:
                if ts >= td:
                    continue
                for d in deltas:
                    th = Thresholds(tau_direct=td, tau_suggest=ts, delta=d, lambda_weight=lam)
                    m = evaluate_split(dev_items, index, th)
                    if m.oos_false_answer > _DEV_OOS_GATE:
                        continue
                    obj = m.top1_acc + 0.5 * m.top3_acc - m.oos_false_answer
                    if obj > best_score:
                        best_score = obj
                        best_th = th
                        best_metrics = m

    if best_metrics is None:
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=best_th.lambda_weight)
        best_metrics = evaluate_split(dev_items, index, best_th)

    git_sha = "unknown"
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        )
        git_sha = res.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        pass

    provenance = {
        "date": datetime.now(tz=UTC).strftime("%Y-%m-%d"),
        "split": "dev",
        "golden_sha256": hashlib.sha256(dev_path.read_bytes()).hexdigest(),
        "git_sha": git_sha,
        "grid": {
            "lambda_weight": lambdas,
            "tau_direct": tau_directs,
            "tau_suggest": tau_suggests,
            "delta": deltas,
        },
    }
    return best_th, best_metrics, provenance


def render_eval_report(split: str, metrics: EvalMetrics, thresholds: Thresholds) -> str:
    """Render markdown evaluation report."""
    lines = [
        f"# Stage 02 Retrieval Evaluation (`{split}` split)",
        "",
        "## Summary",
        "| Metric | Value | Gate |",
        "|---|---|---|",
        f"| In-scope Top-1 | {metrics.top1_acc:.2%} ({metrics.in_scope_total} items) | >= 80.00% |",
        f"| In-scope Top-3 | {metrics.top3_acc:.2%} ({metrics.in_scope_total} items) | >= 92.00% |",
        f"| OOS false-answer | {metrics.oos_false_answer:.2%} ({metrics.oos_total} items)"
        " | <= 10.00% |",
        f"| Query p95 latency | {metrics.p95_latency_ms:.2f} ms | — |",
        "",
        f"Thresholds: `lambda={thresholds.lambda_weight}`, `tau_direct={thresholds.tau_direct}`, "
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


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for retrieval evaluation and dev-only tuning."""
    parser = argparse.ArgumentParser(description="Evaluate lexical retrieval on golden splits.")
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--gate", action="store_true", help="Fail if stage 2 dev gates not met")
    parser.add_argument("--tune", action="store_true", help="Grid-search thresholds on dev only")
    args = parser.parse_args(argv)

    if args.tune and args.split != "dev":
        print("ERROR: --tune refuses to run on --split test (R-06.5)", file=sys.stderr)
        return 1

    faqs: list[dict[str, Any]] = json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8"))
    synonyms = load_synonyms(Path("data/synonyms.json"))
    split_path = Path(f"data/golden/{args.split}.jsonl")
    items = _load_jsonl(split_path)

    if args.tune:
        thresholds, metrics, provenance = tune_thresholds(items, faqs, synonyms, split_path)
        payload = {
            "tau_direct": thresholds.tau_direct,
            "tau_suggest": thresholds.tau_suggest,
            "delta": thresholds.delta,
            "lambda_weight": thresholds.lambda_weight,
            "provenance": provenance,
        }
        Path("data/thresholds.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    else:
        thresholds = load_thresholds(Path("data/thresholds.json"))
        index = LexicalIndex.build(faqs, synonyms=synonyms, lambda_weight=thresholds.lambda_weight)
        metrics = evaluate_split(items, index, thresholds)

    report_path = Path(f"docs/eval/stage-02-{args.split}.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        render_eval_report(args.split, metrics, thresholds), encoding="utf-8", newline="\n"
    )
    print(
        f"eval_retrieval ({args.split}): top1={metrics.top1_acc:.2%}, "
        f"top3={metrics.top3_acc:.2%}, oos_false={metrics.oos_false_answer:.2%}"
    )

    if args.gate and (
        metrics.top1_acc < _DEV_TOP1_GATE
        or metrics.top3_acc < _DEV_TOP3_GATE
        or metrics.oos_false_answer > _DEV_OOS_GATE
    ):
        print("EVAL GATE FAILED", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
