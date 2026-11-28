"""Unit tests for scripts.current_stage (S0-10)."""

from __future__ import annotations

import pytest

from scripts.current_stage import parse_current_stage


def test_parse_current_stage_extracts_number() -> None:
    """S0-10: Parses current stage integer from PROGRESS.md text."""
    sample = "# Progress\n- **Current Stage:** `0` (Governance)\n"
    assert parse_current_stage(sample) == 0


def test_parse_current_stage_raises_on_missing_marker() -> None:
    """Raises ValueError if Current Stage marker is absent."""
    with pytest.raises(ValueError, match="Current Stage"):
        parse_current_stage("# Progress\nNothing here\n")
