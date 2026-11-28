"""Unit tests for scripts.smoke."""

from __future__ import annotations

import pytest

from scripts import smoke


def test_smoke_passes_with_valid_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    """smoke.py returns no failures when /api/health and / return valid responses."""
    headers = {k.lower(): "val" for k in smoke.REQUIRED_HEADERS}

    def _fake_fetch(url: str) -> tuple[int, dict[str, str], str]:
        if url.endswith("/api/health"):
            return 200, headers, '{"status":"ok","version":"dev","db":"off","llm":"off"}'
        return 200, headers, "<html></html>"

    monkeypatch.setattr(smoke, "_fetch", _fake_fetch)
    assert smoke.run_smoke("http://127.0.0.1:5000") == []


def test_smoke_flags_missing_header_and_bad_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """smoke.py reports missing security headers and non-200 status."""

    def _fake_fetch(url: str) -> tuple[int, dict[str, str], str]:
        return 500, {}, "{}"

    monkeypatch.setattr(smoke, "_fetch", _fake_fetch)
    failures = smoke.run_smoke("http://127.0.0.1:5000")
    assert len(failures) >= 2
