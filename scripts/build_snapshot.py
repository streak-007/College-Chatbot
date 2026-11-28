"""Build data/faq_snapshot.json from approved entries in data/faq_seed.json."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_snapshot(
    seed_path: Path | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Generate an approved-only FAQ snapshot with sha256, generated_at, and count."""
    src = seed_path or Path("data/faq_seed.json")
    dst = output_path or Path("data/faq_snapshot.json")

    entries: list[dict[str, Any]] = json.loads(src.read_text(encoding="utf-8"))
    approved = [e for e in entries if e.get("status") == "approved"]
    canonical = json.dumps(approved, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "count": len(approved),
        "sha256": digest,
        "faqs": approved,
    }
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    """CLI entrypoint for snapshot generation."""
    payload = build_snapshot()
    print(
        f"build_snapshot: wrote {payload['count']} approved FAQs "
        f"(sha256={payload['sha256'][:12]}...)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
