"""Unit tests for scripts.eval_retrieval (S2-10)."""

from __future__ import annotations

import pytest

from scripts import eval_retrieval


def test_tune_refuses_test_split(capsys: pytest.CaptureFixture[str]) -> None:
    """S2-10: --tune must refuse to run with --split test (R-06.5)."""
    code = eval_retrieval.main(["--split", "test", "--tune"])
    assert code != 0
    captured = capsys.readouterr()
    assert "refuses" in captured.err.lower()
