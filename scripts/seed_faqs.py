"""Idempotent upsert of data/faq_seed.json into Supabase public.faqs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402
from jcetbot.store.supabase_rest import SupabaseRestClient  # noqa: E402


def seed_faqs(
    seed_path: Path,
    client: SupabaseRestClient | None,
    *,
    dry_run: bool = False,
) -> int:
    """Upsert FAQs by slug; returns count processed (--dry-run performs zero writes)."""
    entries: list[dict[str, Any]] = json.loads(seed_path.read_text(encoding="utf-8"))
    if dry_run:
        return len(entries)
    if client is None:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SECRET_KEY are required when not --dry-run")
    client.upsert("faqs", entries, on_conflict="slug")
    return len(entries)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for seeding FAQs into Supabase."""
    parser = argparse.ArgumentParser(description="Seed FAQs into Supabase (idempotent upsert).")
    parser.add_argument("--dry-run", action="store_true", help="Validate and count without writing")
    parser.add_argument("--seed-file", type=Path, default=Path("data/faq_seed.json"))
    args = parser.parse_args(argv)

    client: SupabaseRestClient | None = None
    if not args.dry_run:
        settings = load_settings()
        if not settings.supabase_url or not settings.supabase_secret_key:
            print("ERROR: SUPABASE_URL and SUPABASE_SECRET_KEY must be set", file=sys.stderr)
            return 1
        client = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)

    try:
        count = seed_faqs(args.seed_file, client, dry_run=args.dry_run)
        mode = "dry-run" if args.dry_run else "upserted"
        print(f"seed_faqs ({mode}): {count} entries")
        return 0
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
