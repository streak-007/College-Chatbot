"""Feedback endpoint (POST /api/feedback) with PII redaction and Supabase persistence."""

from __future__ import annotations

import logging

from flask import Blueprint, Response, current_app, jsonify, request

from jcetbot.core.redact import redact_pii
from jcetbot.security.validation import validate_feedback_request
from jcetbot.store.logs_repo import LogsRepository

logger = logging.getLogger(__name__)
feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.post("/api/feedback")
def post_feedback() -> tuple[Response, int]:
    """Validate thumbs-up/down feedback and persist to Supabase when configured."""
    fb = validate_feedback_request(request)
    redacted_comment = redact_pii(fb.comment)[0] if fb.comment else None
    logs_repo: LogsRepository | None = current_app.config.get("LOGS_REPO")
    persisted = (
        logs_repo.insert_feedback(
            chat_log_id=fb.request_id,
            rating=fb.rating,
            comment=redacted_comment,
        )
        if logs_repo is not None
        else False
    )
    logger.info(
        "feedback_accepted",
        extra={"request_id": fb.request_id, "rating": fb.rating, "persisted": persisted},
    )
    return jsonify({"status": "accepted", "request_id": fb.request_id}), 202
