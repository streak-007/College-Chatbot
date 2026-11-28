"""Structured JSON logging setup that strips sensitive request/secret fields."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

FORBIDDEN_LOG_KEYS = frozenset(
    {
        "headers",
        "body",
        "request_body",
        "authorization",
        "apikey",
        "cookie",
        "secret",
        "password",
        "token",
        "gemini_api_key",
        "supabase_secret_key",
        "cron_secret",
    }
)

_STANDARD_RECORD_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON without forbidden keys."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key in _STANDARD_RECORD_ATTRS or key in {"message", "asctime"}:
                continue
            if key.lower() in FORBIDDEN_LOG_KEYS:
                continue
            payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with the JSON formatter."""
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root.handlers.clear()
    root.addHandler(handler)
