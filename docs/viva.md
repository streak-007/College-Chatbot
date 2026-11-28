# Viva Questions & Answers — JCET Hubballi FAQ Chatbot

## Part A — Core Design & Architecture (Appendix G)

1. **What problem does the project solve?** Students and applicants repeatedly ask the same college questions; the bot answers instantly from an approved knowledge base and falls back honestly to verified office contacts when it doesn't know.
2. **What is TF-IDF?** Term Frequency–Inverse Document Frequency weights words by how often they appear in an FAQ document (`tf`) and how rare they are across all FAQs (`idf = ln((1 + N) / (1 + df(t))) + 1`), prioritizing distinguishing terms.
3. **What is cosine similarity?** The cosine of the angle between two TF-IDF vectors (`(q · d) / (||q|| · ||d||)`), ranging from `0` (unrelated) to `1` (identical).
4. **Why add character n-grams?** Character 3–5-grams tolerate typos and spelling variants (`"timmings"`, `"Hubli"`/`"Hubballi"`) that word-level TF-IDF alone misses.
5. **Why not rely on an LLM alone?** LLMs can hallucinate phone numbers, fees, or dates. Here the LLM is optional, flag-gated, and restricted to rephrasing approved entries; a grounding validator rejects any ungrounded output.
6. **What is the grounding validator?** `validate_composer_output` in `jcetbot/core/grounding.py` parses strict JSON, checks `used_faq_ids` are in the retrieved context, rejects prompt-injection markers, and verifies every number, phone, email, and URL appears in the cited FAQ text.
7. **What happens if Gemini or Supabase is down?** `FaqRepository` falls back to its TTL cache or bundled `data/faq_snapshot.json`, and `decide_hybrid` degrades to lexical retrieval (`degraded: true`).
8. **Why Supabase and what is RLS?** Hosted Postgres + pgvector with Row Level Security enabled on all tables (`faqs`, `chat_logs`, `feedback`, `usage_counters`, `admin_audit`) and zero policies for `anon`/`authenticated`, so only the server's `SUPABASE_SECRET_KEY` accesses data.
9. **Why is the Gemini flag off in production?** Google's Gemini API terms restrict apps likely to be used by under-18s and allow human review of unpaid inputs (`docs/decisions/0003-gemini-terms-gate.md`, Gate G1). Keeping flags `false` keeps the core product compliant and ₹0.
10. **How do you prevent prompt injection?** User queries and FAQ contexts are delimited in `jcetbot/llm/prompts.py`, the composer must return strict JSON, and `validate_composer_output` enforces allow-listed `used_faq_ids` and fact grounding (tested against `data/golden/adversarial.jsonl`).
11. **How is accuracy measured without cheating?** Thresholds (`tau_direct`, `tau_suggest`, `delta`, `lambda_weight`) are tuned only on `data/golden/dev.jsonl`; `data/golden/test.jsonl` is frozen via `data/golden/test.sha256` and `--tune` refuses `--split test`.
12. **How do you protect privacy?** `redact_pii` masks phone, email, Aadhaar-like, and USN-like strings before logging or external calls; IPs are stored only as salted HMAC-SHA256 (`hash_ip`); `chat_logs` are purged after 30 days; a privacy notice is shown in `public/index.html`.
13. **Why Vercel + cron?** Vercel serves static `public/` assets via CDN and runs `app.py` as a serverless function; `GET /api/cron/daily` (`30 2 * * *`) keeps Supabase Free active and purges expired logs.
14. **How is code quality enforced?** `scripts/verify.py` runs `ruff`, `mypy --strict`, `bandit`, `pip-audit`, `scripts/check_rules.py`, `scripts/scan_secrets.py`, `scripts/validate_kb.py`, `pytest` (`>=85%` overall, `>=95%` core & security), `eval_retrieval.py`, `trace_matrix.py`, and `check_docs.py`.
15. **What are the limitations?** Single-turn Q&A only, English-first, free-tier quotas, KB freshness depends on periodic human verification, and `eval_test_gate` lexical-only awaits human Gate G1/H-4/H-6 for hybrid embeddings.

