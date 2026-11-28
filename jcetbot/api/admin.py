"""Admin console API endpoints (/api/admin/*), all deny-by-default except /login."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from flask import Blueprint, Response, current_app, g, jsonify, request

from jcetbot.config import Settings
from jcetbot.core.kb_validation import load_facts_map, load_faq_schema, validate_faq_write
from jcetbot.core.lexical import LexicalIndex
from jcetbot.core.redact import redact_pii
from jcetbot.core.router import Thresholds, decide_hybrid, is_compound
from jcetbot.errors import AppError
from jcetbot.llm.base import EmbeddingProvider, NullProvider
from jcetbot.llm.budget import BudgetGuard
from jcetbot.security.auth import AdminAuthService, admin_required, check_login_rate_limit
from jcetbot.store.counters import CountersRepository
from jcetbot.store.faq_repo import FaqRepository
from jcetbot.store.supabase_rest import SupabaseRestClient

logger = logging.getLogger(__name__)
admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

_FALLBACK_PREVIEW = (
    "I could not find a confident answer to that. Please contact the college office: "
    "phone 0836-2002117, email contactus@jcethbl.edu.in "
    "(Monday to Friday, 9:00 AM to 5:00 PM)."
)


def _require_db() -> SupabaseRestClient:
    client: SupabaseRestClient | None = current_app.config.get("SUPABASE_CLIENT")
    if client is None:
        raise AppError("unavailable", "Database unavailable.", status_code=503)
    return client


def _get_schema_and_facts() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    schema = current_app.config.get("_FAQ_SCHEMA")
    facts_map = current_app.config.get("_FACTS_MAP")
    if schema is None:
        schema = load_faq_schema()
        current_app.config["_FAQ_SCHEMA"] = schema
    if facts_map is None:
        facts_map = load_facts_map()
        current_app.config["_FACTS_MAP"] = facts_map
    return schema, facts_map


def _write_audit(
    client: SupabaseRestClient,
    actor: str,
    action: str,
    target: str,
    detail: dict[str, Any],
) -> None:
    client.insert(
        "admin_audit",
        [{"actor": actor, "action": action, "target": target, "detail": detail}],
        prefer="return=minimal",
    )


def _invalidate_kb_cache() -> None:
    repo: FaqRepository | None = current_app.config.get("FAQ_REPO")
    if repo is not None:
        repo.invalidate()
    current_app.config.pop("LEXICAL_INDEX", None)
    current_app.config.pop("_INDEXED_FAQS", None)


@admin_bp.post("/login")
def admin_login() -> tuple[Response, int]:
    """Authenticate an admin user via Supabase Auth password grant."""
    settings: Settings = current_app.config["SETTINGS"]
    counters: CountersRepository | None = current_app.config.get("COUNTERS_REPO")
    if not check_login_rate_limit(counters, settings.ip_hash_salt):
        raise AppError(
            "rate_limited",
            "Too many login attempts. Please try again later.",
            status_code=429,
        )

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise AppError("invalid_input", "JSON object required.", status_code=400)
    email = body.get("email")
    password = body.get("password")
    if (
        not isinstance(email, str)
        or not isinstance(password, str)
        or not email.strip()
        or not password
        or len(email) > 254  # noqa: PLR2004
        or len(password) > 256  # noqa: PLR2004
    ):
        raise AppError("invalid_input", "Valid email and password are required.", status_code=400)

    service: AdminAuthService | None = current_app.config.get("ADMIN_AUTH")
    if service is None:
        raise AppError("unavailable", "Authentication service unavailable.", status_code=503)

    result = service.login(email.strip(), password)
    logger.info("admin_login_succeeded", extra={"actor": result["email"]})
    return jsonify(result), 200


@admin_bp.get("/faqs")
@admin_required
def list_faqs() -> tuple[Response, int]:
    """List FAQs with optional status and text search filters."""
    client = _require_db()
    params: dict[str, str] = {"select": "*", "order": "slug.asc"}
    status_filter = request.args.get("status", "").strip()
    if status_filter:
        params["status"] = f"eq.{status_filter}"
    rows = client.select("faqs", params=params)
    q = request.args.get("q", "").strip().lower()
    if q:
        rows = [
            r
            for r in rows
            if q in str(r.get("slug", "")).lower()
            or q in str(r.get("question", "")).lower()
            or q in str(r.get("answer", "")).lower()
        ]
    return jsonify({"faqs": rows, "count": len(rows)}), 200


@admin_bp.post("/faqs")
@admin_required
def create_faq() -> tuple[Response, int]:
    """Create a new FAQ entry after schema, provenance, and grounding validation."""
    client = _require_db()
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise AppError("invalid_input", "JSON object required.", status_code=400)

    schema, facts_map = _get_schema_and_facts()
    errors = validate_faq_write(body, schema=schema, facts_map=facts_map)
    if errors:
        raise AppError("validation_error", "; ".join(errors), status_code=422)

    actor = g.admin_user.email or g.admin_user.user_id
    row = dict(body)
    row["updated_by"] = actor
    inserted = client.insert("faqs", [row], prefer="return=representation")
    _invalidate_kb_cache()
    _write_audit(
        client,
        actor,
        "create_faq",
        str(row["slug"]),
        {"status": row["status"]},
    )
    return jsonify({"faq": inserted[0] if inserted else row}), 201


@admin_bp.get("/faqs/<slug>")
@admin_required
def get_faq(slug: str) -> tuple[Response, int]:
    """Fetch a single FAQ by slug."""
    client = _require_db()
    rows = client.select("faqs", params={"select": "*", "slug": f"eq.{slug}"})
    if not rows:
        raise AppError("not_found", "FAQ not found.", status_code=404)
    return jsonify({"faq": rows[0]}), 200


@admin_bp.put("/faqs/<slug>")
@admin_required
def update_faq(slug: str) -> tuple[Response, int]:
    """Update an FAQ entry after schema, transition, provenance, and grounding checks."""
    client = _require_db()
    existing = client.select("faqs", params={"select": "*", "slug": f"eq.{slug}"})
    if not existing:
        raise AppError("not_found", "FAQ not found.", status_code=404)

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise AppError("invalid_input", "JSON object required.", status_code=400)
    if body.get("slug") != slug:
        raise AppError("validation_error", "Payload slug must match URL slug.", status_code=422)

    schema, facts_map = _get_schema_and_facts()
    old_status = str(existing[0].get("status", "draft"))
    errors = validate_faq_write(body, schema=schema, facts_map=facts_map, current_status=old_status)
    if errors:
        raise AppError("validation_error", "; ".join(errors), status_code=422)

    actor = g.admin_user.email or g.admin_user.user_id
    patch_data = dict(body)
    patch_data["updated_by"] = actor
    updated = client.patch("faqs", patch_data, params={"slug": f"eq.{slug}"})
    _invalidate_kb_cache()
    _write_audit(
        client,
        actor,
        "update_faq",
        slug,
        {"from": old_status, "to": patch_data["status"]},
    )
    return jsonify({"faq": updated[0] if updated else patch_data}), 200


@admin_bp.delete("/faqs/<slug>")
@admin_required
def archive_faq(slug: str) -> tuple[Response, int]:
    """Archive an FAQ (status='archived'); never hard-delete."""
    client = _require_db()
    existing = client.select("faqs", params={"select": "slug,status", "slug": f"eq.{slug}"})
    if not existing:
        raise AppError("not_found", "FAQ not found.", status_code=404)

    actor = g.admin_user.email or g.admin_user.user_id
    updated = client.patch(
        "faqs",
        {"status": "archived", "updated_by": actor},
        params={"slug": f"eq.{slug}"},
    )
    _invalidate_kb_cache()
    _write_audit(client, actor, "archive_faq", slug, {"status": "archived"})
    return jsonify({"faq": updated[0] if updated else {"slug": slug, "status": "archived"}}), 200


@admin_bp.get("/unanswered")
@admin_required
def list_unanswered() -> tuple[Response, int]:
    """Return top unanswered/fallback queries from unanswered_queries view."""
    client = _require_db()
    rows = client.select("unanswered_queries", params={"select": "*", "limit": "100"})
    return jsonify({"items": rows, "count": len(rows)}), 200


@admin_bp.get("/feedback")
@admin_required
def list_feedback() -> tuple[Response, int]:
    """Return recent user feedback entries."""
    client = _require_db()
    rows = client.select(
        "feedback",
        params={"select": "*", "order": "created_at.desc", "limit": "100"},
    )
    return jsonify({"items": rows, "count": len(rows)}), 200


@admin_bp.post("/reindex")
@admin_required
def reindex_faqs() -> tuple[Response, int]:
    """Re-embed approved FAQs when Gemini embeddings flag and budget allow; else 409."""
    settings: Settings = current_app.config["SETTINGS"]
    if not settings.gemini_embeddings_enabled:
        raise AppError(
            "conflict",
            "Embeddings are disabled (GEMINI_EMBEDDINGS_ENABLED=false).",
            status_code=409,
        )
    budget: BudgetGuard | None = current_app.config.get("BUDGET_GUARD")
    actor_key = f"admin:{g.admin_user.user_id}"
    if budget is None or not budget.allowed("embedding", actor_key):
        raise AppError("conflict", "Daily embedding budget exhausted.", status_code=409)

    client = _require_db()
    embedder: EmbeddingProvider = current_app.config.get("EMBEDDER", NullProvider())
    rows = client.select("faqs", params={"select": "*", "status": "eq.approved"})
    updated_count = 0
    now_iso = datetime.now(tz=UTC).isoformat()
    for faq in rows:
        text = f"{faq.get('question', '')} {' '.join(faq.get('aliases', []))}".strip()
        vec = embedder.embed(text)
        if vec is None:
            continue
        client.patch(
            "faqs",
            {
                "embedding": vec,
                "embedding_model": settings.gemini_embedding_model,
                "embedding_updated_at": now_iso,
            },
            params={"slug": f"eq.{faq['slug']}"},
        )
        updated_count += 1

    _invalidate_kb_cache()
    actor = g.admin_user.email or g.admin_user.user_id
    _write_audit(client, actor, "reindex", "faqs", {"updated": updated_count})
    return jsonify({"updated": updated_count}), 200


@admin_bp.get("/export")
@admin_required
def export_faqs() -> tuple[Response, int]:
    """Export all FAQs as JSON."""
    client = _require_db()
    rows = client.select("faqs", params={"select": "*", "order": "slug.asc"})
    return jsonify({"faqs": rows, "count": len(rows)}), 200


@admin_bp.get("/preview")
@admin_required
def preview_answer() -> tuple[Response, int]:
    """Preview how the bot would route a query without logging or calling LLM."""
    q = request.args.get("q", "").strip()
    if not q or len(q) > 300:  # noqa: PLR2004
        raise AppError("invalid_input", "Query q (1..300 chars) is required.", status_code=400)

    repo: FaqRepository | None = current_app.config.get("FAQ_REPO")
    thresholds: Thresholds | None = current_app.config.get("THRESHOLDS")
    if repo is None or thresholds is None:
        raise AppError("unavailable", "Knowledge base unavailable.", status_code=503)

    loaded = repo.load_approved()
    synonyms: dict[str, tuple[str, ...]] = current_app.config.get("SYNONYMS", {})
    index = LexicalIndex.build(
        loaded.faqs, synonyms=synonyms, lambda_weight=thresholds.lambda_weight
    )
    faq_by_slug = {str(f["slug"]): f for f in loaded.faqs}
    redacted_q, _ = redact_pii(q)
    cands = index.query(redacted_q, k=5)
    decision = decide_hybrid(
        cands,
        thresholds,
        semantic_scores=None,
        generation_allowed=False,
        compound=is_compound(redacted_q, cands, thresholds.delta),
    )

    suggestions = [
        faq_by_slug[c.slug]["question"] for c in decision.suggestions if c.slug in faq_by_slug
    ][:3]
    if decision.route == "lexical" and decision.top is not None:
        faq = faq_by_slug[decision.top.slug]
        answer = str(faq["answer"])
        faq_ids = [decision.top.slug]
    elif decision.route == "suggest":
        answer = "Did you mean one of these questions?"
        faq_ids = []
    else:
        answer = _FALLBACK_PREVIEW
        faq_ids = []

    return (
        jsonify(
            {
                "query": redacted_q,
                "route": decision.route,
                "confidence": round(decision.top.score, 4) if decision.top else 0.0,
                "answer": answer,
                "faq_ids": faq_ids,
                "suggestions": suggestions,
            }
        ),
        200,
    )
