# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-28

### Added
- Stage 10 Documentation & submission pack:
  - Final `README.md` (architecture mermaid diagram, quick start, config, test commands, limitations, links).
  - `docs/report/00-frontmatter-abstract.md`..`10-appendices.md` (with marked `[PLACEHOLDER: ...]` items for H-9 and all metrics traced to `docs/eval/` and `docs/test-report.md`).
  - `docs/viva.md` (25 Q&As), `docs/demo-script.md` (8-min flow + offline fallback), `docs/presentation-outline.md` (12 slides), `docs/index.md`.
  - `scripts/check_docs.py` (wired into `scripts/verify.py` for Stage 10) and `tests/unit/test_check_docs.py` (`S10-01`..`S10-04`).
- Stage 9 Release preparation & post-deploy verification:
  - `docs/deployment.md` (environments, 24-var Appendix C matrix, step-by-step release, prod seed command, cron & `curl -I` checks, Vercel dashboard checklist).
  - `docs/runbook.md` (incidents, key rotation incl. `IP_HASH_SALT` note, rollback, dependency updates, monthly KB review, quarterly quota re-check).
  - `docs/release-checklist.md`, updated `docs/quotas.md` (`vercel build` commands + `283.62 MB` `.venv` footprint), and extended `scripts/smoke.py` (health, headers, 5 known Q&A, OOS fallback, 401 checks, `robots.txt`, no `Traceback`, 20-request `p95 < 1.5 s`).
  - `tests/unit/test_smoke.py` (`S9-01`..`S9-04`).
- Stage 8 Hardening & QA (security, privacy, accessibility, performance, full traceability):
  - `docs/security.md` (assets, trust boundaries, STRIDE-lite threat table, OWASP ASVS-L1 checklist) and `docs/privacy.md` (data inventory, Gemini disclosure, UI notice, purge/incident steps, DPDP Act under-18 note).
  - `docs/test-plan.md` and `docs/test-report.md` (stage results, accessibility audit, defect log, load smoke summary, browser/device matrix).
  - `scripts/load_smoke.py` (async `httpx` load smoke), `--history` flag in `scripts/scan_secrets.py`, and `--all` flag in `scripts/trace_matrix.py` (all 24 FR/NFR requirements covered).
  - `tests/unit/test_hardening.py` (`S8-01`..`S8-08`: CSP/headers, 1,000-input fuzzing, canary PII/secret, route inventory, traceability, load smoke, privacy notice) and `tests/e2e/test_hardening_e2e.py` (`S8-09`: `axe-core` + 200% zoom reflow + `prefers-reduced-motion`).
- Stage 7 Admin console (API, static UI, auth, validation, E2E):
  - `jcetbot/security/auth.py` (Supabase Auth password grant + get-user verification, `app_metadata.role == "admin"`, `<= 60 s` token-hash cache, `@admin_required` deny-by-default, 5/15m login rate limit fail-closed).
  - `jcetbot/core/kb_validation.py` and `jcetbot/api/admin.py` (`/api/admin/{login,faqs,faqs/<slug>,unanswered,feedback,reindex,export,preview}`, schema + grounding + provenance + transition checks, archive-only delete, KB cache invalidation, `admin_audit` logging).
  - `public/admin/{index.html,admin.css,admin.js}` (memory-only token, `textContent` only, no inline JS/CSS, `noindex`) and `public/robots.txt`, plus `/admin/` local static route in `app.py`.
  - `docs/api.md` (admin section), `docs/user-manual.md`, `tests/unit/test_{auth,kb_validation,admin}.py`, `tests/e2e/test_admin_ui.py` (Playwright + axe-core), and `tests/live/test_admin_live.py` (`S7-13`).
- Stage 6 hybrid router, calibration, grounding report, and chaos tests:
  - Full `jcetbot/core/router.py` (`decide_hybrid`, `is_compound`, Part 3.4 decision table) wired into `jcetbot/api/chat.py` and `app.py` with `BudgetGuard`, `CircuitBreaker`, grounding fallback to curated FAQ, `degraded` flag, and structured JSON logging.
  - `scripts/record_embeddings.py` (offline unit-tested; live recording pending H-4/H-6).
  - Extended `scripts/eval_retrieval.py` (`--variant lexical|hybrid`, `--fixtures`, `--tune` dev-only, `--split test --gate` -> `docs/eval/final-test.md` + `docs/eval/test-runs.log`) and `scripts/eval_grounding.py` (`--grounding-report` -> `docs/eval/grounding.md` over 32 cases in `data/golden/composer_cases.jsonl`).
  - `docs/sdd.md`, Stage 6 tests (`S6-01`..`S6-11`) in `tests/unit/test_{router,record_embeddings,eval_retrieval,chaos_hybrid}.py`, and `eval_test_gate` in `scripts/verify.py`.
