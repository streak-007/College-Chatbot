"""Unit tests for scripts.scan_secrets (S0-06)."""

from __future__ import annotations

import pytest

from scripts.scan_secrets import scan_text


@pytest.mark.parametrize(
    "sample",
    [
        "SUPABASE_SECRET_KEY=sb_secret_AbCdEfGhIjKlMnOpQrStUvWx",
        "GEMINI_API_KEY=AIzaSyD1234567890abcdefghijKLMNOPQRSTUVWX",
        "TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
        "-----BEGIN RSA PRIVATE KEY-----",
        "api_key = 'my_super_long_real_secret_token_value'",
    ],
)
def test_scan_secrets_flags_real_patterns(sample: str) -> None:
    """S0-06: Flags each secret pattern."""
    findings = scan_text(sample, "jcetbot/example.py")
    assert len(findings) >= 1


@pytest.mark.parametrize(
    "placeholder",
    [
        "SUPABASE_SECRET_KEY=sb_secret_xxxxxxxx",
        "GEMINI_API_KEY=AIzaSy_placeholder_key_only",
        "CRON_SECRET=change-me-in-local-dev",
    ],
)
def test_scan_secrets_ignores_allowlisted_placeholders(placeholder: str) -> None:
    """S0-06: Ignores allow-listed placeholder strings."""
    assert scan_text(placeholder, ".env.example") == []
