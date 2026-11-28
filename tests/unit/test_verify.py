"""Unit tests for scripts.verify (S0-09)."""

from __future__ import annotations

import pytest

from scripts import verify


def test_verify_exits_nonzero_when_step_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S0-09: verify.py exits non-zero when a stubbed step fails."""

    def _fake_build_steps(*args: object, **kwargs: object) -> list[verify.StepResult]:
        return [
            verify.StepResult("ruff_check", "PASS", 0.1),
            verify.StepResult("pytest", "FAIL", 0.2, "1 failed"),
        ]

    monkeypatch.setattr(verify, "build_steps", _fake_build_steps)
    exit_code = verify.main(["--stage", "0", "--fast"])
    assert exit_code != 0


def test_verify_exits_zero_when_all_pass_or_skip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """verify.py exits 0 when steps only PASS or SKIP."""

    def _fake_build_steps(*args: object, **kwargs: object) -> list[verify.StepResult]:
        return [
            verify.StepResult("ruff_check", "PASS", 0.1),
            verify.StepResult("validate_kb", "SKIP", 0.0, "Stage < 1"),
        ]

    monkeypatch.setattr(verify, "build_steps", _fake_build_steps)
    assert verify.main(["--stage", "0"]) == 0
