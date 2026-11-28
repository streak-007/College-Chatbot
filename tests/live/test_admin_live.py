"""Live optional tests for Stage 7 Supabase Auth admin login (S7-13)."""

from __future__ import annotations

import os

import pytest

from jcetbot.errors import AppError
from jcetbot.security.auth import AdminAuthService


@pytest.mark.live
@pytest.mark.req("FR-09")
@pytest.mark.req("NFR-03")
def test_live_supabase_admin_login_and_non_admin_denied() -> None:
    """S7-13: Live Supabase Auth password grant verifies admin and denies non-admin."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    pub_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    email = os.environ.get("ADMIN_TEST_EMAIL", "").strip()
    password = os.environ.get("ADMIN_TEST_PASSWORD", "").strip()
    if not (url and pub_key and email and password):
        pytest.skip("SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY / ADMIN_TEST_* not configured")

    svc = AdminAuthService(url, pub_key)
    res = svc.login(email, password)
    assert res["access_token"]
    user = svc.verify_token(str(res["access_token"]))
    assert user.role == "admin"

    non_admin_email = os.environ.get("NON_ADMIN_TEST_EMAIL", "").strip()
    non_admin_pw = os.environ.get("NON_ADMIN_TEST_PASSWORD", "").strip()
    if non_admin_email and non_admin_pw:
        with pytest.raises(AppError) as exc:
            svc.login(non_admin_email, non_admin_pw)
        assert exc.value.status_code == 403
