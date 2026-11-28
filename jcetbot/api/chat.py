"""Chat endpoint (POST /api/chat) using FaqRepository -> redact -> lexical -> decide_lexical."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from jcetbot.config import Settings
from jcetbot.core.lexical import LexicalIndex
from jcetbot.core.redact import redact_pii
from jcetbot.core.router import Decision, Thresholds, decide_lexical
from jcetbot.errors import AppError
from jcetbot.security.ratelimit import SlidingWindowRateLimiter, extract_client_ip, hash_ip
from jcetbot.security.validation import validate_chat_request
from jcetbot.store.faq_repo import FaqRepository
from jcetbot.store.logs_repo import ChatLogEntry, LogsRepository
from jcetbot.store.snapshot import SnapshotError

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


def _resolve_index() -> tuple[LexicalIndex, dict[str, dict[str, Any]], bool]:
    faq_repo: FaqRepository | None = current_app.config.get("FAQ_REPO")
    synonyms: dict[str, tuple[str, ...]] = current_app.config.get("SYNONYMS", {})
    thresholds: Thresholds | None = current_app.config.get("THRESHOLDS")
    if faq_repo is None or thresholds is None:
        raise AppError(
            "unavailable",
            "Knowledge base is temporarily unavailable. " + FALLBACK_TEXT,
            status_code=503,
        )

    try:
        loaded = faq_repo.load_approved()
    except SnapshotError as exc:
        raise AppError(
            "unavailable",
            "Knowledge base is temporarily unavailable. " + FALLBACK_TEXT,
            status_code=503,
        ) from exc

    cached_faqs = current_app.config.get("_INDEXED_FAQS")
    cached_index: LexicalIndex | None = current_app.config.get("LEXICAL_INDEX")
    if cached_index is None or cached_faqs is not loaded.faqs:
        try:
            cached_index = LexicalIndex.build(
                loaded.faqs,
                synonyms=synonyms,
                lambda_weight=thresholds.lambda_weight,
            )
        except ValueError as exc:
            raise AppError(
                "unavailable",
                "Knowledge base is temporarily unavailable. " + FALLBACK_TEXT,
                status_code=503,
            ) from exc
        current_app.config["_INDEXED_FAQS"] = loaded.faqs
        current_app.config["LEXICAL_INDEX"] = cached_index
        current_app.config["FAQ_BY_SLUG"] = {str(f["slug"]): f for f in loaded.faqs}

    return cached_index, current_app.config["FAQ_BY_SLUG"], loaded.degraded


def _build_chat_answer(
    decision: Decision,
    faq_by_slug: dict[str, dict[str, Any]],
) -> tuple[str, list[str], list[dict[str, str]], list[str], str | None, str | None]:
    if decision.route == "lexical" and decision.top is not None:
        faq = faq_by_slug[decision.top.slug]
        slug = str(faq["slug"])
        src_url = faq.get("source_url")
        sources = (
            [{"title": str(faq["question"]), "url": src_url}]
            if isinstance(src_url, str) and src_url.startswith("https://")
            else []
        )
        last_ver = str(faq["last_verified"]) if faq.get("last_verified") else None
        return str(faq["answer"]), [slug], sources, [], last_ver, slug
    if decision.route == "suggest":
        sugs = [str(faq_by_slug[c.slug]["question"]) for c in decision.suggestions]
        return "", [], [], sugs, None, None
    return FALLBACK_TEXT, [], [], [], None, None


@chat_bp.post("/api/chat")
def post_chat() -> tuple[Response, int]:
    """Answer a student FAQ question from the approved knowledge base."""
    t0 = time.perf_counter()
    settings: Settings = current_app.config["SETTINGS"]
    limiter: SlidingWindowRateLimiter = current_app.config["RATE_LIMITER"]

    client_ip = extract_client_ip(request)
    allowed, retry_after = limiter.check(hash_ip(client_ip, settings.ip_hash_salt))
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
    index, faq_by_slug, degraded = _resolve_index()
    thresholds: Thresholds = current_app.config["THRESHOLDS"]

    decision = decide_lexical(index.query(redacted_q, k=5), thresholds)
    request_id = str(uuid.uuid4())
    confidence = round(decision.top.score, 4) if decision.top else 0.0
    answer, faq_ids, sources, suggestions, last_verified, matched_slug = _build_chat_answer(
        decision, faq_by_slug
    )

    latency_ms = round((time.perf_counter() - t0) * 1000.0)
    logs_repo: LogsRepository | None = current_app.config.get("LOGS_REPO")
    if logs_repo is not None:
        logs_repo.insert_chat_log(
            ChatLogEntry(
                request_id=request_id,
                session_id=payload.session_id,
                client_ip=client_ip,
                question=redacted_q,
                route=decision.route,
                faq_slug=matched_slug,
                score=confidence,
                latency_ms=latency_ms,
                degraded=degraded,
            )
        )

    logger.info(
        "chat_handled",
        extra={
            "request_id": request_id,
            "route": decision.route,
            "latency_ms": latency_ms,
            "degraded": degraded,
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
                "degraded": degraded,
                "disclaimer": DISCLAIMER_TEXT,
            }
        ),
        200,
    )
