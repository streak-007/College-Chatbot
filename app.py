"""Flask application factory and Vercel WSGI entrypoint."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, send_from_directory

from jcetbot.api.admin import admin_bp
from jcetbot.api.chat import chat_bp
from jcetbot.api.cron import cron_bp
from jcetbot.api.feedback import feedback_bp
from jcetbot.api.health import health_bp
from jcetbot.api.suggestions import suggestions_bp
from jcetbot.config import Settings, load_settings
from jcetbot.core.normalize import load_synonyms
from jcetbot.core.router import load_thresholds
from jcetbot.errors import register_error_handlers
from jcetbot.llm.base import EmbeddingProvider, NullProvider, TextComposer
from jcetbot.llm.budget import BudgetGuard
from jcetbot.llm.gemini import CircuitBreaker, GeminiAdapter, GeminiConfig
from jcetbot.logging_setup import configure_logging
from jcetbot.security.auth import AdminAuthService
from jcetbot.security.headers import register_security_headers
from jcetbot.security.ratelimit import SlidingWindowRateLimiter
from jcetbot.store.counters import CountersRepository
from jcetbot.store.faq_repo import FaqRepository
from jcetbot.store.logs_repo import LogsRepository
from jcetbot.store.supabase_rest import SupabaseRestClient

_PUBLIC_DIR = Path(__file__).resolve().parent / "public"


def _register_local_static(flask_app: Flask) -> None:
    @flask_app.get("/")
    def serve_local_index() -> Response:
        return send_from_directory(_PUBLIC_DIR, "index.html")

    @flask_app.get("/admin")
    @flask_app.get("/admin/")
    def serve_local_admin() -> Response:
        return send_from_directory(_PUBLIC_DIR, "admin/index.html")

    @flask_app.get("/<path:filename>")
    def serve_local_static(filename: str) -> Response:
        return send_from_directory(_PUBLIC_DIR, filename)


def create_app(
    settings: Settings | None = None,
    *,
    snapshot_path: Path | None = None,
    supabase_client: SupabaseRestClient | None = None,
) -> Flask:
    """Create and configure the Flask application."""
    resolved = settings if settings is not None else load_settings()
    configure_logging(resolved.log_level)

    flask_app = Flask(__name__, static_folder=None)
    flask_app.config["SETTINGS"] = resolved
    flask_app.config["RATE_LIMITER"] = SlidingWindowRateLimiter(
        limit=resolved.rate_limit_per_min,
        window_seconds=60.0,
    )

    client = supabase_client
    if client is None and resolved.supabase_url and resolved.supabase_secret_key:
        client = SupabaseRestClient(resolved.supabase_url, resolved.supabase_secret_key)

    counters = CountersRepository(client)
    breaker = CircuitBreaker(
        failure_threshold=resolved.gemini_breaker_failures,
        reset_seconds=float(resolved.gemini_breaker_seconds),
    )

    embedder: EmbeddingProvider = NullProvider()
    composer: TextComposer = NullProvider()
    if resolved.gemini_embeddings_enabled or resolved.gemini_generation_enabled:
        adapter = GeminiAdapter(
            GeminiConfig(
                api_key=resolved.gemini_api_key,
                embedding_model=resolved.gemini_embedding_model,
                embedding_dim=resolved.gemini_embedding_dim,
                generation_models=resolved.gemini_generation_models,
                timeout_seconds=float(resolved.gemini_timeout_seconds),
            ),
            breaker=breaker,
        )
        if resolved.gemini_embeddings_enabled:
            embedder = adapter
        if resolved.gemini_generation_enabled:
            composer = adapter

    flask_app.config["SUPABASE_CLIENT"] = client
    flask_app.config["FAQ_REPO"] = FaqRepository(
        client,
        ttl_seconds=resolved.kb_cache_ttl_seconds,
        snapshot_path=snapshot_path,
    )
    flask_app.config["LOGS_REPO"] = LogsRepository(client, ip_hash_salt=resolved.ip_hash_salt)
    flask_app.config["COUNTERS_REPO"] = counters
    flask_app.config["GEMINI_BREAKER"] = breaker
    flask_app.config["BUDGET_GUARD"] = BudgetGuard(
        counters,
        per_ip_daily=resolved.gemini_per_ip_daily,
        global_daily=resolved.gemini_daily_budget,
    )
    flask_app.config["EMBEDDER"] = embedder
    flask_app.config["COMPOSER"] = composer
    flask_app.config["SYNONYMS"] = load_synonyms()
    flask_app.config["THRESHOLDS"] = load_thresholds(Path(resolved.thresholds_file))
    flask_app.config["ADMIN_AUTH"] = AdminAuthService(
        resolved.supabase_url,
        resolved.supabase_publishable_key,
    )

    register_security_headers(flask_app)
    register_error_handlers(flask_app)
    flask_app.register_blueprint(health_bp)
    flask_app.register_blueprint(chat_bp)
    flask_app.register_blueprint(suggestions_bp)
    flask_app.register_blueprint(feedback_bp)
    flask_app.register_blueprint(cron_bp)
    flask_app.register_blueprint(admin_bp)

    if resolved.app_env == "local":
        _register_local_static(flask_app)

    return flask_app


app = create_app()
