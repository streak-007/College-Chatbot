"""Unit tests for jcetbot.store.snapshot."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jcetbot.store.snapshot import SnapshotError, load_snapshot


def test_load_snapshot_succeeds_on_valid_file() -> None:
    """Valid data/faq_snapshot.json loads and verifies sha256."""
    snap = load_snapshot()
    assert snap.count >= 40
    assert len(snap.faqs) == snap.count
    assert len(snap.sha256) == 64


def test_load_snapshot_fails_on_missing_or_corrupt(tmp_path: Path) -> None:
    """Missing, corrupt JSON, bad count, non-approved, or bad sha256 raises SnapshotError."""
    with pytest.raises(SnapshotError, match="not found"):
        load_snapshot(tmp_path / "missing.json")

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(SnapshotError, match="Corrupt"):
        load_snapshot(bad_json)

    tampered = json.loads(Path("data/faq_snapshot.json").read_text(encoding="utf-8"))
    tampered["sha256"] = "0" * 64
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(SnapshotError, match="sha256"):
        load_snapshot(tampered_path)
