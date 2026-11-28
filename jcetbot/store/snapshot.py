"""Load and verify the bundled approved-only FAQ snapshot."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class SnapshotError(RuntimeError):
    """Raised when the FAQ snapshot is missing, malformed, or fails checksum verification."""


@dataclass(frozen=True)
class SnapshotData:
    """Verified FAQ snapshot payload."""

    generated_at: str
    count: int
    sha256: str
    faqs: tuple[dict[str, Any], ...]


def load_snapshot(path: Path | None = None) -> SnapshotData:
    """Load data/faq_snapshot.json and verify count and sha256 integrity."""
    target = path or Path("data/faq_snapshot.json")
    if not target.exists():
        raise SnapshotError(f"Snapshot file not found: {target}")

    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SnapshotError(f"Corrupt snapshot JSON: {exc}") from exc

    if not isinstance(raw, dict) or not isinstance(raw.get("faqs"), list):
        raise SnapshotError("Snapshot payload missing 'faqs' list")

    faqs: list[dict[str, Any]] = raw["faqs"]
    approved = [f for f in faqs if isinstance(f, dict) and f.get("status") == "approved"]
    if len(approved) != len(faqs):
        raise SnapshotError("Snapshot contains non-approved FAQ entries")

    expected_count = raw.get("count")
    if expected_count != len(approved):
        raise SnapshotError(
            f"Snapshot count mismatch: expected {expected_count}, got {len(approved)}"
        )

    canonical = json.dumps(approved, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    actual_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    expected_sha = str(raw.get("sha256", ""))
    if actual_sha != expected_sha:
        raise SnapshotError("Snapshot sha256 verification failed")

    return SnapshotData(
        generated_at=str(raw.get("generated_at", "")),
        count=len(approved),
        sha256=actual_sha,
        faqs=tuple(approved),
    )
