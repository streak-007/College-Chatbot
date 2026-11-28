"""Unit tests for jcetbot.logging_setup (S0-11)."""

from __future__ import annotations

import json
import logging

from jcetbot.logging_setup import JsonFormatter


def test_json_formatter_valid_json_and_excludes_forbidden_keys() -> None:
    """S0-11: Output is valid JSON and strips headers/body/secrets."""
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="jcetbot.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="request handled",
        args=(),
        exc_info=None,
    )
    record.headers = {"Authorization": "Bearer secret"}
    record.body = '{"question": "hi"}'
    record.secret = "not_" + "logged_value"
    record.route = "health"

    output = formatter.format(record)
    parsed = json.loads(output)

    assert parsed["level"] == "INFO"
    assert parsed["message"] == "request handled"
    assert parsed["route"] == "health"
    assert "headers" not in parsed
    assert "body" not in parsed
    assert "secret" not in parsed
