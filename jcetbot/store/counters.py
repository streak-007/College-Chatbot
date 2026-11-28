"""Fail-closed daily/window quota counter wrapper using Supabase incr_counter RPC."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date

from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CounterResult:
    """Result of an atomic counter increment check."""

    allowed: bool
    degraded: bool


class CountersRepository:
    """Calls public.incr_counter RPC; fails closed (allowed=False) on any error."""

    def __init__(self, client: SupabaseRestClient | None) -> None:
        self._client = client

    def incr_counter(self, key: str, window: date, limit: int) -> CounterResult:
        """Increment counter atomically; returns allowed=False on limit or error."""
        if self._client is None:
            return CounterResult(allowed=False, degraded=True)
        try:
            res = self._client.rpc(
                "incr_counter",
                {"p_key": key, "p_window": window.isoformat(), "p_limit": limit},
            )
            return CounterResult(allowed=bool(res), degraded=False)
        except SupabaseError as exc:
            logger.warning("counter_rpc_failed", extra={"error_type": type(exc).__name__})
            return CounterResult(allowed=False, degraded=True)
