"""Embed approved KB FAQs (question + aliases only) and PATCH Supabase public.faqs."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402
from jcetbot.llm.base import EmbeddingProvider  # noqa: E402
from jcetbot.llm.budget import BudgetGuard  # noqa: E402
from jcetbot.llm.gemini import GeminiAdapter, GeminiConfig  # noqa: E402
from jcetbot.store.counters import CountersRepository  # noqa: E402
from jcetbot.store.supabase_rest import SupabaseRestClient  # noqa: E402


def build_faq_embed_text(faq: dict[str, Any]) -> str:
    """Build KB-only text for embedding (question + aliases, never user data)."""
    aliases = " ".join(str(a) for a in faq.get("aliases", []))
    return f"{faq.get('question', '')} {aliases}".strip()


def embed_faqs(
    faqs: list[dict[str, Any]],
    *,
    embedder: EmbeddingProvider,
    model_name: str,
    client: SupabaseRestClient | None = None,
    budget: BudgetGuard | None = None,
) -> tuple[int, int]:
    """Embed approved FAQs skipping unchanged ones; returns (embedded_count, skipped_count)."""
    embedded = 0
    skipped = 0
    now_iso = datetime.now(tz=UTC).isoformat()

    for faq in faqs:
        if faq.get("status") != "approved":
            skipped += 1
            continue
        if faq.get("embedding") is not None and faq.get("embedding_model") == model_name:
            skipped += 1
            continue
        if budget is not None and not budget.allowed("embedding", "kb-embed-script"):
            break

        vec = embedder.embed(build_faq_embed_text(faq))
        if vec is None:
            skipped += 1
            continue
        if client is not None:
            client.patch(
                "faqs",
                {
                    "embedding": vec,
                    "embedding_model": model_name,
                    "embedding_updated_at": now_iso,
                },
                params={"slug": f"eq.{faq['slug']}"},
            )
        embedded += 1

    return embedded, skipped


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for embedding approved FAQs."""
    parser = argparse.ArgumentParser(description="Embed approved FAQs into Supabase pgvector.")
    parser.add_argument("--dry-run", action="store_true", help="Count without calling Gemini/DB")
    args = parser.parse_args(argv)

    settings = load_settings()
    if not settings.supabase_url or not settings.supabase_secret_key:
        print("ERROR: SUPABASE_URL and SUPABASE_SECRET_KEY are required", file=sys.stderr)
        return 1
    if not settings.gemini_api_key or not settings.gemini_embedding_model:
        print("ERROR: GEMINI_API_KEY and GEMINI_EMBEDDING_MODEL are required", file=sys.stderr)
        return 1

    sb = SupabaseRestClient(settings.supabase_url, settings.supabase_secret_key)
    try:
        rows = sb.select(
            "faqs", params={"select": "*", "status": "eq.approved", "order": "slug.asc"}
        )
        if args.dry_run:
            pending = sum(
                1
                for f in rows
                if f.get("status") == "approved"
                and not (
                    f.get("embedding") is not None
                    and f.get("embedding_model") == settings.gemini_embedding_model
                )
            )
            print(f"embed_faqs: pending={pending}, dry_run=True")
            return 0

        adapter = GeminiAdapter(
            GeminiConfig(
                api_key=settings.gemini_api_key,
                embedding_model=settings.gemini_embedding_model,
                embedding_dim=settings.gemini_embedding_dim,
                timeout_seconds=settings.gemini_timeout_seconds,
            )
        )
        budget = BudgetGuard(
            CountersRepository(sb),
            per_ip_daily=settings.gemini_daily_budget,
            global_daily=settings.gemini_daily_budget,
        )
        emb, skp = embed_faqs(
            rows,
            embedder=adapter,
            client=sb,
            model_name=settings.gemini_embedding_model,
            budget=budget,
        )
        print(f"embed_faqs: embedded={emb}, skipped={skp}, dry_run=False")
        return 0
    finally:
        sb.close()


if __name__ == "__main__":
    raise SystemExit(main())
