# Stage 07 — Admin Console (API + Static UI)

## 1. Summary
- Implemented `jcetbot/security/auth.py` with `AdminAuthService` (Supabase Auth password grant & get-user verification, `app_metadata.role == "admin"`, `<= 60 s` token-hash cache), `@admin_required` deny-by-default decorator, and fail-closed 5/15m per-IP-hash login rate limiting (`check_login_rate_limit`).
- Implemented `jcetbot/core/kb_validation.py` (`validate_faq_write`) and `jcetbot/api/admin.py` (`/api/admin/{login,faqs,faqs/<slug>,unanswered,feedback,reindex,export,preview}`) enforcing schema, provenance, status transitions (`draft -> needs_review -> approved -> archived`), fact grounding, archive-only delete, KB cache invalidation, and `admin_audit` logging.
- Built accessible static Admin UI (`public/admin/{index.html,admin.css,admin.js}`) with memory-only token storage, `textContent`-only DOM updates, no inline JS/CSS, `<meta name="robots" content="noindex, nofollow">`, `public/robots.txt`, and `/admin/` local route in `app.py`.
- Added `docs/api.md` admin section, `docs/user-manual.md`, unit/meta/authz tests (`S7-01`..`S7-11`, `S7-15`), Playwright + `axe-core` E2E (`S7-12`, `S7-14`, `A7-5`), and `tests/live/test_admin_live.py` (`S7-13`, `NOT RUN` pending H-3).

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-09 | `tests/unit/test_auth.py`, `tests/unit/test_kb_validation.py`, `tests/unit/test_admin.py` (`S7-01`, `S7-04`..`S7-11`), `tests/e2e/test_admin_ui.py` (`S7-12`) | PASS |
| NFR-03 | `tests/unit/test_auth.py` (`S7-01`, `S7-03`), `tests/unit/test_admin.py` (`S7-01`, `S7-02`, `S7-15`), `tests/e2e/test_admin_ui.py` (`S7-12`) | PASS |
| NFR-06 | `tests/e2e/test_admin_ui.py` (`S7-14` axe-core on `/admin/` login + dashboard) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `jcetbot/security/auth.py` | Supabase Auth password grant, get-user verification, `<=60s` token cache, `@admin_required`, 5/15m login rate limit |
| `jcetbot/core/kb_validation.py`, `jcetbot/api/admin.py`, `app.py` | FAQ schema/grounding/provenance/transition validator, `/api/admin/*` endpoints, `/admin/` local static route |
| `public/admin/{index.html,admin.css,admin.js}`, `public/robots.txt` | Static ES-module admin console (memory-only token, `textContent` only, `noindex`) + `robots.txt` |
| `tests/unit/test_{auth,kb_validation,admin}.py` | Authz matrix (`S7-01`), `url_map` meta-test (`S7-02`), rate limit/log redaction/validation/audit/cache/reindex/preview (`S7-03`..`S7-11`, `S7-15`) |
| `tests/e2e/test_admin_ui.py`, `tests/live/test_admin_live.py` | Playwright + `axe-core` E2E (`S7-12`, `S7-14`, `A7-5`) and optional `--live` stub (`S7-13`) |
| `docs/{api,user-manual,traceability,PROGRESS,rules-checklist}.md`, `CHANGELOG.md`, `docs/stage-reports/stage-07.md` | Admin API docs, user/admin manual, traceability, progress, Stage 7 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A7-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 7 --e2e` | `ruff_format PASS`, `ruff_check PASS`, `mypy_strict PASS (53 files)`, `bandit PASS`, `pip_audit PASS`, `check_rules PASS`, `scan_secrets PASS`, `validate_kb PASS`, `pytest PASS`, `pytest_perf PASS`, `core_coverage PASS`, `security_coverage PASS (98.77%)`, `pytest_e2e PASS (test_admin_ui.py)`, `eval_retrieval PASS (92.86%/100%/0%)`, `trace_matrix PASS`, `docs_gate PASS`; `eval_test_gate FAIL (lexical-only 76%/88%/50% pending H-4/H-6)` | PARTIAL (blocked on H-4/H-6) |
| A7-2 | `.\.venv\Scripts\python.exe -m pytest tests/unit/test_admin.py -k test_admin_authz_matrix -v` | 10/10 routes (`GET/POST /api/admin/faqs`, `GET/PUT/DELETE /api/admin/faqs/<slug>`, `GET /unanswered`, `GET /feedback`, `POST /reindex`, `GET /export`, `GET /preview?q=tuition`) × `{no token -> 401, malformed -> 401, invalid/expired -> 401, non-admin -> 403, admin -> 2xx/4xx!=401,403}`: `10 passed` | PASS |
| A7-3 | Manual live admin login + draft->approve->chat check | `NOT RUN (human H-3/admin user not configured yet)` | NOT RUN |
| A7-4 | `tests/e2e/test_admin_ui.py` (`page.evaluate` inspecting `localStorage`, `sessionStorage`, `document.cookie`) | `e2e-jwt-token` absent from all browser storage and cookies | PASS |
| A7-5 | `tests/e2e/test_admin_ui.py` (`<meta name="robots">` + `GET /robots.txt`) | `noindex` present; `/robots.txt` includes `Disallow: /admin/` | PASS |

## 5. Test and coverage results
- `pytest` (unit/integration): PASS; `pytest_e2e` (`test_admin_ui.py`): PASS; `core_coverage`: PASS (`>= 95%`); `security_coverage`: PASS (`98.77% >= 95%`).
- `S7-13` (`tests/live/test_admin_live.py`) and `A7-3` are `NOT RUN` (human H-3/admin user not configured yet).

## 6. Rules self-audit
See `docs/rules-checklist.md` (`R-03.5`, `R-03.6`, `R-04.2` PASS).

## 7. Decisions (ADRs) and assumptions
- No new ADRs required; uses existing Supabase Auth REST endpoints and `admin_audit` schema from `0001_init.sql`.

## 8. Defects found and fixed
- Added `data-slug` attribute to admin table Edit buttons in `public/admin/admin.js` to avoid DOM detachment race during live search filtering in Playwright E2E.

## 9. Known issues / UNVERIFIED items
- Live Supabase Auth (`S7-13`, `A7-3`) is `NOT RUN` until human creates the `jcet-faq-dev` admin user (H-3).
- `eval_test_gate` remains lexical-only (`76.00%/88.00%/50.00%`) pending human H-4/H-6 (`GEMINI_API_KEY` + Gate G1).

## 10. Human actions required next
- Complete H-3 (`jcet-faq-dev` + admin user with `app_metadata.role = "admin"`), then run `S7-13` (`--live`) and `A7-3` manual check.
- Complete §9.1 cross-model review (with `--e2e`) on `stage/07-admin`, then squash-merge and tag `v0.07.0`.

## 11. Handoff
- **Current state:** Stage 7 admin API, UI, docs, offline tests, and Playwright+axe E2E complete on `stage/07-admin`.
- **Next action:** Reviewer runs §9.1 review (with `--e2e`) on `stage/07-admin`.
- **Open questions:** Pending H-3 (admin user) and H-4/H-6 (`GEMINI_API_KEY` + Gate G1).