## Part B — Implementation Deep-Dive (10 Additional Questions)

16. **How does `decide_hybrid` in `jcetbot/core/router.py` choose between `lexical`, `semantic`, `llm`, `suggest`, and `fallback`?**
    Step 1 returns `lexical` immediately if `top_lex >= tau_direct` and `top_lex - second_lex >= delta` (without calling Gemini). Step 2 combines `alpha * lex + (1 - alpha) * sem` (`alpha=0.6`) if semantic scores are available; if `>= tau_sem` with margin `>= delta`, it routes to `llm` when `is_compound` and `generation_allowed` are both true, else `semantic`. Otherwise it routes to `suggest` (`>= tau_suggest`, up to 3 questions) or `fallback`.
17. **How does `is_compound` detect multi-intent questions?**
    In `jcetbot/core/router.py`, `is_compound` returns `True` if the query has `> 1` question mark, if `top - second < delta` with `>= 2` candidates, or if a joiner (`and`, `also`, `,`, `/`) appears with `>= 2` candidates.
18. **Why did you replace `scikit-learn` with pure-Python TF-IDF?**
    Measured `scikit-learn` + `numpy` + `scipy` at `225.29 MB` (`docs/decisions/0005-scikit-learn-tfidf.md`), threatening the `350 MB` Vercel bundle budget. Pure-Python TF-IDF in `jcetbot/core/lexical.py` adds `0 MB` of dependencies.
19. **How does `BudgetGuard` fail closed?**
    `BudgetGuard.allowed` in `jcetbot/llm/budget.py` calls `CountersRepository.incr_counter` (Supabase `incr_counter` RPC) for both per-IP (`10/day`) and global (`150/day`) caps. If the DB is unavailable or `client is None`, `CountersRepository` returns `allowed=False`, blocking paid/quota-limited Gemini calls.
20. **How does `CircuitBreaker` protect against Gemini outages?**
    In `jcetbot/llm/gemini.py`, `CircuitBreaker` opens after `3` consecutive failures (`gemini_breaker_failures`) for `120 s` (`gemini_breaker_seconds`), skipping Gemini calls during cooldown and degrading to lexical/snapshot.
21. **How is `/api/admin/*` protected against forgetting auth on a new route?**
    Every `/api/admin/*` route except `/api/admin/login` uses `@admin_required` (`jcetbot/security/auth.py`), which sets `_admin_required = True`. A meta-test (`test_admin_url_map_meta_test` in `tests/unit/test_admin.py`) enumerates `app.url_map` and fails if any admin route lacks it (`R-03.6`).
22. **Where is the admin JWT stored in the browser and why?**
    In `public/admin/admin.js`, `authToken` is stored in a JavaScript module variable in memory only—never `localStorage`, `sessionStorage`, or cookies—to prevent XSS/CSRF persistence (`test_admin_e2e_login_edit_chat_storage_and_axe`).
23. **How does `validate_faq_write` prevent ungrounded numbers or fake citations on admin edits?**
    `jcetbot/core/kb_validation.py` validates against `data/schema/faq.schema.json`, checks status transitions, requires `last_verified` + provenance on `approved`, verifies all `facts` IDs exist in `data/facts.json`, and checks every number/email/URL in `answer` appears in the cited facts.
24. **What happens when an admin deletes an FAQ?**
    `DELETE /api/admin/faqs/<slug>` in `jcetbot/api/admin.py` never hard-deletes; it patches `status = "archived"`, invalidates `FAQ_REPO` cache, and writes an `admin_audit` row.
25. **Why does `test_s8_06` use `@pytest.mark.slow` and `_AsyncWSGITransport`?**
    Marking it `slow` runs it in `pytest_perf` without `--cov` tracing overhead, and `_AsyncWSGITransport` avoids Windows TCP backlog flakiness while still exercising `scripts/load_smoke.py`'s async `httpx` workers against the real Flask app and rate limiter.
