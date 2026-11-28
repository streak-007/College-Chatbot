"""Chat endpoint (POST /api/chat) wiring lexical -> hybrid router -> semantic/composer/validator."""

from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from jcetbot.config import Settings
from jcetbot.core.grounding import validate_composer_output
from jcetbot.core.lexical import Candidate, LexicalIndex
from jcetbot.core.redact import redact_pii
from jcetbot.core.router import HybridDecision, Thresholds, decide_hybrid, is_compound
from jcetbot.core.semantic import semantic_search
from jcetbot.errors import AppError
from jcetbot.llm.base import EmbeddingProvider, NullProvider, TextComposer
from jcetbot.llm.budget import BudgetGuard
from jcetbot.llm.gemini import CircuitBreaker, GeminiError
from jcetbot.llm.prompts import SYSTEM_INSTRUCTION, build_composer_user_content
from jcetbot.security.ratelimit import SlidingWindowRateLimiter, extract_client_ip, hash_ip
from jcetbot.security.validation import validate_chat_request
from jcetbot.store.faq_repo import FaqRepository
from jcetbot.store.logs_repo import ChatLogEntry, LogsRepository
from jcetbot.store.snapshot import SnapshotError
from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient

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


def _maybe_semantic_scores(
    redacted_q: str,
    candidates: list[Candidate],
    thresholds: Thresholds,
    ip_digest: str,
) -> tuple[dict[str, float] | None, bool]:
    if candidates:
        top = candidates[0]
        second = candidates[1].score if len(candidates) > 1 else 0.0
        if top.score >= thresholds.tau_direct and (top.score - second) >= thresholds.delta:
            return None, False

    settings: Settings = current_app.config["SETTINGS"]
    if not settings.gemini_embeddings_enabled:
        return None, False

    breaker: CircuitBreaker | None = current_app.config.get("GEMINI_BREAKER")
    budget: BudgetGuard | None = current_app.config.get("BUDGET_GUARD")
    sb_client: SupabaseRestClient | None = current_app.config.get("SUPABASE_CLIENT")
    embedder: EmbeddingProvider = current_app.config.get("EMBEDDER", NullProvider())

    blocked = (
        (breaker is not None and breaker.state == "open")
        or budget is None
        or not budget.allowed("embedding", ip_digest)
        or sb_client is None
    )
    if blocked:
        return None, True

    try:
        vec = embedder.embed(redacted_q)
        if vec is None:
            return None, True
        return dict(semantic_search(vec, sb_client, k=5)), False  # type: ignore[arg-type]
    except (GeminiError, SupabaseError, TimeoutError):
        return None, True


def _try_compose(
    redacted_q: str,
    decision: HybridDecision,
    faq_by_slug: dict[str, dict[str, Any]],
    ip_digest: str,
) -> tuple[str, list[str]] | None:
    breaker: CircuitBreaker | None = current_app.config.get("GEMINI_BREAKER")
    budget: BudgetGuard | None = current_app.config.get("BUDGET_GUARD")
    composer: TextComposer = current_app.config.get("COMPOSER", NullProvider())

    if (
        (breaker is not None and breaker.state == "open")
        or budget is None
        or not budget.allowed("generation", ip_digest)
    ):
        return None

    top_faqs = [faq_by_slug[c.slug] for c in decision.suggestions if c.slug in faq_by_slug][:3]
    if not top_faqs:
        return None
    contexts = {str(f["slug"]): str(f["answer"]) for f in top_faqs}
    try:
        raw = composer.compose(
            SYSTEM_INSTRUCTION, build_composer_user_content(redacted_q, top_faqs)
        )
    except (GeminiError, TimeoutError):
        return None
    if raw is None:
        return None

    ok, _reasons = validate_composer_output(raw, contexts)
    if not ok:
        return None
    parsed = json.loads(raw)
    return str(parsed["answer"]), list(parsed["used_faq_ids"])


