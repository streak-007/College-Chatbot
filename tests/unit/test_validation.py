"""Unit tests for jcetbot.security.validation (S3-02, S3-03, S3-04, S3-11)."""

from __future__ import annotations

import json
import uuid

import pytest
from flask import Flask, request

from jcetbot.errors import AppError
from jcetbot.security.validation import (
    MAX_BODY_BYTES,
    validate_chat_request,
    validate_feedback_request,
)


def test_validate_chat_request_errors() -> None:
    """S3-02/03/04: Rejects wrong content-type, >2KB body, and invalid question."""
    app = Flask(__name__)

    with app.test_request_context("/", method="POST", data="{}", content_type="text/plain"):
        with pytest.raises(AppError) as exc:
            validate_chat_request(request)
        assert exc.value.status_code == 415

    oversized = json.dumps({"question": "a" * (MAX_BODY_BYTES + 10)})
    with app.test_request_context(
        "/", method="POST", data=oversized, content_type="application/json"
    ):
        with pytest.raises(AppError) as exc:
            validate_chat_request(request)
        assert exc.value.status_code == 413

    for bad_raw in ("{not-json", '["a list"]'):
        with app.test_request_context(
            "/", method="POST", data=bad_raw, content_type="application/json"
        ):
            with pytest.raises(AppError) as exc:
                validate_chat_request(request)
            assert exc.value.status_code == 400

    with app.test_request_context(
        "/",
        method="POST",
        data=json.dumps({"question": "valid?", "session_id": "sess_123"}),
        content_type="application/json",
    ):
        parsed = validate_chat_request(request)
        assert parsed.session_id == "sess_123"

    for bad_payload in (
        {},
        {"question": 123},
        {"question": "   "},
        {"question": "x" * 301},
        {"question": "valid?", "session_id": "bad session!"},
    ):
        with app.test_request_context(
            "/",
            method="POST",
            data=json.dumps(bad_payload),
            content_type="application/json",
        ):
            with pytest.raises(AppError) as exc:
                validate_chat_request(request)
            assert exc.value.status_code == 400


def test_validate_feedback_request_valid_and_invalid() -> None:
    """S3-11: Validates UUID request_id, rating in {-1, 1}, and comment <= 300."""
    app = Flask(__name__)
    rid = str(uuid.uuid4())
    with app.test_request_context(
        "/",
        method="POST",
        data=json.dumps({"request_id": rid, "rating": 1, "comment": "Helpful"}),
        content_type="application/json",
    ):
        fb = validate_feedback_request(request)
        assert fb.rating == 1
        assert fb.comment == "Helpful"

    for bad in (
        {"request_id": 123, "rating": 1},
        {"request_id": "not-uuid", "rating": 1},
        {"request_id": rid, "rating": 5},
        {"request_id": rid, "rating": True},
        {"request_id": rid, "rating": -1, "comment": 123},
        {"request_id": rid, "rating": -1, "comment": "a" * 301},
    ):
        with app.test_request_context(
            "/", method="POST", data=json.dumps(bad), content_type="application/json"
        ):
            with pytest.raises(AppError) as exc:
                validate_feedback_request(request)
            assert exc.value.status_code == 400