- Stage 5 flag-gated Gemini adapter, embeddings, budget guard, and grounding validator:
  - `google-genai==3.6.1` pinned in `requirements.txt` and `requirements-dev.txt` (`docs/dependencies.md`, ADR `0007-google-genai-sdk.md`, 39.75 MB).
  - `jcetbot/llm/{base,gemini,prompts,budget}.py` (`NullProvider`, `GeminiAdapter` with <=8s timeout, <=2 retries, fallback chain, `CircuitBreaker`, `BudgetGuard` failing closed, Appendix D prompts).
  - `jcetbot/core/{grounding,semantic}.py` (`validate_composer_output`, `semantic_search`, `combine_scores`).
  - `scripts/list_gemini_models.py`, `scripts/embed_faqs.py`, `docs/llm.md`, Appendix C env vars in `jcetbot/config.py` and `.env.example`.
  - Offline tests (`S5-01`..`S5-10`) and live stubs (`S5-11`, `S5-12` marked `@pytest.mark.live`); all `GEMINI_*` flags remain `false`.
- Stage 4 Supabase integration (`httpx` REST client, repositories, cron, and offline contract tests):
  - `httpx==0.29.0` pinned in `requirements.txt` and `requirements-dev.txt` (`docs/dependencies.md`).
  - `jcetbot/store/supabase_rest.py`, `jcetbot/store/faq_repo.py` (TTL cache + snapshot fallback), `jcetbot/store/logs_repo.py` (redacted logs + feedback + retention purge), `jcetbot/store/counters.py` (fail-closed RPC).
  - `jcetbot/api/cron.py` (`GET /api/cron/daily` + `vercel.json` schedule `30 2 * * *`), wired `/api/chat`, `/api/feedback`, and `/api/health` (`db: ok|degraded|off` cached 30 s).
  - `scripts/seed_faqs.py`, `scripts/export_kb.py`, `scripts/build_snapshot.py --from-db`.
  - Offline `MockTransport` unit tests (`S4-01`..`S4-13`) and live Supabase tests (`S4-14`, `S4-16` marked `@pytest.mark.live`).
- Stage 3 Flask API, static UI, security controls, and local E2E:
  - `scripts/build_snapshot.py`, `data/faq_snapshot.json`, `jcetbot/store/snapshot.py`.
  - `jcetbot/security/validation.py`, `jcetbot/security/ratelimit.py`, ADR `docs/decisions/0006-client-ip-header.md`.
  - `jcetbot/api/chat.py`, `jcetbot/api/suggestions.py`, `jcetbot/api/feedback.py`, `docs/api.md`, updated `app.py`.
  - Accessible mobile-first UI (`public/index.html`, `public/css/app.css`, `public/js/app.js`).
  - Playwright + `axe-core` E2E tests (`tests/e2e/test_chat_ui.py`), 320px/1280px screenshots in `docs/report/screens/`, and `security_coverage` (`>= 95%`) gate in `scripts/verify.py`.
- Stage 2 core lexical retrieval and evaluation harness:
  - ADR `docs/decisions/0005-scikit-learn-tfidf.md` (Accepted: pure-Python TF-IDF after `scikit-learn` + `numpy` measured 225.29 MB > 150 MB).
  - `jcetbot/core/stopwords.py`, `jcetbot/core/normalize.py`, `jcetbot/core/redact.py`, `jcetbot/core/lexical.py`, `jcetbot/core/router.py`.
  - `scripts/eval_retrieval.py`, calibrated `data/thresholds.json`, and `docs/eval/stage-02-dev.md` (dev top-1 92.86%, top-3 100.00%, OOS false-answer 0.00%).
  - Extended `scripts/verify.py` with `core_coverage` (`>= 95%`) gate and added Stage 2 unit tests (`S2-01`..`S2-11`).
- Stage 1 requirements, KB schema, seed knowledge base, and golden evaluation sets:
  - `docs/srs.md`, `docs/db.md`, `docs/traceability.md`.
  - `data/facts.json` (42 facts + 11 known-unknowns verbatim from Appendix A), `data/schema/faq.schema.json`, `data/faq_seed.json` (47 approved entries across all 12 categories), `data/synonyms.json`.
  - `supabase/migrations/0001_init.sql` (verbatim from Appendix B with RLS enabled on all tables).
  - `data/golden/dev.jsonl` (62 items), `data/golden/test.jsonl` (32 items, frozen via `data/golden/test.sha256`), `data/golden/adversarial.jsonl` (16 items).
  - `scripts/validate_kb.py`, `scripts/trace_matrix.py`, R-06.5 checksum check in `scripts/check_rules.py`, and Stage 1 unit tests (`S1-01`..`S1-10`).
- Stage 0 governance & scaffold (`AGENTS.md`, pointer files, hygiene files, ADRs 0001–0004, `docs/PROGRESS.md`, `docs/ASSUMPTIONS.md`, `docs/BLOCKERS.md`, `docs/rules-checklist.md`, `docs/quotas.md`, `docs/dependencies.md`).
- Verification and rule-enforcement scripts (`scripts/verify.py`, `scripts/check_rules.py`, `scripts/scan_secrets.py`, `scripts/check_commit_msg.py`, `scripts/current_stage.py`, `scripts/smoke.py`) with unit tests.
- Pre-commit configuration (`.pre-commit-config.yaml`) and GitHub Actions CI workflow (`.github/workflows/ci.yml`).
- Minimal Flask application (`app.py`, `jcetbot/config.py`, `jcetbot/logging_setup.py`, `jcetbot/errors.py`, `jcetbot/security/headers.py`, `jcetbot/api/health.py`) with `/api/health` endpoint and security headers.
- Vercel configuration (`vercel.json`) and accessible static placeholder (`public/index.html`, `public/robots.txt`, `public/favicon.svg`).
