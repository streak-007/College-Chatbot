"""Chat logs and feedback persistence with PII redaction and salted-HMAC IP hashing."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from jcetbot.core.redact import redact_pii
from jcetbot.security.ratelimit import hash_ip
from jcetbot.store.supabase_rest import BadRequestError, SupabaseError, SupabaseRestClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatLogEntry:
    """Parameters for inserting a redacted chat log record."""

    request_id: str
    session_id: str | None
    client_ip: str
    question: str
    route: str
    faq_slug: str | None
    score: float
    latency_ms: int
    llm_used: bool = False
    degraded: bool = False


class LogsRepository:
    """Best-effort redacted chat logging, feedback persistence, and retention purge."""

    def __init__(
        self,
        client: SupabaseRestClient | None,
        *,
        ip_hash_salt: str = "",
    ) -> None:
        self._client = client
        self._salt = ip_hash_salt

    def insert_chat_log(self, entry: ChatLogEntry) -> bool:
        """Persist a redacted chat log entry; never raises on storage failure."""
        if self._client is None:
            return False
        redacted_q, _ = redact_pii(entry.question)
        row: dict[str, Any] = {
            "id": entry.request_id,
            "session_id": (entry.session_id or entry.request_id)[:64],
            "ip_hash": hash_ip(entry.client_ip, self._salt),
            "question_redacted": redacted_q[:300],
            "route": entry.route,
            "faq_slug": entry.faq_slug,
            "score": entry.score,
            "latency_ms": entry.latency_ms,
            "llm_used": entry.llm_used,
            "degraded": entry.degraded,
        }
        try:
            self._client.insert("chat_logs", row, prefer="return=minimal")
        except SupabaseError as exc:
            logger.warning("chat_log_insert_failed", extra={"error_type": type(exc).__name__})
            return False
        return True

    def insert_feedback(
        self,
        *,
        chat_log_id: str | None,
        rating: int,
        comment: str | None = None,
    ) -> bool:
        """Persist feedback with redacted comment; unknown chat_log_id falls back to null."""
        if self._client is None:
            return False
        redacted_comment = redact_pii(comment)[0][:300] if comment else None
        row: dict[str, Any] = {
            "chat_log_id": chat_log_id,
            "rating": rating,
            "comment_redacted": redacted_comment,
        }
        try:
            self._client.insert("feedback", row, prefer="return=minimal")
            return True
        except BadRequestError:
            if chat_log_id is not None:
                row["chat_log_id"] = None
                try:
                    self._client.insert("feedback", row, prefer="return=minimal")
                    return True
                except SupabaseError as exc2:
                    logger.warning(
                        "feedback_retry_failed", extra={"error_type": type(exc2).__name__}
                    )
                    return False
            return False
        except SupabaseError as exc:
            logger.warning("feedback_insert_failed", extra={"error_type": type(exc).__name__})
            return False

    def purge(self, retention_days: int, *, now: datetime | None = None) -> int:
        """Delete chat_logs older than retention_days and return deleted row count."""
        if self._client is None:
            return 0
        ref_now = now or datetime.now(tz=UTC)
        cutoff = (ref_now - timedelta(days=retention_days)).isoformat()
        deleted = self._client.delete("chat_logs", params={"created_at": f"lt.{cutoff}"})
        return len(deleted)
