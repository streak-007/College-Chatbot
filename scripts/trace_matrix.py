"""Generate and check requirement traceability matrix from @pytest.mark.req markers."""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

REQUIREMENT_STAGES: dict[str, tuple[int, ...]] = {
    "FR-01": (3,),
    "FR-02": (2, 3),
    "FR-03": (2, 6),
    "FR-04": (3,),
    "FR-05": (3,),
    "FR-06": (4,),
    "FR-07": (5, 6),
    "FR-08": (6,),
    "FR-09": (7,),
    "FR-10": (1, 4),
    "FR-11": (0, 4),
    "FR-12": (4, 9),
    "FR-13": (2, 4, 5),
    "FR-14": (3,),
    "NFR-01": (8, 9),
    "NFR-02": (6, 9),
    "NFR-03": (3, 7, 8),
    "NFR-04": (4, 8),
    "NFR-05": (6,),
    "NFR-06": (3, 8),
    "NFR-07": (5, 9),
    "NFR-08": (0,),
    "NFR-09": (8,),
    "NFR-10": (10,),
}


def _extract_req_ids(decorator: ast.expr) -> list[str]:
    if not isinstance(decorator, ast.Call):
        return []
    func = decorator.func
    is_req = (
        isinstance(func, ast.Attribute)
        and func.attr == "req"
        and isinstance(func.value, ast.Attribute)
        and func.value.attr == "mark"
    )
    if not is_req:
        return []
    ids: list[str] = []
    for arg in decorator.args:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            ids.append(arg.value)
    return ids


def collect_req_tests(tests_dir: Path) -> dict[str, list[str]]:
    """Scan tests_dir for @pytest.mark.req(...) and return req_id -> test locations."""
    mapping: dict[str, list[str]] = {req_id: [] for req_id in REQUIREMENT_STAGES}
    if not tests_dir.exists():
        return mapping

    for py_file in sorted(tests_dir.rglob("test_*.py")):
        rel = py_file.as_posix()
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    for req_id in _extract_req_ids(dec):
                        mapping.setdefault(req_id, []).append(f"{rel}::{node.name}")
    return mapping


def check_coverage_for_stage(stage: int, mapping: dict[str, list[str]]) -> list[str]:
    """Return missing requirement IDs scheduled on or before stage."""
    missing: list[str] = []
    for req_id, stages in REQUIREMENT_STAGES.items():
        if min(stages) <= stage and not mapping.get(req_id):
            missing.append(req_id)
    return missing


def render_traceability_md(mapping: dict[str, list[str]]) -> str:
    """Render docs/traceability.md markdown table."""
    lines = [
        "# Requirement Traceability Matrix",
        "",
        "| Req ID | Target Stage(s) | Tagged Tests |",
        "|---|---|---|",
    ]
    for req_id, stages in REQUIREMENT_STAGES.items():
        stage_str = ", ".join("all" if s == 0 and req_id == "NFR-08" else str(s) for s in stages)
        tests = mapping.get(req_id, [])
        tests_str = "<br>".join(f"`{t}`" for t in tests) if tests else "_Pending_"
        lines.append(f"| {req_id} | {stage_str} | {tests_str} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for traceability generation and checking."""
    parser = argparse.ArgumentParser(description="Build and check requirement traceability.")
    parser.add_argument(
        "--check", action="store_true", help="Fail if completed stage reqs lack tests"
    )
    parser.add_argument("--stage", type=int, default=0, help="Stage number for --check")
    parser.add_argument("--all", action="store_true", help="Check all FR/NFR requirements")
    parser.add_argument("--write", action="store_true", help="Write docs/traceability.md")
    args = parser.parse_args(argv)

    mapping = collect_req_tests(Path("tests"))
    if args.write:
        Path("docs/traceability.md").write_text(
            render_traceability_md(mapping), encoding="utf-8", newline="\n"
        )
    if args.check:
        target_stage = 99 if args.all else args.stage
        missing = check_coverage_for_stage(target_stage, mapping)
        if missing:
            print(f"TRACEABILITY ERROR: missing tests for {missing}", file=sys.stderr)
            return 1
        label = "all" if args.all else f"stage {args.stage}"
        print(f"trace_matrix: PASS ({label})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
