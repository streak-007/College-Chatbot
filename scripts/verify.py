"""Single verification gate for all stages of the JCET Hubballi FAQ Chatbot."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

_STAGE_EVAL = 2
_STAGE_E2E = 3
_STAGE_LIVE = 4
_STAGE_TEST_EVAL = 6

_REQUIRED_REPORT_HEADINGS = (
    "## 1. Summary",
    "## 2. Requirements covered",
    "## 3. Files added/changed",
    "## 4. Evidence",
    "## 5. Test and coverage results",
    "## 6. Rules self-audit",
    "## 7. Decisions (ADRs) and assumptions",
    "## 8. Defects found and fixed",
    "## 9. Known issues / UNVERIFIED items",
    "## 10. Human actions required next",
    "## 11. Handoff",
)


@dataclass(frozen=True)
class StepResult:
    """Result of a single verification gate step."""

    name: str
    status: str
    duration_s: float
    detail: str = ""


def _run_cmd(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode, combined


def _run_step(name: str, cmd: list[str], *, skip_reason: str | None = None) -> StepResult:
    if skip_reason is not None:
        return StepResult(name=name, status="SKIP", duration_s=0.0, detail=skip_reason)
    start = time.monotonic()
    code, output = _run_cmd(cmd)
    elapsed = time.monotonic() - start
    status = "PASS" if code == 0 else "FAIL"
    tail = "\n".join(output.splitlines()[-10:]) if output else ""
    return StepResult(name=name, status=status, duration_s=elapsed, detail=tail)


def _check_docs_gate(stage: int, root: Path) -> StepResult:
    start = time.monotonic()
    progress = root / "docs" / "PROGRESS.md"
    if not progress.exists():
        return StepResult("docs_gate", "FAIL", time.monotonic() - start, "Missing docs/PROGRESS.md")
    progress_text = progress.read_text(encoding="utf-8")
    if f"| {stage} |" not in progress_text:
        return StepResult(
            "docs_gate",
            "FAIL",
            time.monotonic() - start,
            f"docs/PROGRESS.md lacks a row for stage {stage}",
        )
    report = root / "docs" / "stage-reports" / f"stage-{stage:02d}.md"
    if not report.exists():
        return StepResult(
            "docs_gate",
            "FAIL",
            time.monotonic() - start,
            f"Missing {report.as_posix()}",
        )
    report_text = report.read_text(encoding="utf-8")
    missing = [h for h in _REQUIRED_REPORT_HEADINGS if h not in report_text]
    if missing:
        return StepResult(
            "docs_gate",
            "FAIL",
            time.monotonic() - start,
            f"Stage report missing headings: {', '.join(missing)}",
        )
    return StepResult("docs_gate", "PASS", time.monotonic() - start)


def build_steps(
    stage: int,
    *,
    fast: bool,
    e2e: bool,
    live: bool,
    root: Path | None = None,
) -> list[StepResult]:
    """Execute all verification steps for the given stage and return results."""
    repo_root = root or Path(".")
    py = sys.executable
    results: list[StepResult] = []

    results.append(_run_step("ruff_format", [py, "-m", "ruff", "format", "--check", "."]))
    results.append(_run_step("ruff_check", [py, "-m", "ruff", "check", "."]))
    results.append(_run_step("mypy_strict", [py, "-m", "mypy", "--strict", "jcetbot", "scripts"]))
    results.append(
        _run_step(
            "bandit",
            [py, "-m", "bandit", "-q", "-ll", "-r", "jcetbot"],
            skip_reason="--fast enabled" if fast else None,
        )
    )
    results.append(
        _run_step(
            "pip_audit",
            [py, "-m", "pip_audit", "-r", "requirements.txt"],
            skip_reason="--fast enabled" if fast else None,
        )
    )
    results.append(_run_step("check_rules", [py, "scripts/check_rules.py"]))
    results.append(_run_step("scan_secrets", [py, "scripts/scan_secrets.py"]))
    results.append(
        _run_step(
            "validate_kb",
            [py, "scripts/validate_kb.py"],
            skip_reason="Stage < 1" if stage < 1 else None,
        )
    )
    pytest_cmd = [py, "-m", "pytest"]
    if not fast:
        pytest_cmd.extend(
            ["-m", "not slow", "--cov=jcetbot", "--cov-report=term-missing", "--cov-fail-under=85"]
        )
    results.append(_run_step("pytest", pytest_cmd))
    results.append(
        _run_step(
            "pytest_perf",
            [py, "-m", "pytest", "-m", "slow"],
            skip_reason="--fast enabled" if fast else None,
        )
    )
    results.append(
        _run_step(
            "core_coverage",
            [
                py,
                "-m",
                "pytest",
                "-m",
                "not slow",
                "--cov=jcetbot/core",
                "--cov-report=term-missing",
                "--cov-fail-under=95",
            ],
            skip_reason=f"Stage < {_STAGE_EVAL} or --fast"
            if (stage < _STAGE_EVAL or fast)
            else None,
        )
    )
    results.append(
        _run_step(
            "security_coverage",
            [
                py,
                "-m",
                "pytest",
                "-m",
                "not slow",
                "--cov=jcetbot/security",
                "--cov-report=term-missing",
                "--cov-fail-under=95",
            ],
            skip_reason=f"Stage < {_STAGE_E2E} or --fast" if (stage < _STAGE_E2E or fast) else None,
        )
    )
    results.append(
        _run_step(
            "pytest_e2e",
            [py, "-m", "pytest", "-m", "e2e"],
            skip_reason=(
                f"requires --e2e and Stage >= {_STAGE_E2E}"
                if not (e2e and stage >= _STAGE_E2E)
                else None
            ),
        )
    )
    results.append(
        _run_step(
            "pytest_live",
            [py, "-m", "pytest", "-m", "live"],
            skip_reason=(
                f"requires --live and Stage >= {_STAGE_LIVE}"
                if not (live and stage >= _STAGE_LIVE)
                else None
            ),
        )
    )
    results.append(
        _run_step(
            "eval_retrieval",
            [py, "scripts/eval_retrieval.py", "--split", "dev", "--gate"],
            skip_reason=f"Stage < {_STAGE_EVAL} or --fast"
            if (stage < _STAGE_EVAL or fast)
            else None,
        )
    )
    results.append(
        _run_step(
            "eval_test_gate",
            [py, "scripts/eval_retrieval.py", "--split", "test", "--gate"],
            skip_reason=f"Stage < {_STAGE_TEST_EVAL} or --fast"
            if (stage < _STAGE_TEST_EVAL or fast)
            else None,
        )
    )
    results.append(
        _run_step(
            "trace_matrix",
            [py, "scripts/trace_matrix.py", "--check", "--stage", str(stage)],
            skip_reason="Stage < 1 or --fast" if (stage < 1 or fast) else None,
        )
    )
    if fast:
        results.append(StepResult("docs_gate", "SKIP", 0.0, "--fast enabled"))
    else:
        results.append(_check_docs_gate(stage, repo_root))
    results.append(
        _run_step(
            "check_docs",
            [py, "scripts/check_docs.py"],
            skip_reason="Stage < 10 or --fast" if (stage < 10 or fast) else None,  # noqa: PLR2004
        )
    )
    return results


def print_summary(results: list[StepResult]) -> None:
    """Print a formatted verification summary table."""
    print(f"{'STEP':<18} {'STATUS':<8} {'TIME(s)':>8}  DETAIL")
    print("-" * 72)
    for res in results:
        first_line = res.detail.splitlines()[0] if res.detail else ""
        print(f"{res.name:<18} {res.status:<8} {res.duration_s:>8.2f}  {first_line}")
        if res.status == "FAIL" and res.detail:
            for line in res.detail.splitlines():
                print(f"  | {line}")


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for the verification gate."""
    parser = argparse.ArgumentParser(description="Run JCET FAQ Chatbot verification gate.")
    parser.add_argument("--stage", type=int, required=True, help="Current stage number")
    parser.add_argument("--fast", action="store_true", help="Skip slow checks during iteration")
    parser.add_argument("--ci", action="store_true", help="Non-interactive full CI run")
    parser.add_argument("--e2e", action="store_true", help="Run Playwright e2e tests")
    parser.add_argument("--live", action="store_true", help="Run live network tests")
    args = parser.parse_args(argv)

    results = build_steps(args.stage, fast=args.fast, e2e=args.e2e, live=args.live)
    print_summary(results)
    has_failure = any(r.status == "FAIL" for r in results)
    return 1 if has_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
