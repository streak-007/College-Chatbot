# Software Design Document (SDD) — JCET Hubballi FAQ Chatbot

## 1. Architecture Overview

The JCET Hubballi FAQ Chatbot is a Flask + vanilla ES-module web application deployed on Vercel Hobby (Python 3.12 runtime) backed by Supabase (Postgres + pgvector) and optional flag-gated Gemini API integration.

- **Presentation (`public/`):** Static mobile-first UI (`index.html`, `css/app.css`, `js/app.js`) using `textContent` exclusively (no `innerHTML`, inline JS/CSS, or external CDNs; CSP `default-src 'self'`).
- **API & Security (`jcetbot/api/`, `jcetbot/security/`):**
  - `POST /api/chat`, `GET /api/suggestions`, `POST /api/feedback`, `GET /api/health`, `GET /api/cron/daily`.
  - Input validation (`validation.py`), sliding-window per-IP rate limiting + salted HMAC-SHA256 IP hashing (`ratelimit.py`), security headers (`headers.py`).
- **Core Retrieval & Grounding (`jcetbot/core/`):**
  - Pure-Python TF-IDF lexical retrieval (`lexical.py`, `normalize.py`, `stopwords.py`, ADR-0005).
  - PII redaction (`redact.py`) before logging and before any third-party call.
  - Hybrid router (`router.py`) combining lexical, optional pgvector semantic (`semantic.py`), and optional grounded composer (`grounding.py`).
- **Store & LLM (`jcetbot/store/`, `jcetbot/llm/`):**
  - `FaqRepository` (Supabase REST with TTL cache + deterministic `data/faq_snapshot.json` fallback), `LogsRepository` (redacted chat logs, feedback, 30-day retention purge), `CountersRepository` (atomic rate/budget RPC).
  - `GeminiAdapter` (`google-genai==3.6.1`, ADR-0007) behind `GEMINI_EMBEDDINGS_ENABLED` / `GEMINI_GENERATION_ENABLED` flags (both `false` by default), protected by `BudgetGuard` and `CircuitBreaker`.

## 2. Hybrid Router Decision Table (Part 3.4)

| Step | Condition | Route | Output |
|---|---|---|---|
| 1 | `top_lex >= tau_direct` AND `(top_lex - second_lex) >= delta` | `lexical` | Top-1 curated FAQ answer (semantic & LLM skipped) |
| 2 | Step 1 fails AND `semantic_scores` available AND `combined >= tau_sem` AND `margin >= delta` AND NOT (`compound` AND `generation_allowed`) | `semantic` | Top-1 curated FAQ answer |
| 3 | Step 2 thresholds met AND `compound` AND `generation_allowed` AND grounding validator passes | `llm` | Grounded composer answer citing `used_faq_ids`; on validator failure -> top-1 curated answer (`semantic` / `lexical`) |
| 4 | Combined (or lexical when semantic unavailable) `>= tau_suggest` | `suggest` | Up to 3 approved FAQ question suggestions |
| 5 | Below `tau_suggest` or empty candidates | `fallback` | Honest fallback with verified office contacts (`0836-2002117`, `contactus@jcethbl.edu.in`) |

Combined score formula: `alpha * lex_score + (1 - alpha) * sem_score` (`alpha = 0.6`).

## 3. Calibrated Thresholds & Provenance (`data/thresholds.json`)

- `tau_direct = 0.32`, `tau_sem = 0.45`, `tau_suggest = 0.12`, `delta = 0.02`, `lambda_weight = 0.5`, `alpha = 0.6`.
- Calibrated on `data/golden/dev.jsonl` (`calibrated_on: "dev"`; grid search in `scripts/eval_retrieval.py --split dev --tune`).
- Dev lexical evaluation: Top-1 = `92.86%`, Top-3 = `100.00%`, OOS false-answer = `0.00%`.
- Grounding validator (`data/golden/composer_cases.jsonl`, 32 cases): `32/32` matched expected, `0` grounding violations accepted (`docs/eval/grounding.md`).

## 4. Resilience & Chaos Matrix (Part 3.7)

| Failure Mode | System Behavior | HTTP Status |
|---|---|---|
| Gemini 429 / timeout / auth / safety | Circuit breaker + fail-closed LLM; degrades to lexical snapshot (`degraded: true`) | 200 |
| Grounding validator rejects composer JSON | Discards LLM output; returns top-1 curated FAQ answer (`llm_used: false`) | 200 |
| Supabase down / timeout | `FaqRepository` falls back to `data/faq_snapshot.json` (`degraded: true`) | 200 |
| Both Supabase & Gemini down | Serves lexical answers from snapshot (`degraded: true`) | 200 |
| Snapshot missing / unreadable | Explicit error with verified office contacts | 503 |
