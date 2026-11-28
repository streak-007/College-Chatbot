"""Unit tests for scripts.check_docs (S10-01..S10-04)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import check_docs


@pytest.mark.req("NFR-10")
def test_s10_01_no_broken_relative_links() -> None:
    """S10-01: README.md and docs/**/*.md contain no broken relative links."""
    assert check_docs.find_broken_links(Path(".")) == []


@pytest.mark.req("NFR-10")
def test_s10_02_required_docs_exist() -> None:
    """S10-02: All required Stage 10 submission documents exist."""
    assert check_docs.find_missing_docs(Path(".")) == []


@pytest.mark.req("NFR-10")
def test_s10_03_report_metrics_trace_to_eval_or_test_report() -> None:
    """S10-03: Every percentage in 07-results-discussion.md traces to docs/eval or test-report."""
    assert check_docs.find_untraced_report_metrics(Path(".")) == []


@pytest.mark.req("NFR-10")
def test_s10_04_placeholders_listed_for_human_h9() -> None:
    """S10-04: Human placeholders (H-9) are clearly marked and discoverable."""
    placeholders = check_docs.list_placeholders(Path("."))
    assert len(placeholders) >= 5
