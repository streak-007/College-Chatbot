"""Strict request validation for /api/chat and /api/feedback (Part 3.3, 3.6, R-03.4)."""

from __future__ import annotations

import json
import re
import unicodedata
import uuid
from dataclasses import dataclass
from typing import Any

from flask import Request

from jcetbot.errors import AppError

MAX_BODY_BYTES = 2048
MAX_QUESTION_LEN = 300
MAX_COMMENT_LEN = 300
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _clean_text(raw: str) -> str:
    normalized = unicodedata.normalize("NFKC", raw)
    return "".join(ch for ch in normalized if not unicodedata.category(ch).startswith("C")).strip()


def _parse_json_body(request: Request) -> dict[str, Any]:
    content_type = request.content_type or ""
    if not content_type.lower().startswith("application/json"):
        raise AppError(
            "unsupported_media_type",
            "Content-Type must be application/json.",
            status_code=415,
        )
    raw_bytes = request.get_data(cache=True)
    if len(raw_bytes) > MAX_BODY_BYTES:
        raise AppError(
            "payload_too_large",
            f"Request body exceeds {MAX_BODY_BYTES} bytes.",
            status_code=413,
        )
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AppError("invalid_input", "Malformed JSON request body.", status_code=400) from exc
    if not isinstance(data, dict):
        raise AppError("invalid_input", "JSON body must be an object.", status_code=400)
    return data


@dataclass(frozen=True)
class ChatInput:
    """Validated /api/chat request payload."""

    question: str
    session_id: str | None


@dataclass(frozen=True)
class FeedbackInput:
    """Validated /api/feedback request payload."""

    request_id: str
    rating: int
    comment: str | None


def validate_chat_request(request: Request) -> ChatInput:
    """Validate POST /api/chat payload (type, size, question 1..300 chars)."""
    data = _parse_json_body(request)
    raw_q = data.get("question")
    if not isinstance(raw_q, str):
        raise AppError("invalid_input", "'question' must be a string.", status_code=400)

    question = _clean_text(raw_q)
    if not question or len(question) > MAX_QUESTION_LEN:
        raise AppError(
            "invalid_input",
            f"'question' must be 1 to {MAX_QUESTION_LEN} characters after trimming.",
            status_code=400,
        )

    raw_sid = data.get("session_id")
    session_id: str | None = None
    if raw_sid is not None:
        if not isinstance(raw_sid, str) or not _SESSION_ID_RE.match(raw_sid):
            raise AppError("invalid_input", "Invalid 'session_id'.", status_code=400)
        session_id = raw_sid

    return ChatInput(question=question, session_id=session_id)


def validate_feedback_request(request: Request) -> FeedbackInput:
    """Validate POST /api/feedback payload (UUID request_id, rating in {-1, 1}, comment <= 300)."""
    data = _parse_json_body(request)
    raw_rid = data.get("request_id")
    if not isinstance(raw_rid, str):
        raise AppError("invalid_input", "'request_id' must be a UUID string.", status_code=400)
    try:
        parsed_uuid = str(uuid.UUID(raw_rid))
    except ValueError as exc:
        raise AppError(
            "invalid_input", "'request_id' must be a valid UUID.", status_code=400
        ) from exc

    rating = data.get("rating")
    if isinstance(rating, bool) or rating not in (-1, 1):
        raise AppError("invalid_input", "'rating' must be 1 or -1.", status_code=400)

    raw_comment = data.get("comment")
    comment: str | None = None
    if raw_comment is not None:
        if not isinstance(raw_comment, str):
            raise AppError("invalid_input", "'comment' must be a string.", status_code=400)
        cleaned = _clean_text(raw_comment)
        if len(cleaned) > MAX_COMMENT_LEN:
            raise AppError(
                "invalid_input",
                f"'comment' must be <= {MAX_COMMENT_LEN} characters.",
                status_code=400,
            )
        comment = cleaned or None

    return FeedbackInput(request_id=parsed_uuid, rating=int(rating), comment=comment)
