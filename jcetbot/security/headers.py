"""HTTP security headers applied to every Flask response."""

from __future__ import annotations

from flask import Flask, Response

SECURITY_HEADERS: dict[str, str] = {
    "Content-Security-Policy": (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "X-Frame-Options": "DENY",
}


def apply_security_headers(response: Response) -> Response:
    """Attach standard security headers to a response."""
    for header, value in SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    return response


def register_security_headers(app: Flask) -> None:
    """Register an after_request hook to enforce security headers on all responses."""

    @app.after_request
    def _set_headers(response: Response) -> Response:
        return apply_security_headers(response)
