"""Typed application exceptions and safe JSON error handlers."""

from __future__ import annotations

import logging
import uuid

from flask import Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base application error mapped to a safe JSON response."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _error_response(code: str, message: str, status_code: int) -> tuple[Response, int]:
    request_id = str(uuid.uuid4())
    return (
        jsonify({"error": {"code": code, "message": message}, "request_id": request_id}),
        status_code,
    )


def register_error_handlers(app: Flask) -> None:
    """Register global error handlers that never leak stack traces."""

    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError) -> tuple[Response, int]:
        return _error_response(exc.code, exc.message, exc.status_code)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException) -> tuple[Response, int]:
        status = exc.code or 500
        code_map = {
            400: "invalid_input",
            404: "not_found",
            405: "method_not_allowed",
            413: "payload_too_large",
            415: "unsupported_media_type",
            429: "rate_limited",
            503: "unavailable",
        }
        code = code_map.get(status, "server_error")
        message = exc.description or "Request failed."
        return _error_response(code, message, status)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return _error_response(
            "server_error",
            "An internal error occurred. Please try again or contact the college office.",
            500,
        )
