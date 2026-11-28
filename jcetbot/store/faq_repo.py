"""FAQ repository with TTL cache and automatic fallback to cache -> bundled snapshot."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jcetbot.store.snapshot import load_snapshot
from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FaqLoadResult:
    """Result of loading approved FAQs."""

    faqs: tuple[dict[str, Any], ...]
    source: str
    degraded: bool


class FaqRepository:
    """Loads approved FAQs from Supabase with TTL cache and snapshot fallback."""

    def __init__(
        self,
        client: SupabaseRestClient | None,
        *,
        ttl_seconds: int = 300,
        snapshot_path: Path | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._client = client
        self._ttl = ttl_seconds
        self._snapshot_path = snapshot_path
        self._clock = clock or time.monotonic
        self._cached_faqs: tuple[dict[str, Any], ...] | None = None
        self._cached_at: float = 0.0

    def invalidate(self) -> None:
        """Invalidate the in-memory FAQ cache."""
        self._cached_faqs = None
        self._cached_at = 0.0

    def load_approved(self) -> FaqLoadResult:
        """Return approved FAQs from cache, DB, or snapshot fallback."""
        now = self._clock()
        if self._cached_faqs is not None and (now - self._cached_at) < self._ttl:
            return FaqLoadResult(faqs=self._cached_faqs, source="cache", degraded=False)

        if self._client is not None:
            try:
                rows = self._client.select(
                    "faqs",
                    params={"select": "*", "status": "eq.approved", "order": "slug.asc"},
                )
                approved = tuple(r for r in rows if r.get("status") == "approved")
                self._cached_faqs = approved
                self._cached_at = now
                return FaqLoadResult(faqs=approved, source="db", degraded=False)
            except SupabaseError as exc:
                logger.warning("faq_repo_db_failed", extra={"error_type": type(exc).__name__})
                if self._cached_faqs is not None:
                    return FaqLoadResult(faqs=self._cached_faqs, source="cache", degraded=True)

        snap = load_snapshot(self._snapshot_path)
        return FaqLoadResult(
            faqs=snap.faqs,
            source="snapshot",
            degraded=self._client is not None,
        )
