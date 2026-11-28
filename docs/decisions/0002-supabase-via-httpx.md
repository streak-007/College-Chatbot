# ADR-0002: Supabase via Thin `httpx` REST Client

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
We need a free-tier PostgreSQL + `pgvector` database, admin authentication, and storage for FAQs, chat logs, feedback, usage counters, and audit logs. Supabase Free provides all of these in one service. However, Supabase's new API keys (`sb_publishable_...` and `sb_secret_...`) are opaque strings rather than JWTs and must be sent in the `apikey` header rather than `Authorization: Bearer`.

## Decision
Talk to Supabase from the Flask backend using a **thin `httpx` REST client** (PostgREST, RPC, and Auth REST endpoints), rather than `supabase-py`.

## Alternatives
- **`supabase-py`:** Larger dependency footprint and potential compatibility friction with opaque `sb_secret_` / `sb_publishable_` keys without a dedicated live compatibility test.
- **Static JSON only:** Zero DB ops, but prevents admin CRUD, feedback persistence, and unanswered-question logging.

## Consequences
- Smaller serverless bundle and fewer transitive dependencies.
- Full control over timeouts (<= 10 s), retries (<= 2 on 429/5xx), and never logging headers or keys.
- Requires writing a small, well-tested `jcetbot/store/supabase_rest.py` wrapper in Stage 4.
