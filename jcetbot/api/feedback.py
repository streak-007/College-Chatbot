"""Feedback endpoint (POST /api/feedback); validates and returns 202 (DB persistence in Stage 4)."""

from __future__ import annotations

import logging

from flask import Blueprint, Response, jsonify, request

from jcetbot.core.redact import redact_pii
from jcetbot.security.validation import validate_feedback_request

logger = logging.getLogger(__name__)
feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.post("/api/feedback")
def post_feedback() -> tuple[Response, int]:
    """Validate thumbs-up/down feedback (persisted to Supabase starting in Stage 4)."""
    fb = validate_feedback_request(request)
    if fb.comment:
        redact_pii(fb.comment)
    logger.info(
        "feedback_accepted",
        extra={"request_id": fb.request_id, "rating": fb.rating},
    )
    return jsonify({"status": "accepted", "request_id": fb.request_id}), 202
