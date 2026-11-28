"""Health check endpoint."""

from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify

from jcetbot.config import Settings

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def get_health() -> Response:
    """Return service health status without exposing secrets or config values."""
    settings: Settings = current_app.config["SETTINGS"]
    return jsonify(
        {
            "status": "ok",
            "version": settings.version,
            "db": "off",
            "llm": "off",
        }
    )
