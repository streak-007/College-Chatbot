"""Suggestions endpoint (GET /api/suggestions) serving starter questions and verified contacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import Blueprint, Response, jsonify

from jcetbot.api.chat import DISCLAIMER_TEXT

suggestions_bp = Blueprint("suggestions", __name__)

PRIVACY_NOTICE_TEXT = (
    "Please do not type personal details such as phone numbers, USN or Aadhaar numbers."
)

STARTER_QUESTIONS: tuple[str, ...] = (
    "What are the college visiting hours?",
    "When is the library open?",
    "What is the admission process?",
    "Which departments and courses does JCET offer?",
    "Which bus routes does the college have?",
    "How do I contact the college office?",
)

CATEGORIES: tuple[str, ...] = (
    "about",
    "admission",
    "academics",
    "departments",
    "library",
    "transport",
    "placement",
    "scholarship",
    "contact",
    "facilities",
    "exams",
    "policy",
)


def _load_verified_contacts(facts_path: Path | None = None) -> dict[str, str]:
    target = facts_path or Path("data/facts.json")
    if not target.exists():
        return {"phone": "", "email": "", "hours": ""}
    items: list[dict[str, Any]] = json.loads(target.read_text(encoding="utf-8"))
    by_id = {str(item["id"]): str(item["text"]) for item in items}
    return {
        "phone": by_id.get("F-03", "").removeprefix("Phone: ").rstrip("."),
        "email": by_id.get("F-04", "").removeprefix("Email: ").rstrip("."),
        "hours": by_id.get("F-06", ""),
    }


@suggestions_bp.get("/api/suggestions")
def get_suggestions() -> Response:
    """Return category chips, >= 6 starter questions, UI notices, and verified contacts."""
    return jsonify(
        {
            "categories": list(CATEGORIES),
            "questions": list(STARTER_QUESTIONS),
            "disclaimer": DISCLAIMER_TEXT,
            "privacy_notice": PRIVACY_NOTICE_TEXT,
            "contacts": _load_verified_contacts(),
        }
    )
