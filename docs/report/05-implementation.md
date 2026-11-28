# Chapter 5 — Implementation

## 5.1 Stage-by-Stage Delivery
- **Stage 0 (Governance):** Repository constitution (`AGENTS.md`), ADRs 0001–0004, `verify.py` gate, minimal Flask `/api/health`, `vercel.json`.
- **Stage 1 (Requirements & KB):** `docs/srs.md`, `data/facts.json` (53 items: 42 facts + 11 known-unknowns), `data/faq_seed.json` (47 approved FAQs across 12 categories), `0001_init.sql`, frozen `test.jsonl` (`test.sha256`).
- **Stage 2 (Lexical Core):** Pure-Python TF-IDF (`jcetbot/core/lexical.py`, ADR-0005), PII redactor, `eval_retrieval.py`, calibrated `data/thresholds.json`.
- **Stage 3 (API & Public UI):** `faq_snapshot.json`, input validation, rate limiting, `/api/{chat,suggestions,feedback}`, accessible `320px`/`1280px` UI, Playwright + `axe-core` E2E.
- **Stage 4 (Supabase Integration):** `httpx` REST client (`jcetbot/store/`), TTL cache + snapshot fallback, `/api/cron/daily`, `seed_faqs.py`, `export_kb.py`.
- **Stage 5 (Flag-Gated Gemini):** `google-genai==3.6.1` (ADR-0007), `GeminiAdapter`, `BudgetGuard`, `CircuitBreaker`, `validate_composer_output`, `semantic_search`.
- **Stage 6 (Hybrid Router & Chaos):** `decide_hybrid`, `is_compound`, `/api/chat` wiring, `composer_cases.jsonl` (32 cases), chaos tests.
- **Stage 7 (Admin Console):** `jcetbot/security/auth.py`, `jcetbot/core/kb_validation.py`, `jcetbot/api/admin.py`, `public/admin/*`, `robots.txt`, Playwright + `axe-core` E2E.
- **Stage 8 (Hardening & QA):** `docs/security.md`, `docs/privacy.md`, `scripts/load_smoke.py`, `1,000`-input fuzzing, canary PII/secret tests, `trace_matrix.py --all`.
- **Stage 9 (Release Prep):** `docs/deployment.md`, `docs/runbook.md`, `docs/release-checklist.md`, extended `scripts/smoke.py`, `CHANGELOG.md` `1.0.0`.
- **Stage 10 (Documentation & Submission Pack):** Final `README.md`, report chapters, `docs/viva.md`, `docs/demo-script.md`, `docs/presentation-outline.md`, `scripts/check_docs.py`.

## 5.2 Tools & Stack
Python 3.12 (local `.venv` 3.11.9), Flask `3.1.3`, `httpx==0.29.0`, `google-genai==3.6.1`, `jsonschema==4.26.0`, Supabase Postgres + `pgvector`, Vercel Hobby, `ruff`, `mypy --strict`, `bandit`, `pip-audit`, `pytest`, Playwright + `axe-playwright-python`.
