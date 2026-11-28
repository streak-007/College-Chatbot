"""Export all FAQs from Supabase to a git-ignored backups/ JSON file."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402
from jcetbot.store.supabase_rest import SupabaseRestClient  # noqa: E402


def export_kb(client: SupabaseRestClient, output_dir: Path | None = None) -> Path:
    """Fetch all FAQs from Supabase and write timestamped JSON backup."""
    rows = client.select("faqs", params={"select": "*", "order": "slug.asc"})
    target_dir = output_dir or Path("backups")
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = target_dir / f"kb-export-{stamp}.json"
    out_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


def main() -> int:
    """CLI entrypoint for KB export."""
    settings = load_settings()
    if not settings.supabase_url or not settings.supabase_secret_key:
        print("ERROR: SUPABASE_URL and SUPABASE_SECRET_KEY must be set", file=sys.stderr)
        return 1
    client = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)
    try:
        out_path = export_kb(client)
        print(f"export_kb: wrote {out_path.as_posix()}")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
