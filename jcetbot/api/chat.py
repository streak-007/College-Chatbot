"""Chat endpoint (POST /api/chat) using redact -> lexical -> decide_lexical."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from jcetbot.config import Settings
from jcetbot.core.lexical import LexicalIndex
from jcetbot.core.redact import redact_pii
from jcetbot.core.router import Thresholds, decide_lexical
from jcetbot.errors import AppError
from jcetbot.security.ratelimit import SlidingWindowRateLimiter, extract_client_ip, hash_ip
from jcetbot.security.validation import validate_chat_request

logger = logging.getLogger(__name__)
chat_bp = Blueprint("chat", __name__)

DISCLAIMER_TEXT = (
    "This assistant answers common questions using information published by JCET Hubballi. "
    "It may be incomplete or out of date. Please confirm important details with the college office."
)
FALLBACK_TEXT = (
    "I could not find a confident answer to that. Please contact the college office: "
    "phone 0836-2002117, email contactus@jcethbl.edu.in "
    "(Monday to Friday, 9:00 AM to 5:00 PM)."
)


@chat_bp.post("/api/chat")
def post_chat() -> tuple[Response, int]:
    """Answer a student FAQ question from the approved knowledge base."""
    t0 = time.perf_counter()
    settings: Settings = current_app.config["SETTINGS"]
    limiter: SlidingWindowRateLimiter = current_app.config["RATE_LIMITER"]

    client_ip = extract_client_ip(request)
    ip_digest = hash_ip(client_ip, settings.ip_hash_salt)
    allowed, retry_after = limiter.check(ip_digest)
    if not allowed:
        resp = jsonify(
            {
                "error": {
                    "code": "rate_limited",
                    "message": "Too many requests. Please wait a moment and try again.",
                },
                "request_id": str(uuid.uuid4()),
            }
        )
        resp.headers["Retry-After"] = str(retry_after)
        return resp, 429

    payload = validate_chat_request(request)
    redacted_q, _ = redact_pii(payload.question)

    index: LexicalIndex | None = current_app.config.get("LEXICAL_INDEX")
    faq_by_slug: dict[str, dict[str, Any]] = current_app.config.get("FAQ_BY_SLUG", {})
    thresholds: Thresholds | None = current_app.config.get("THRESHOLDS")
    if index is None or thresholds is None:
        raise AppError(
            "unavailable",
            "Knowledge base is temporarily unavailable. " + FALLBACK_TEXT,
            status_code=503,
        )

    candidates = index.query(redacted_q, k=5)
    decision = decide_lexical(candidates, thresholds)
    request_id = str(uuid.uuid4())
    confidence = round(decision.top.score, 4) if decision.top else 0.0

    answer = ""
    faq_ids: list[str] = []
    sources: list[dict[str, str]] = []
    suggestions: list[str] = []
    last_verified: str | None = None

    if decision.route == "lexical" and decision.top is not None:
        faq = faq_by_slug[decision.top.slug]
        answer = str(faq["answer"])
        faq_ids = [str(faq["slug"])]
        src_url = faq.get("source_url")
        if isinstance(src_url, str) and src_url.startswith("https://"):
            sources = [{"title": str(faq["question"]), "url": src_url}]
        last_verified = str(faq["last_verified"]) if faq.get("last_verified") else None
    elif decision.route == "suggest":
        suggestions = [str(faq_by_slug[c.slug]["question"]) for c in decision.suggestions]
    else:
        answer = FALLBACK_TEXT

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    logger.info(
        "chat_handled",
        extra={
            "request_id": request_id,
            "route": decision.route,
            "latency_ms": latency_ms,
        },
    )
    return (
        jsonify(
            {
                "request_id": request_id,
                "answer": answer,
                "route": decision.route,
                "confidence": confidence,
                "faq_ids": faq_ids,
                "sources": sources,
                "suggestions": suggestions,
                "last_verified": last_verified,
                "degraded": False,
                "disclaimer": DISCLAIMER_TEXT,
            }
        ),
        200,
    )
