"""Fail-closed daily budget guard for Gemini embedding and generation calls."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from jcetbot.store.counters import CountersRepository

BudgetKind = Literal["embedding", "generation"]


class BudgetGuard:
    """Enforces per-IP and global daily caps using Stage-4 CountersRepository."""

    def __init__(
        self,
        counters: CountersRepository,
        *,
        per_ip_daily: int = 10,
        global_daily: int = 150,
    ) -> None:
        self._counters = counters
        self._per_ip_daily = per_ip_daily
        self._global_daily = global_daily

    def allowed(
        self,
        kind: BudgetKind,
        ip_hash: str,
        *,
        now: datetime | None = None,
    ) -> bool:
        """Return True iff both global and per-IP daily budgets allow the call (fails closed)."""
        if self._per_ip_daily <= 0 or self._global_daily <= 0 or not ip_hash:
            return False

        utc_day = (now or datetime.now(tz=UTC)).date()
        ip_res = self._counters.incr_counter(
            f"gemini:ip:{kind}:{ip_hash}",
            utc_day,
            self._per_ip_daily,
        )
        if not ip_res.allowed:
            return False

        global_res = self._counters.incr_counter(
            f"gemini:global:{kind}",
            utc_day,
            self._global_daily,
        )
        return global_res.allowed
