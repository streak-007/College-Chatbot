"""Health check endpoint with cached (30s) database connectivity probe."""

from __future__ import annotations

import time
from typing import Any

from flask import Blueprint, Response, current_app, jsonify

from jcetbot.config import Settings
from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient

health_bp = Blueprint("health", __name__)
_HEALTH_CACHE_TTL_S = 30.0


def _probe_db() -> str:
    client: SupabaseRestClient | None = current_app.config.get("SUPABASE_CLIENT")
    if client is None:
        return "off"

    cache: dict[str, Any] = current_app.config.setdefault("HEALTH_DB_CACHE", {})
    now = time.monotonic()
    if cache.get("status") and (now - float(cache.get("checked_at", 0.0))) < _HEALTH_CACHE_TTL_S:
        return str(cache["status"])

    try:
        client.select("faqs", params={"select": "slug", "limit": "1"})
        status = "ok"
    except SupabaseError:
        status = "degraded"

    cache["status"] = status
    cache["checked_at"] = now
    return status


@health_bp.get("/api/health")
def get_health() -> Response:
    """Return service health status without exposing secrets or config values."""
    settings: Settings = current_app.config["SETTINGS"]
    return jsonify(
        {
            "status": "ok",
            "version": settings.version,
            "db": _probe_db(),
            "llm": "off",
        }
    )
