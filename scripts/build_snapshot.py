"""Build data/faq_snapshot.json from approved entries in data/faq_seed.json or Supabase."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402
from jcetbot.store.supabase_rest import SupabaseRestClient  # noqa: E402


def build_snapshot(
    seed_path: Path | None = None,
    output_path: Path | None = None,
    *,
    entries_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate an approved-only FAQ snapshot with sha256, generated_at, and count."""
    dst = output_path or Path("data/faq_snapshot.json")
    if entries_override is not None:
        entries = entries_override
    else:
        src = seed_path or Path("data/faq_seed.json")
        entries = json.loads(src.read_text(encoding="utf-8"))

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


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for snapshot generation."""
    parser = argparse.ArgumentParser(description="Build approved-only FAQ snapshot.")
    parser.add_argument("--from-db", action="store_true", help="Fetch approved FAQs from Supabase")
    args = parser.parse_args(argv)

    entries_override: list[dict[str, Any]] | None = None
    if args.from_db:
        settings = load_settings()
        if not settings.supabase_url or not settings.supabase_secret_key:
            print("ERROR: SUPABASE_URL and SUPABASE_SECRET_KEY must be set", file=sys.stderr)
            return 1
        client = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)
        try:
            entries_override = client.select(
                "faqs",
                params={"select": "*", "status": "eq.approved", "order": "slug.asc"},
            )
        finally:
            client.close()

    payload = build_snapshot(entries_override=entries_override)
    print(
        f"build_snapshot: wrote {payload['count']} approved FAQs "
        f"(sha256={payload['sha256'][:12]}...)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