def _curated_from_slug(
    slug: str,
    faq_by_slug: dict[str, dict[str, Any]],
) -> tuple[str, list[str], list[dict[str, str]], str | None]:
    faq = faq_by_slug[slug]
    src_url = faq.get("source_url")
    sources = (
        [{"title": str(faq["question"]), "url": src_url}]
        if isinstance(src_url, str) and src_url.startswith("https://")
        else []
    )
    last_ver = str(faq["last_verified"]) if faq.get("last_verified") else None
    return str(faq["answer"]), [slug], sources, last_ver


def _resolve_response_fields(
    redacted_q: str,
    decision: HybridDecision,
    faq_by_slug: dict[str, dict[str, Any]],
    ip_digest: str,
    *,
    used_semantic: bool,
) -> tuple[
    str, str, list[str], list[dict[str, str]], list[str], str | None, str | None, bool, bool
]:
    if decision.route == "llm" and decision.top is not None:
        composed = _try_compose(redacted_q, decision, faq_by_slug, ip_digest)
        if composed is not None:
            ans, used_ids = composed
            first_faq = faq_by_slug[used_ids[0]]
            src_url = first_faq.get("source_url")
            sources = (
                [{"title": str(first_faq["question"]), "url": src_url}]
                if isinstance(src_url, str) and src_url.startswith("https://")
                else []
            )
            last_ver = str(first_faq["last_verified"]) if first_faq.get("last_verified") else None
            return "llm", ans, used_ids, sources, [], last_ver, used_ids[0], True, False
        curated_route = "semantic" if used_semantic else "lexical"
        ans, ids, srcs, lver = _curated_from_slug(decision.top.slug, faq_by_slug)
        return curated_route, ans, ids, srcs, [], lver, decision.top.slug, False, True

    if decision.route in ("lexical", "semantic") and decision.top is not None:
        ans, ids, srcs, lver = _curated_from_slug(decision.top.slug, faq_by_slug)
        return decision.route, ans, ids, srcs, [], lver, decision.top.slug, False, False

    if decision.route == "suggest":
        sugs = [
            str(faq_by_slug[c.slug]["question"])
            for c in decision.suggestions
            if c.slug in faq_by_slug
        ][:3]
        return "suggest", "", [], [], sugs, None, None, False, False

    return "fallback", FALLBACK_TEXT, [], [], [], None, None, False, False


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
    index, faq_by_slug, repo_degraded = _resolve_index()
    thresholds: Thresholds = current_app.config["THRESHOLDS"]

    candidates = index.query(redacted_q, k=5)
    sem_scores, sem_degraded = _maybe_semantic_scores(redacted_q, candidates, thresholds, ip_digest)
    compound = is_compound(redacted_q, candidates, thresholds.delta)
    decision = decide_hybrid(
        candidates,
        thresholds,
        semantic_scores=sem_scores,
        generation_allowed=settings.gemini_generation_enabled,
        compound=compound,
    )

    route, answer, faq_ids, sources, suggestions, last_verified, matched_slug, llm_used, llm_deg = (
        _resolve_response_fields(
            redacted_q,
            decision,
            faq_by_slug,
            ip_digest,
            used_semantic=(sem_scores is not None),
        )
    )
    degraded = repo_degraded or sem_degraded or llm_deg
    request_id = str(uuid.uuid4())
    confidence = round(decision.top.score, 4) if decision.top else 0.0
    latency_ms = round((time.perf_counter() - t0) * 1000.0)

    logs_repo: LogsRepository | None = current_app.config.get("LOGS_REPO")
    if logs_repo is not None:
        logs_repo.insert_chat_log(
            ChatLogEntry(
                request_id=request_id,
                session_id=payload.session_id,
                client_ip=client_ip,
                question=redacted_q,
                route=route,
                faq_slug=matched_slug,
                score=confidence,
                latency_ms=latency_ms,
                llm_used=llm_used,
                degraded=degraded,
            )
        )

    logger.info(
        "chat_handled",
        extra={
            "request_id": request_id,
            "route": route,
            "score": confidence,
            "llm_used": llm_used,
            "latency_ms": latency_ms,
            "degraded": degraded,
        },
    )
    return (
        jsonify(
            {
                "request_id": request_id,
                "answer": answer,
                "route": route,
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
