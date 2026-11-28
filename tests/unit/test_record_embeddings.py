"""Unit tests for scripts.record_embeddings (Stage 6)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jcetbot.llm.base import EmbeddingProvider
from scripts.record_embeddings import record_embeddings_fixture


class _FakeEmbedder(EmbeddingProvider):
    def embed(self, text: str) -> list[float] | None:
        return [float(len(text)), 1.0]


@pytest.mark.req("FR-05")
def test_record_embeddings_fixture_writes_valid_json(tmp_path: Path) -> None:
    """record_embeddings_fixture records FAQ and golden query vectors cleanly."""
    out = tmp_path / "emb.json"
    faqs = [
        {"slug": "a", "status": "approved", "question": "What is A?", "answer": "A is 1."},
        {"slug": "b", "status": "approved", "question": "What is B?", "answer": "B is 2."},
    ]
    golden = [{"id": "g1", "question": "Tell me about A"}]
    payload = record_embeddings_fixture(
        faqs,
        golden,
        embedder=_FakeEmbedder(),
        model_name="gemini-embedding-001",
        output_path=out,
    )
    assert out.exists()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["model"] == "gemini-embedding-001"
    assert set(loaded["faqs"]) == {"a", "b"}
    assert "g1" in loaded["queries"]
    assert payload == loaded
