"""Unit tests for scripts.embed_faqs (S5-09)."""

from __future__ import annotations

from scripts.embed_faqs import build_faq_embed_text, embed_faqs


class _FakeEmbedder:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        return [0.1, 0.2]


def test_embed_faqs_skips_unchanged_and_uses_kb_text_only() -> None:
    """S5-09: Skips non-approved and already-embedded FAQs; sends only question+aliases."""
    faqs = [
        {
            "slug": "already-done",
            "question": "Q1",
            "aliases": ["A1"],
            "status": "approved",
            "embedding": [0.1],
            "embedding_model": "embed-v1",
        },
        {
            "slug": "draft-faq",
            "question": "Q2",
            "aliases": ["A2"],
            "status": "draft",
            "embedding": None,
            "embedding_model": None,
        },
        {
            "slug": "needs-embed",
            "question": "When is library open?",
            "aliases": ["lib hours"],
            "status": "approved",
            "embedding": None,
            "embedding_model": None,
        },
    ]
    embedder = _FakeEmbedder()
    embedded, skipped = embed_faqs(
        faqs,
        embedder=embedder,
        client=None,
        model_name="embed-v1",
    )
    assert embedded == 1
    assert skipped == 2
    assert embedder.calls == [build_faq_embed_text(faqs[2])]
