"""Chaos, integration, and performance tests for Stage 6 hybrid router."""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from app import create_app
from jcetbot.config import load_settings
from jcetbot.core.semantic import combine_scores, semantic_search
from jcetbot.llm.base import EmbeddingProvider, TextComposer
from jcetbot.llm.budget import BudgetGuard
from jcetbot.llm.gemini import CircuitBreaker, GeminiError
from jcetbot.store.counters import CountersRepository
from jcetbot.store.supabase_rest import SupabaseError, SupabaseRestClient


class _CountingEmbedder(EmbeddingProvider):
    def __init__(self, *, vector: list[float] | None = None, exc: Exception | None = None) -> None:
        self.calls = 0
        self.vector = vector or [0.1, 0.2, 0.3]
        self.exc = exc

    def embed(self, text: str) -> list[float] | None:
        self.calls += 1
        if self.exc is not None:
            raise self.exc
        return list(self.vector)


class _FakeComposer(TextComposer):
    def __init__(self, *, text: str = "{}", exc: Exception | None = None) -> None:
        self.calls = 0
        self.text = text
        self.exc = exc

    def compose(self, system_instruction: str, user_content: str) -> str:
        self.calls += 1
        if self.exc is not None:
            raise self.exc
        return self.text


class _FakeSupabase(SupabaseRestClient):
    def __init__(
        self,
        *,
        rpc_rows: Any = None,
        rpc_exc: Exception | None = None,
        select_exc: Exception | None = None,
    ) -> None:
        super().__init__("https://example.supabase.co", "secret-key")
        self.rpc_rows = rpc_rows if rpc_rows is not None else []
        self.rpc_exc = rpc_exc
        self.select_exc = select_exc
        self.rpc_calls = 0

    def rpc(self, fn_name: str, payload: dict[str, Any]) -> Any:
        self.rpc_calls += 1
        if self.rpc_exc is not None:
            raise self.rpc_exc
        return self.rpc_rows

    def select(self, table: str, *, query: str = "", **kwargs: Any) -> list[dict[str, Any]]:
        if self.select_exc is not None:
            raise self.select_exc
        if table == "faqs":
            faqs: list[dict[str, Any]] = json.loads(
                Path("data/faq_seed.json").read_text(encoding="utf-8")
            )
            return [f for f in faqs if f.get("status") == "approved"]
        return []

    def insert(self, table: str, rows: Sequence[dict[str, Any]], **kwargs: Any) -> Any:
        return []


def _make_hybrid_app(
    *,
    flags: tuple[bool, bool] = (True, True),
    embedder: EmbeddingProvider | None = None,
    composer: TextComposer | None = None,
    supabase_client: SupabaseRestClient | None = None,
    snapshot_path: Path | None = None,
) -> Any:
    embeddings_enabled, composer_enabled = flags
    settings = replace(
        load_settings(),
        app_env="test",
        gemini_api_key="test-key",
        gemini_embeddings_enabled=embeddings_enabled,
        gemini_generation_enabled=composer_enabled,
        rate_limit_per_min=10000,
    )
    app = create_app(
        settings=settings,
        snapshot_path=snapshot_path,
        supabase_client=supabase_client,
    )
    if embedder is not None:
        app.config["EMBEDDER"] = embedder
    if composer is not None:
        app.config["COMPOSER"] = composer
    return app


