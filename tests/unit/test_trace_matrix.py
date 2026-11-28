"""Unit tests for scripts.trace_matrix (S1-08)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.trace_matrix import check_coverage_for_stage, collect_req_tests, render_traceability_md


@pytest.mark.req("NFR-08")
def test_trace_matrix_passes_and_fails_on_fixtures(tmp_path: Path) -> None:
    """S1-08: trace_matrix --check passes when stage reqs are covered and fails when missing."""
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        'import pytest\n\n@pytest.mark.req("FR-11")\n'
        '@pytest.mark.req("NFR-08")\n'
        "def test_ok():\n    assert True\n",
        encoding="utf-8",
    )
    mapping = collect_req_tests(tmp_path)
    assert check_coverage_for_stage(0, mapping) == []
    assert "FR-10" in check_coverage_for_stage(1, mapping)

    rendered = render_traceability_md(mapping)
    assert "FR-11" in rendered
    assert "test_ok" in rendered
