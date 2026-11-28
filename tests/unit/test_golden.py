"""Unit tests for golden evaluation datasets and frozen test checksum (S1-07)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _load_jsonl(path: Path) -> list[dict[str, object]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def test_test_sha256_matches_and_splits_disjoint() -> None:
    """S1-07: test.sha256 matches test.jsonl and dev/test share no questions."""
    dev_path = Path("data/golden/dev.jsonl")
    test_path = Path("data/golden/test.jsonl")
    adv_path = Path("data/golden/adversarial.jsonl")
    sha_path = Path("data/golden/test.sha256")

    actual_sha = hashlib.sha256(test_path.read_bytes()).hexdigest()
    assert sha_path.read_text(encoding="utf-8").strip() == actual_sha

    dev_items = _load_jsonl(dev_path)
    test_items = _load_jsonl(test_path)
    adv_items = _load_jsonl(adv_path)

    assert len(dev_items) >= 60
    assert len(test_items) >= 30
    assert len(adv_items) >= 15

    dev_qs = {str(item["question"]).strip().lower() for item in dev_items}
    test_qs = {str(item["question"]).strip().lower() for item in test_items}
    assert dev_qs.isdisjoint(test_qs)
