"""Provider protocols and no-op NullProvider used when Gemini flags are false."""

from __future__ import annotations

from typing import Protocol


class EmbeddingProvider(Protocol):
    """Protocol for query/document embedding providers."""

    def embed(self, text: str) -> list[float] | None:
        """Return an L2-normalized embedding vector, or None when disabled."""


class TextComposer(Protocol):
    """Protocol for grounded compound-question text composition."""

    def compose(self, system_instruction: str, user_content: str) -> str | None:
        """Return raw JSON string from composer, or None when disabled."""


class NullProvider:
    """No-op provider used when Gemini flags are disabled (makes zero network calls)."""

    def embed(self, text: str) -> list[float] | None:
        """Return None without network calls."""
        return None

    def compose(self, system_instruction: str, user_content: str) -> str | None:
        """Return None without network calls."""
        return None
