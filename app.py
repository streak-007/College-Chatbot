"""Flask application factory and Vercel WSGI entrypoint."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, send_from_directory

from jcetbot.api.health import health_bp
from jcetbot.config import Settings, load_settings
from jcetbot.errors import register_error_handlers
from jcetbot.logging_setup import configure_logging
from jcetbot.security.headers import register_security_headers

_PUBLIC_DIR = Path(__file__).resolve().parent / "public"


def create_app(settings: Settings | None = None) -> Flask:
    """Create and configure the Flask application."""
    resolved = settings if settings is not None else load_settings()
    configure_logging(resolved.log_level)

    flask_app = Flask(__name__, static_folder=None)
    flask_app.config["SETTINGS"] = resolved

    register_security_headers(flask_app)
    register_error_handlers(flask_app)
    flask_app.register_blueprint(health_bp)

    if resolved.app_env == "local":

        @flask_app.get("/")
        def serve_local_index() -> Response:
            return send_from_directory(_PUBLIC_DIR, "index.html")

    return flask_app


app = create_app()
