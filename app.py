"""Flask application factory and Vercel WSGI entrypoint."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, Response, send_from_directory

from jcetbot.api.chat import chat_bp
from jcetbot.api.feedback import feedback_bp
from jcetbot.api.health import health_bp
from jcetbot.api.suggestions import suggestions_bp
from jcetbot.config import Settings, load_settings
from jcetbot.core.lexical import LexicalIndex
from jcetbot.core.normalize import load_synonyms
from jcetbot.core.router import load_thresholds
from jcetbot.errors import register_error_handlers
from jcetbot.logging_setup import configure_logging
from jcetbot.security.headers import register_security_headers
from jcetbot.security.ratelimit import SlidingWindowRateLimiter
from jcetbot.store.snapshot import SnapshotError, load_snapshot

_PUBLIC_DIR = Path(__file__).resolve().parent / "public"


def create_app(
    settings: Settings | None = None,
    *,
    snapshot_path: Path | None = None,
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

    try:
        snapshot = load_snapshot(snapshot_path)
        synonyms = load_synonyms()
        thresholds = load_thresholds()
        index = LexicalIndex.build(
            snapshot.faqs,
            synonyms=synonyms,
            lambda_weight=thresholds.lambda_weight,
        )
        faq_by_slug: dict[str, dict[str, Any]] = {str(f["slug"]): f for f in snapshot.faqs}
        flask_app.config["LEXICAL_INDEX"] = index
        flask_app.config["FAQ_BY_SLUG"] = faq_by_slug
        flask_app.config["THRESHOLDS"] = thresholds
    except SnapshotError:
        flask_app.config["LEXICAL_INDEX"] = None
        flask_app.config["FAQ_BY_SLUG"] = {}
        flask_app.config["THRESHOLDS"] = None

    register_security_headers(flask_app)
    register_error_handlers(flask_app)
    flask_app.register_blueprint(health_bp)
    flask_app.register_blueprint(chat_bp)
    flask_app.register_blueprint(suggestions_bp)
    flask_app.register_blueprint(feedback_bp)

    if resolved.app_env == "local":

        @flask_app.get("/")
        def serve_local_index() -> Response:
            return send_from_directory(_PUBLIC_DIR, "index.html")

        @flask_app.get("/<path:filename>")
        def serve_local_static(filename: str) -> Response:
            return send_from_directory(_PUBLIC_DIR, filename)

    return flask_app


app = create_app()
