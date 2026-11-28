"""Unit tests for jcetbot.errors."""

from __future__ import annotations

from app import create_app
from jcetbot.config import Settings
from jcetbot.errors import AppError


def test_app_error_and_unexpected_error_never_leak_tracebacks() -> None:
    """Typed AppError and unhandled exceptions return safe JSON without stack traces."""
    app = create_app(Settings(app_env="test"))

    @app.get("/_test_app_error")
    def _raise_app_error() -> str:
        raise AppError("invalid_input", "Bad input", status_code=400)

    @app.get("/_test_unexpected")
    def _raise_unexpected() -> str:
        raise RuntimeError("sensitive internal detail")

    client = app.test_client()

    r1 = client.get("/_test_app_error")
    assert r1.status_code == 400
    assert r1.get_json()["error"]["code"] == "invalid_input"

    r2 = client.get("/_test_unexpected")
    assert r2.status_code == 500
    body = r2.get_json()
    assert body["error"]["code"] == "server_error"
    assert "sensitive internal detail" not in str(body)
    assert "Traceback" not in str(body)
