# LLM & Embedding Integration (`docs/llm.md`)

## 1. Verified vs. Unverified SDK Facts (R-02.4)

| Fact | Status | How Verified |
|---|---|---|
| `google-genai==3.6.1` `Client` exposes `.models.embed_content`, `.models.generate_content`, `.models.list` | **VERIFIED** | Inspected installed `google-genai==3.6.1` (`dir(google.genai.Client)`) |
| `types.EmbedContentConfig` accepts `output_dimensionality` and `task_type` | **VERIFIED** | Inspected `types.EmbedContentConfig.model_fields` |
| `types.GenerateContentConfig` accepts `system_instruction`, `temperature`, `max_output_tokens`, `response_mime_type`, `response_schema` | **VERIFIED** | Inspected `types.GenerateContentConfig.model_fields` |
| Live Gemini model IDs, RPM/TPM/RPD quotas, and whether the selected embedding model returns pre-normalized vectors | **UNVERIFIED** | Pending human H-4 (`GEMINI_API_KEY`) & H-6 (`ADR-0003` decision) + `scripts/list_gemini_models.py` + `--live` smoke tests |

> Note: Regardless of whether the upstream embedding model pre-normalizes vectors, `jcetbot/llm/gemini.py` explicitly calls `l2_normalize()` on every returned embedding vector.

## 2. Model Selection Procedure
1. Human creates a free-tier `GEMINI_API_KEY` (no billing) in Google AI Studio and sets it in local `.env` only.
2. Run `python scripts/list_gemini_models.py` to inspect available models and supported actions.
3. Set `GEMINI_EMBEDDING_MODEL` (with `GEMINI_EMBEDDING_DIM=768` matching `0001_init.sql` `vector(768)`) and `GEMINI_GENERATION_MODELS` (comma-separated ordered fallback chain) in `.env`.

## 3. Flags & Budgets (Appendix C, R-03.11)
- `GEMINI_EMBEDDINGS_ENABLED` (default `false`)
- `GEMINI_GENERATION_ENABLED` (default `false`)
- `GEMINI_DAILY_BUDGET` (default `150`, UTC day window, conservative vs. Google's midnight Pacific reset)
- `GEMINI_PER_IP_DAILY` (default `10`, UTC day window)
- `GEMINI_TIMEOUT_SECONDS` (default `8`)
- `GEMINI_BREAKER_FAILURES` / `GEMINI_BREAKER_SECONDS` (defaults `3` / `120`)
- **Production rule (R-03.11):** Flags MUST stay `false` in production until the human records Gate G1 in `docs/decisions/0003-gemini-terms-gate.md`.
