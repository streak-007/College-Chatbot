"""Daily cron endpoint (GET /api/cron/daily) for keep-alive and log purge."""

from __future__ import annotations

import hmac
import uuid

from flask import Blueprint, Response, current_app, jsonify, request

from jcetbot.config import Settings
from jcetbot.store.logs_repo import LogsRepository
from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient

cron_bp = Blueprint("cron", __name__)


def _is_authorized(auth_header: str, secret: str) -> bool:
    if not secret or not auth_header.startswith("Bearer "):
        return False
    token = auth_header[len("Bearer ") :]
    return hmac.compare_digest(token.encode("utf-8"), secret.encode("utf-8"))


@cron_bp.get("/api/cron/daily")
def run_daily_cron() -> tuple[Response, int]:
    """Verify CRON_SECRET Bearer token, keep Supabase alive, and purge old chat logs."""
    settings: Settings = current_app.config["SETTINGS"]
    auth_header = request.headers.get("Authorization", "")
    if not _is_authorized(auth_header, settings.cron_secret):
        return (
            jsonify(
                {
                    "error": {"code": "unauthorized", "message": "Unauthorized"},
                    "request_id": str(uuid.uuid4()),
                }
            ),
            401,
        )

    client: SupabaseRestClient | None = current_app.config.get("SUPABASE_CLIENT")
    logs_repo: LogsRepository | None = current_app.config.get("LOGS_REPO")

    kb_count = 0
    if client is not None:
        try:
            rows = client.select("faqs", params={"select": "slug", "status": "eq.approved"})
            kb_count = len(rows)
        except SupabaseError:
            kb_count = 0

    purged = logs_repo.purge(settings.log_retention_days) if logs_repo is not None else 0
    return jsonify({"purged": purged, "kb_count": kb_count}), 200
