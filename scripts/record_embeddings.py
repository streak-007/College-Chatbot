"""One-off live script to record FAQ and golden embeddings into tests/fixtures/."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from jcetbot.config import load_settings  # noqa: E402
from jcetbot.llm.base import EmbeddingProvider  # noqa: E402
from jcetbot.llm.gemini import GeminiAdapter, GeminiConfig  # noqa: E402


def record_embeddings_fixture(
    faqs: list[dict[str, Any]],
    golden_items: list[dict[str, Any]],
    *,
    embedder: EmbeddingProvider,
    model_name: str,
    output_path: Path,
) -> dict[str, Any]:
    """Embed approved FAQs and golden questions and save to a deterministic JSON fixture."""
    faq_vectors: dict[str, list[float]] = {}
    for faq in faqs:
        if faq.get("status") != "approved":
            continue
        text = f"{faq.get('question', '')} {' '.join(faq.get('aliases', []))}".strip()
        vec = embedder.embed(text)
        if vec is not None:
            faq_vectors[str(faq["slug"])] = vec

    query_vectors: dict[str, list[float]] = {}
    for item in golden_items:
        qid = str(item["id"])
        vec = embedder.embed(str(item["question"]))
        if vec is not None:
            query_vectors[qid] = vec

    payload: dict[str, Any] = {
        "model": model_name,
        "recorded_at": datetime.now(tz=UTC).strftime("%Y-%m-%d"),
        "faqs": faq_vectors,
        "queries": query_vectors,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    """CLI entrypoint for recording live Gemini embeddings."""
    settings = load_settings()
    if not settings.gemini_api_key or not settings.gemini_embedding_model:
        print("ERROR: GEMINI_API_KEY and GEMINI_EMBEDDING_MODEL are required", file=sys.stderr)
        return 1

    faqs: list[dict[str, Any]] = json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8"))
    golden: list[dict[str, Any]] = []
    for split in ("dev", "test"):
        p = Path(f"data/golden/{split}.jsonl")
        if p.exists():
            golden.extend(
                json.loads(line)
                for line in p.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )

    adapter = GeminiAdapter(
        GeminiConfig(
            api_key=settings.gemini_api_key,
            embedding_model=settings.gemini_embedding_model,
            embedding_dim=settings.gemini_embedding_dim,
            timeout_seconds=settings.gemini_timeout_seconds,
        )
    )
    today_str = datetime.now(tz=UTC).strftime("%Y-%m-%d")
    safe_model = settings.gemini_embedding_model.replace("/", "_")
    out_path = Path(f"tests/fixtures/embeddings_{safe_model}_{today_str}.json")
    payload = record_embeddings_fixture(
        faqs,
        golden,
        embedder=adapter,
        model_name=settings.gemini_embedding_model,
        output_path=out_path,
    )
    print(
        f"record_embeddings: faqs={len(payload['faqs'])}, "
        f"queries={len(payload['queries'])} -> {out_path.as_posix()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
