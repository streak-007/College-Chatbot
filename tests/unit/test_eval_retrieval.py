"""Unit tests for scripts.eval_retrieval (S2-10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import eval_retrieval


def test_tune_refuses_test_split(capsys: pytest.CaptureFixture[str]) -> None:
    """S2-10 / S6-09: --tune must refuse to run with --split test (R-06.5)."""
    code = eval_retrieval.main(["--split", "test", "--tune"])
    assert code != 0
    captured = capsys.readouterr()
    assert "refuses" in captured.err.lower()


@pytest.mark.req("NFR-05")
def test_thresholds_json_has_provenance() -> None:
    """S6-09: data/thresholds.json records calibration provenance."""
    data = json.loads(Path("data/thresholds.json").read_text(encoding="utf-8"))
    for key in ("tau_direct", "tau_suggest", "delta", "lambda_weight", "calibrated_on"):
        assert key in data
    assert data["calibrated_on"] == "dev"
