"""Supabase Auth admin authentication, token cache, and deny-by-default decorator."""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import wraps
from typing import Any

import httpx
from flask import current_app, g, request

from jcetbot.errors import AppError
from jcetbot.security.ratelimit import extract_client_ip, hash_ip
from jcetbot.store.counters import CountersRepository

logger = logging.getLogger(__name__)

_NON_BROWSER_UA = "jcet-faq-chatbot/1.0 httpx"
_MAX_TIMEOUT_S = 8.0
_MAX_CACHE_TTL_S = 60.0
_LOGIN_LIMIT = 5
_LOGIN_WINDOW_S = 900


@dataclass(frozen=True)
class AdminUser:
    """Verified admin identity attached to Flask `g.admin_user`."""

    user_id: str
    email: str
    role: str


@dataclass(frozen=True)
class _CachedToken:
    user: AdminUser
    expires_at: float


class AdminAuthService:
    """Server-side Supabase Auth password grant and bearer JWT verifier."""

    def __init__(
        self,
        supabase_url: str,
        publishable_key: str,
        *,
        cache_ttl_seconds: float = 60.0,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._base_url = supabase_url.rstrip("/")
        self._publishable_key = publishable_key
        self._cache_ttl = min(max(1.0, cache_ttl_seconds), _MAX_CACHE_TTL_S)
        self._timeout = _MAX_TIMEOUT_S
        self._clock = clock or time.monotonic
        self._cache: dict[str, _CachedToken] = {}
        self._client = (
            httpx.Client(
                base_url=self._base_url,
                timeout=self._timeout,
                transport=transport,
                headers={
                    "apikey": self._publishable_key,
                    "User-Agent": _NON_BROWSER_UA,
                    "Accept": "application/json",
                },
            )
            if self._base_url and self._publishable_key
            else None
        )

    def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None:
            self._client.close()

    def login(self, email: str, password: str) -> dict[str, Any]:
        """Authenticate admin via Supabase Auth password grant."""
        if self._client is None:
            raise AppError("unavailable", "Authentication service unavailable.", status_code=503)

        try:
            resp = self._client.post(
                "/auth/v1/token",
                params={"grant_type": "password"},
                json={"email": email, "password": password},
            )
        except httpx.HTTPError as exc:
            logger.warning("admin_login_transport_error", extra={"error_type": type(exc).__name__})
            raise AppError(
                "unavailable", "Authentication service unavailable.", status_code=503
            ) from exc

        if resp.status_code in {400, 401}:
            raise AppError("unauthorized", "invalid credentials", status_code=401)
        if resp.status_code >= 500:  # noqa: PLR2004
            raise AppError("unavailable", "Authentication service unavailable.", status_code=503)
        if resp.status_code != 200:  # noqa: PLR2004
            raise AppError("unauthorized", "invalid credentials", status_code=401)

        data = resp.json()
        user_obj = data.get("user") if isinstance(data, dict) else None
        admin_user = _extract_admin_user(user_obj)
        if admin_user is None:
            raise AppError("forbidden", "admin access required", status_code=403)

        access_token = str(data.get("access_token", ""))
        if not access_token:
            raise AppError("unauthorized", "invalid credentials", status_code=401)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": int(data.get("expires_in", 3600)),
            "email": admin_user.email,
        }

    def verify_token(self, token: str) -> AdminUser:
        """Verify bearer JWT via Supabase Auth get-user endpoint with <=60s hash cache."""
        if not token or len(token) > 4096:  # noqa: PLR2004
            raise AppError("unauthorized", "authentication required", status_code=401)

        token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = self._clock()
        cached = self._cache.get(token_digest)
        if cached is not None and cached.expires_at > now:
            return cached.user

        if self._client is None:
            raise AppError("unauthorized", "authentication required", status_code=401)

        try:
            resp = self._client.get(
                "/auth/v1/user",
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.HTTPError as exc:
            logger.warning("admin_verify_transport_error", extra={"error_type": type(exc).__name__})
            raise AppError("unauthorized", "authentication required", status_code=401) from exc

        if resp.status_code != 200:  # noqa: PLR2004
            self._cache.pop(token_digest, None)
            raise AppError("unauthorized", "authentication required", status_code=401)

        user_obj = resp.json()
        if not isinstance(user_obj, dict) or not user_obj.get("id"):
            raise AppError("unauthorized", "authentication required", status_code=401)

        admin_user = _extract_admin_user(user_obj)
        if admin_user is None:
            raise AppError("forbidden", "admin access required", status_code=403)

        self._cache[token_digest] = _CachedToken(
            user=admin_user,
            expires_at=now + self._cache_ttl,
        )
        return admin_user


def _extract_admin_user(user_obj: Any) -> AdminUser | None:
    if not isinstance(user_obj, dict):
        return None
    app_meta = user_obj.get("app_metadata")
    role = str(app_meta.get("role", "")) if isinstance(app_meta, dict) else ""
    if role != "admin":
        return None
    return AdminUser(
        user_id=str(user_obj.get("id", "")),
        email=str(user_obj.get("email", "")),
        role=role,
    )


def check_login_rate_limit(
    counters: CountersRepository | None,
    ip_hash_salt: str,
    *,
    now_epoch: float | None = None,
) -> bool:
    """Enforce 5 login attempts per 15 minutes per IP hash (fail closed)."""
    if counters is None:
        return False
    client_ip = extract_client_ip(request)
    digest = hash_ip(client_ip, ip_hash_salt)
    epoch = now_epoch if now_epoch is not None else time.time()
    bucket = int(epoch // _LOGIN_WINDOW_S)
    utc_day = datetime.fromtimestamp(epoch, tz=UTC).date()
    res = counters.incr_counter(f"admin_login:{digest}:{bucket}", utc_day, _LOGIN_LIMIT)
    return res.allowed


def admin_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Deny-by-default decorator enforcing Bearer admin JWT on /api/admin/* routes."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise AppError("unauthorized", "authentication required", status_code=401)
        token = auth_header[7:].strip()
        service: AdminAuthService | None = current_app.config.get("ADMIN_AUTH")
        if service is None:
            raise AppError("unauthorized", "authentication required", status_code=401)
        g.admin_user = service.verify_token(token)
        return fn(*args, **kwargs)

    wrapper._admin_required = True  # type: ignore[attr-defined]
    return wrapper
