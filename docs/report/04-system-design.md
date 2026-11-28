# Chapter 4 — System Design

Detailed architecture, router rules, and database schema are maintained in [docs/sdd.md](../sdd.md), [docs/db.md](../db.md), and [docs/api.md](../api.md).

## 4.1 High-Level Architecture
- **Frontend (`public/`):** Static HTML/CSS/vanilla ES modules served by Vercel CDN (`index.html` for students; `admin/index.html` for admins). Uses `textContent` exclusively with CSP `default-src 'self'`.
- **Backend (`app.py`, `jcetbot/`):** Flask WSGI application organized into `api/` (HTTP blueprints), `core/` (lexical TF-IDF, PII redaction, grounding validator, hybrid router), `llm/` (`NullProvider`, `GeminiAdapter`, `BudgetGuard`), `store/` (`SupabaseRestClient`, `FaqRepository`, `LogsRepository`, `CountersRepository`, `snapshot`), and `security/` (`auth`, `validation`, `ratelimit`, `headers`).

## 4.2 `/api/chat` Request Sequence
1. Validate JSON payload (`question` 1–300 chars, optional `session_id` UUID) and check sliding-window per-IP rate limit.
2. Redact PII (`redact_pii`) before any logging or external call.
3. Load approved FAQs (`FaqRepository`: memory TTL cache -> Supabase REST -> `data/faq_snapshot.json`).
4. Run `LexicalIndex.query(redacted_q, k=5)` (word 1–2-grams + char 3–5-grams).
5. If Step 1 (`top >= tau_direct` and `margin >= delta`) passes, return `lexical` immediately.
6. Otherwise, if `GEMINI_EMBEDDINGS_ENABLED=true`, circuit breaker closed, and `BudgetGuard` allows, embed redacted query and query `match_faqs` RPC; combine scores via `alpha * lex + (1 - alpha) * sem`.
7. Route via `decide_hybrid` (`semantic`, `llm` via grounded composer, `suggest` <= 3 questions, or `fallback`), log redacted metadata to `chat_logs`, and return JSON.

## 4.3 Database & Security Design
All five tables (`faqs`, `chat_logs`, `feedback`, `usage_counters`, `admin_audit`) and `unanswered_queries` have Row Level Security enabled with all privileges revoked from `anon` and `authenticated` (`supabase/migrations/0001_init.sql`).
