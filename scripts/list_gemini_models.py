"""List available Gemini models and their supported actions without printing secrets."""

from __future__ import annotations

import sys
from pathlib import Path

from google import genai

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402


def main() -> int:
    """CLI entrypoint to list Gemini models from the SDK."""
    settings = load_settings()
    if not settings.gemini_api_key:
        print("ERROR: GEMINI_API_KEY is not set in environment", file=sys.stderr)
        return 1

    client = genai.Client(api_key=settings.gemini_api_key)
    for model in client.models.list():
        name = getattr(model, "name", "")
        actions = getattr(model, "supported_actions", ()) or ()
        print(f"{name} | actions={list(actions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
