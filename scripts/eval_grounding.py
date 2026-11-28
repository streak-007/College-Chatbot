"""Grounding validator evaluation report helper (Stage 6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jcetbot.core.grounding import validate_composer_output


def generate_grounding_report(cases_path: Path, out_path: Path) -> tuple[int, int]:
    """Evaluate grounding validator on composer_cases.jsonl and write docs/eval/grounding.md."""
    cases: list[dict[str, Any]] = [
        json.loads(line)
        for line in cases_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    passed = 0
    false_accepts = 0
    rows: list[str] = []
    for case in cases:
        ok, reasons = validate_composer_output(str(case["raw_json"]), dict(case["contexts"]))
        expected = bool(case["expected_ok"])
        if ok == expected:
            passed += 1
        if not expected and ok:
            false_accepts += 1
        rows.append(f"| `{case['id']}` | {expected} | {ok} | {'; '.join(reasons) or '—'} |")

    lines = [
        "# Grounding Validator Effectiveness Report",
        "",
        f"- **Cases:** {len(cases)} · **Matched expected:** {passed}/{len(cases)} "
        f"· **Grounding violations accepted:** {false_accepts}",
        "",
        "| Case ID | Expected OK | Actual OK | Reasons |",
        "|---|---|---|---|",
        *rows,
        "",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return passed, false_accepts
