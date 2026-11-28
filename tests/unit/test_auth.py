"""Unit tests for jcetbot.security.auth (S7-01, S7-03, S7-04)."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
import pytest
from flask import Flask

from jcetbot.errors import AppError, register_error_handlers
from jcetbot.security.auth import AdminAuthService, admin_required, check_login_rate_limit
from jcetbot.store.counters import CountersRepository
from jcetbot.store.supabase_rest import SupabaseRestClient


class _Clock:
    def __init__(self, now: float = 100.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class _FakeCounterSupabase(SupabaseRestClient):
    def __init__(self) -> None:
        super().__init__("https://example.supabase.co", "secret")
        self.counts: dict[str, int] = {}

    def rpc(self, fn_name: str, args: Any = None) -> Any:
        key = str((args or {}).get("p_key", ""))
        limit = int((args or {}).get("p_limit", 5))
        nxt = self.counts.get(key, 0) + 1
        if nxt > limit:
            return False
        self.counts[key] = nxt
        return True


def _auth_transport() -> tuple[httpx.MockTransport, dict[str, int]]:
    calls = {"token": 0, "user": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/token":
            calls["token"] += 1
            body = json.loads(request.content.decode("utf-8"))
            creds = {
                ("admin@jcet.edu", "StrongPass!1"): ("jwt-admin-secret", "u-admin", "admin"),
                ("user@jcet.edu", "UserPass!1"): ("jwt-user-secret", "u-user", "viewer"),
            }
            hit = creds.get((body.get("email"), body.get("password")))
            if hit is None:
                return httpx.Response(400, json={"error": "invalid_grant"})
            tok, uid, role = hit
            return httpx.Response(
                200,
                json={
                    "access_token": tok,
                    "expires_in": 3600,
                    "user": {"id": uid, "email": body["email"], "app_metadata": {"role": role}},
                },
            )

        if request.url.path == "/auth/v1/user":
            calls["user"] += 1
            tokens = {
                "Bearer jwt-admin-secret": ("u-admin", "admin@jcet.edu", "admin"),
                "Bearer jwt-user-secret": ("u-user", "user@jcet.edu", "viewer"),
            }
            hit = tokens.get(request.headers.get("Authorization", ""))
            if hit is None:
                return httpx.Response(401, json={"message": "invalid JWT"})
            uid, email, role = hit
            return httpx.Response(
                200, json={"id": uid, "email": email, "app_metadata": {"role": role}}
            )

        return httpx.Response(404)

    return httpx.MockTransport(handler), calls


@pytest.mark.req("FR-09")
@pytest.mark.req("NFR-03")
def test_auth_login_and_token_cache(caplog: pytest.LogCaptureFixture) -> None:
    """S7-01/S7-04: Login returns token, verifies admin, caches <=60s, never logs secrets."""
    transport, calls = _auth_transport()
    clock = _Clock(100.0)
    svc = AdminAuthService(
        "https://example.supabase.co",
        "pub-key",
        cache_ttl_seconds=60.0,
        transport=transport,
        clock=clock,
    )
    with caplog.at_level(logging.DEBUG):
        res = svc.login("admin@jcet.edu", "StrongPass!1")
        assert res["access_token"] == "jwt-admin-secret"
        u1 = svc.verify_token("jwt-admin-secret")
        u2 = svc.verify_token("jwt-admin-secret")
        assert u1 == u2
        assert calls["user"] == 1
        clock.now += 61.0
        svc.verify_token("jwt-admin-secret")
        assert calls["user"] == 2

    assert "StrongPass!1" not in caplog.text
    assert "jwt-admin-secret" not in caplog.text


@pytest.mark.req("NFR-03")
def test_auth_rejects_bad_creds_and_non_admin() -> None:
    """S7-03: Generic 'invalid credentials' on bad login; 403 for non-admin."""
    transport, _ = _auth_transport()
    svc = AdminAuthService("https://example.supabase.co", "pub-key", transport=transport)
    with pytest.raises(AppError) as bad_exc:
        svc.login("admin@jcet.edu", "wrong")
    assert bad_exc.value.status_code == 401
    assert bad_exc.value.message == "invalid credentials"

    with pytest.raises(AppError) as non_admin_login:
        svc.login("user@jcet.edu", "UserPass!1")
    assert non_admin_login.value.status_code == 403

    with pytest.raises(AppError) as non_admin_tok:
        svc.verify_token("jwt-user-secret")
    assert non_admin_tok.value.status_code == 403

    with pytest.raises(AppError) as expired_tok:
        svc.verify_token("expired-jwt")
    assert expired_tok.value.status_code == 401


@pytest.mark.req("NFR-03")
def test_login_rate_limit_5_per_15m_and_fail_closed() -> None:
    """S7-03: Login rate limit allows 5 attempts per 15m per IP hash and fails closed."""
    flask_app = Flask(__name__)
    counters = CountersRepository(_FakeCounterSupabase())
    with flask_app.test_request_context(
        "/api/admin/login", environ_base={"REMOTE_ADDR": "1.2.3.4"}
    ):
        for _ in range(5):
            assert check_login_rate_limit(counters, "salt", now_epoch=1800.0) is True
        assert check_login_rate_limit(counters, "salt", now_epoch=1800.0) is False
        # Next 15-min bucket resets
        assert check_login_rate_limit(counters, "salt", now_epoch=2700.0) is True
        # Fail closed when counters is None
        assert check_login_rate_limit(None, "salt", now_epoch=2700.0) is False


@pytest.mark.req("NFR-03")
def test_auth_error_and_edge_branches() -> None:
    """Cover unconfigured client, transport errors, 5xx/422, empty token, and missing ADMIN_AUTH."""
    unconfigured = AdminAuthService("", "")
    unconfigured.close()
    with pytest.raises(AppError) as e1:
        unconfigured.login("a@b.com", "pw")
    assert e1.value.status_code == 503
    with pytest.raises(AppError) as e2:
        unconfigured.verify_token("tok")
    assert e2.value.status_code == 401
    with pytest.raises(AppError) as e3:
        unconfigured.verify_token("")
    assert e3.value.status_code == 401

    def err_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    err_svc = AdminAuthService(
        "https://example.supabase.co",
        "pub",
        transport=httpx.MockTransport(err_handler),
    )
    with pytest.raises(AppError) as e4:
        err_svc.login("a@b.com", "pw")
    assert e4.value.status_code == 503
    with pytest.raises(AppError) as e5:
        err_svc.verify_token("tok")
    assert e5.value.status_code == 401
    err_svc.close()

    responses = iter(
        [
            httpx.Response(502),
            httpx.Response(422),
            httpx.Response(
                200,
                json={"access_token": "", "user": {"id": "1", "app_metadata": {"role": "admin"}}},
            ),
            httpx.Response(200, json={"email": "no-id"}),
        ]
    )
    seq_svc = AdminAuthService(
        "https://example.supabase.co",
        "pub",
        transport=httpx.MockTransport(lambda _r: next(responses)),
    )
    for expected in (503, 401, 401):
        with pytest.raises(AppError) as exc:
            seq_svc.login("a@b.com", "pw")
        assert exc.value.status_code == expected
    with pytest.raises(AppError) as exc_v:
        seq_svc.verify_token("tok")
    assert exc_v.value.status_code == 401

    # @admin_required when ADMIN_AUTH is None -> 401
    mini = Flask(__name__)
    register_error_handlers(mini)

    @mini.get("/api/admin/probe")
    @admin_required
    def _probe() -> tuple[str, int]:
        return "ok", 200

    assert (
        mini.test_client()
        .get("/api/admin/probe", headers={"Authorization": "Bearer x"})
        .status_code
        == 401
    )