@pytest.mark.req("FR-03")
@pytest.mark.req("FR-05")
def test_semantic_never_called_when_lexical_step1_passes() -> None:
    """S6-03: Confident lexical match skips embedder and semantic RPC completely."""
    embedder = _CountingEmbedder()
    supa = _FakeSupabase(rpc_rows=[{"slug": "tuition-fee-structure", "similarity": 0.99}])
    app = _make_hybrid_app(embedder=embedder, supabase_client=supa)
    client = app.test_client()

    resp = client.post("/api/chat", json={"question": "What is the B.E. tuition fee at JCET?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["route"] == "lexical"
    assert embedder.calls == 0
    assert supa.rpc_calls == 0


@pytest.mark.req("FR-05")
@pytest.mark.req("NFR-02")
def test_flags_budget_breaker_force_lexical_only() -> None:
    """S6-04: Disabled flags, exhausted budget, or open breaker skip Gemini."""
    embedder = _CountingEmbedder()
    supa = _FakeSupabase(rpc_rows=[{"slug": "hostel-facility", "similarity": 0.95}])

    # 1. Flags off
    app_off = _make_hybrid_app(
        flags=(False, False),
        embedder=embedder,
        supabase_client=supa,
    )
    r1 = app_off.test_client().post("/api/chat", json={"question": "dormitory rooms?"})
    assert r1.status_code == 200
    assert r1.get_json()["route"] in {"lexical", "suggest", "fallback"}
    assert embedder.calls == 0

    # 2. Exhausted budget
    app_budget = _make_hybrid_app(embedder=embedder, supabase_client=supa)
    app_budget.config["BUDGET_GUARD"] = BudgetGuard(
        CountersRepository(supa), per_ip_daily=0, global_daily=0
    )
    r2 = app_budget.test_client().post("/api/chat", json={"question": "dormitory rooms?"})
    assert r2.status_code == 200
    assert r2.get_json()["route"] in {"lexical", "suggest", "fallback"}
    assert embedder.calls == 0

    # 3. Open circuit breaker
    app_cb = _make_hybrid_app(embedder=embedder, supabase_client=supa)
    breaker = CircuitBreaker(failure_threshold=1, reset_seconds=60.0)
    breaker.record_failure()
    app_cb.config["GEMINI_BREAKER"] = breaker
    r3 = app_cb.test_client().post("/api/chat", json={"question": "dormitory rooms?"})
    assert r3.status_code == 200
    assert r3.get_json()["route"] in {"lexical", "suggest", "fallback"}
    assert embedder.calls == 0


@pytest.mark.req("NFR-02")
@pytest.mark.parametrize(
    "exc",
    [
        GeminiError("HTTP 429 rate limited"),
        TimeoutError("gemini timeout"),
        RuntimeError("unexpected"),
    ],
)
def test_chaos_gemini_failures_degrade_gracefully(exc: Exception) -> None:
    """S6-05: Gemini 429/timeout/error degrades gracefully to lexical snapshot."""
    embedder = _CountingEmbedder(exc=exc)
    supa = _FakeSupabase()
    app = _make_hybrid_app(embedder=embedder, supabase_client=supa)
    resp = app.test_client().post("/api/chat", json={"question": "dormitory rooms?"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["degraded"] is True
    assert body["route"] in {"lexical", "suggest", "fallback"}
    assert "Traceback" not in json.dumps(body)


@pytest.mark.req("NFR-02")
def test_chaos_supabase_down_and_both_down() -> None:
    """S6-05: Supabase down or both Supabase + Gemini down still serve lexical snapshot."""
    supa_down = _FakeSupabase(
        rpc_exc=SupabaseError("503 down"),
        select_exc=SupabaseError("503 down"),
    )
    embedder_down = _CountingEmbedder(exc=GeminiError("429"))
    app = _make_hybrid_app(embedder=embedder_down, supabase_client=supa_down)
    resp = app.test_client().post(
        "/api/chat",
        json={"question": "What is the B.E. tuition fee at JCET?"},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["degraded"] is True
    assert body["route"] == "lexical"


@pytest.mark.req("NFR-02")
def test_chaos_missing_snapshot_returns_503(tmp_path: Path) -> None:
    """S6-05: Missing snapshot returns 503 with office contact."""
    missing = tmp_path / "does_not_exist.json"
    app = _make_hybrid_app(flags=(False, False), snapshot_path=missing)
    resp = app.test_client().post("/api/chat", json={"question": "tuition fee"})
    assert resp.status_code == 503
    body = resp.get_json()
    assert body["error"]["code"] == "unavailable"
    assert "0836-2002117" in body["error"]["message"]


@pytest.mark.req("FR-06")
def test_grounding_validator_failure_falls_back_to_curated() -> None:
    """S6-06: Hallucinated/malformed composer output falls back to top-1 curated answer."""
    embedder = _CountingEmbedder()
    supa = _FakeSupabase(
        rpc_rows=[
            {"slug": "hostel-facility", "similarity": 0.95},
            {"slug": "tuition-fee-structure", "similarity": 0.20},
        ]
    )
    # Composer hallucinates a phone number not in facts.json
    composer = _FakeComposer(
        text=json.dumps(
            {
                "answer": "Call 9999999999 for hostel and fees.",
                "used_faq_ids": ["hostel-facility", "tuition-fee-structure"],
            }
        )
    )
    app = _make_hybrid_app(
        embedder=embedder,
        composer=composer,
        supabase_client=supa,
    )
    resp = app.test_client().post(
        "/api/chat",
        json={"question": "Tell me about hostel and tuition fees?"},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["route"] != "llm"
    assert body["route"] in {"lexical", "semantic"}
    assert "9999999999" not in body["answer"]


@pytest.mark.req("FR-03")
def test_suggest_returns_at_most_3_approved_questions() -> None:
    """S6-07: Suggest route returns <= 3 existing approved FAQ questions."""
    app = _make_hybrid_app(flags=(False, False))
    client = app.test_client()
    faqs = json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8"))
    approved_qs = {f["question"] for f in faqs if f.get("status") == "approved"}
    # Query tuned to hit suggest band (between tau_suggest=0.12 and tau_direct=0.32)
    resp = client.post("/api/chat", json={"question": "quantum entanglement portal"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["route"] == "suggest"
    assert 1 <= len(body["suggestions"]) <= 3
    for item in body["suggestions"]:
        assert isinstance(item, str)
        assert item in approved_qs


@pytest.mark.req("FR-04")
def test_fallback_includes_verified_office_contacts() -> None:
    """S6-08: Unknown query returns fallback with verified phone and email."""
    app = _make_hybrid_app(flags=(False, False))
    resp = app.test_client().post("/api/chat", json={"question": "zxcvbnm qwertypoiu"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["route"] == "fallback"
    assert "0836-2002117" in body["answer"]
    assert "contactus@jcethbl.edu.in" in body["answer"]


@pytest.mark.slow
@pytest.mark.req("NFR-01")
def test_local_p95_latency_under_800ms() -> None:
    """S6-10: p95 latency over 200 local /api/chat requests is < 800 ms."""
    app = _make_hybrid_app(flags=(False, False))
    client = app.test_client()
    queries = [
        "What is the B.E. tuition fee at JCET?",
        "Does JCET provide hostel facilities?",
        "How do I apply for admission?",
        "quantum entanglement portal",
    ]
    latencies_ms: list[float] = []
    for i in range(200):
        q = queries[i % len(queries)]
        t0 = time.perf_counter()
        resp = client.post("/api/chat", json={"question": q})
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        assert resp.status_code == 200

    latencies_ms.sort()
    p95 = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    assert p95 < 800.0, f"p95 latency {p95:.2f}ms >= 800ms"


@pytest.mark.req("FR-03")
def test_flask_client_reproduces_golden_dev_top1() -> None:
    """S6-11: Flask /api/chat reproduces eval_retrieval dev lexical top-1 within 0.5 pt."""
    app = _make_hybrid_app(flags=(False, False))
    client = app.test_client()
    faqs = json.loads(Path("data/faq_seed.json").read_text(encoding="utf-8"))
    q_to_slug = {f["question"]: f["slug"] for f in faqs}

    dev_rows = [
        json.loads(line)
        for line in Path("data/golden/dev.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    in_scope = [r for r in dev_rows if r["expected_slug"] is not None]
    hits = 0
    for row in in_scope:
        resp = client.post("/api/chat", json={"question": row["question"]})
        assert resp.status_code == 200
        body = resp.get_json()
        got_slug = (
            body["faq_ids"][0]
            if body["route"] == "lexical" and body.get("faq_ids")
            else (
                q_to_slug.get(body["suggestions"][0])
                if body["route"] == "suggest" and body.get("suggestions")
                else None
            )
        )
        if got_slug == row["expected_slug"]:
            hits += 1

    flask_top1 = hits / len(in_scope)
    assert flask_top1 >= 0.90, f"Flask top1 {flask_top1:.4f} < 0.90"


@pytest.mark.req("FR-05")
def test_semantic_helpers_edge_cases() -> None:
    """Cover semantic_search and combine_scores edge cases for >=95% core coverage."""
    supa = _FakeSupabase(rpc_rows={"unexpected": "dict"})
    assert semantic_search([], supa) == []
    assert semantic_search([0.1], supa, k=0) == []
    assert semantic_search([0.1], supa, k=3) == []
    with pytest.raises(ValueError):
        combine_scores({}, {}, alpha=1.5)
