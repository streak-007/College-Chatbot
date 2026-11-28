# ADR-0007: Official `google-genai` SDK for Flag-Gated Gemini Integration

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
Stage 5 adds optional, flag-gated Gemini embeddings (768-dim for `pgvector`) and grounded compound-question composition. We need a maintained, typed Python client supporting `output_dimensionality` on embeddings and structured JSON output (`response_mime_type`, `system_instruction`, `temperature`, `max_output_tokens`) within the Vercel bundle budget (< 350 MB).

## Decision
Use the official `google-genai==3.6.1` SDK behind `jcetbot/llm/base.py` protocols (`EmbeddingProvider`, `TextComposer`) and `GeminiAdapter` (`jcetbot/llm/gemini.py`). Keep `GEMINI_EMBEDDINGS_ENABLED=false` and `GEMINI_GENERATION_ENABLED=false` by default in production until Gate G1 (`ADR-0003`) is decided.

## Alternatives
- **Raw `httpx` calls to Gemini REST API:** Avoids SDK size, but requires reimplementing request/response types, auth headers, and model-listing parsing.

## Consequences
- Measured install size of `google-genai==3.6.1` + transitive dependencies (`google-auth`, `pydantic`, `cryptography`, `websockets`, `tenacity`, `httpx2`, `httpcore2`) is **39.75 MB**, keeping the total Vercel bundle well below 350 MB.
- `NullProvider` is used whenever flags are `false`, guaranteeing zero SDK initialization or network calls.
