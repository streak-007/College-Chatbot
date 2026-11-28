# Stage 03 — Flask API + static UI + local end-to-end

## 1. Summary
- Built `scripts/build_snapshot.py` (`data/faq_snapshot.json`, 47 approved FAQs + sha256) and `jcetbot/store/snapshot.py` (integrity verification).
- Implemented `jcetbot/security/validation.py` (400/413/415) and `jcetbot/security/ratelimit.py` (salted HMAC-SHA256 IP hash, sliding window, 429 + `Retry-After`) with ADR `0006-client-ip-header.md` (verified against Vercel edge docs).
- Implemented `jcetbot/api/chat.py`, `jcetbot/api/suggestions.py`, `jcetbot/api/feedback.py` (returns 202; DB persistence in Stage 4), updated `app.py` (serves `public/` when `APP_ENV=local`), and documented `docs/api.md` and `README.md`.
- Built accessible mobile-first static UI (`public/index.html`, `public/css/app.css`, `public/js/app.js`, no inline JS/CSS, `textContent` only) and verified with Playwright + `axe-core` (`docs/report/screens/stage-03-{320,1280}.png`).

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-01 | `tests/unit/test_chat.py` (`S3-01`), `tests/e2e/test_chat_ui.py` (`S3-13`) | PASS |
| FR-02 | `tests/unit/test_chat.py` (`S3-01`), `tests/unit/test_lexical.py` (`S2-03`, `S2-08`) | PASS |
| FR-03 | `tests/unit/test_chat.py` (`S3-09`), `tests/unit/test_router.py` (`S2-07`) | PASS |
| FR-04 | `tests/unit/test_chat.py` (`S3-02`..`S3-04`), `tests/unit/test_validation.py` | PASS |
| FR-05 | `tests/unit/test_suggestions.py` (`S3-10`), `tests/e2e/test_chat_ui.py` (`S3-13`) | PASS |
| FR-10, FR-11, FR-13 | Stage 0–2 tests | PASS |
| FR-14 | `tests/e2e/test_chat_ui.py` (`S3-13`: 320px no horizontal scroll) | PASS |
| NFR-03 | `tests/unit/test_chat.py` (`S3-06`, `S3-08`), `tests/unit/test_headers.py` (`S0-05`) | PASS |
| NFR-06 | `tests/e2e/test_chat_ui.py` (`S3-14`: axe-core 0 serious/critical) | PASS |
| NFR-08 | `tests/unit/test_trace_matrix.py` (`S1-08`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `scripts/build_snapshot.py`, `data/faq_snapshot.json`, `jcetbot/store/__init__.py`, `jcetbot/store/snapshot.py` | Approved-only snapshot generator and checksum-verified loader |
| `jcetbot/security/validation.py`, `jcetbot/security/ratelimit.py`, `jcetbot/config.py`, `docs/decisions/0006-client-ip-header.md` | Input validation, sliding-window rate limiter, and Vercel client-IP ADR |
| `jcetbot/api/{chat,suggestions,feedback}.py`, `app.py`, `docs/api.md` | Chat, suggestions, and feedback APIs + local static serving |
| `public/index.html`, `public/css/app.css`, `public/js/app.js` | Accessible mobile-first chat UI (vanilla ES module, `textContent` only) |
| `tests/unit/test_{snapshot,ratelimit,validation,chat,suggestions,feedback}.py`, `tests/e2e/test_chat_ui.py` | Unit, integration, and Playwright + axe-core E2E tests (`S3-01`..`S3-15`) |
| `docs/report/screens/stage-03-{320,1280}.png` | Real 320px and 1280px Playwright screenshots |
| `requirements-dev.txt`, `docs/dependencies.md`, `scripts/verify.py` | Pinned Playwright/axe dev deps and `security_coverage` (`>= 95%`) gate |
| `README.md`, `docs/traceability.md`, `docs/PROGRESS.md`, `CHANGELOG.md`, `docs/rules-checklist.md`, `docs/stage-reports/stage-03.md` | Updated docs, traceability, and Stage 3 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A3-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 3 --e2e` | All applicable steps PASS (`ruff_format`, `ruff_check`, `mypy_strict`, `bandit`, `pip_audit`, `check_rules`, `scan_secrets`, `validate_kb`, `pytest`, `core_coverage`, `security_coverage`, `pytest_e2e`, `eval_retrieval`, `trace_matrix`, `docs_gate`) | PASS |
| A3-2 | 9 demo questions via `POST /api/chat` (`app.test_client()`) | All 9 routed cleanly to `lexical` (`about-jcet-overview`, `contact-visiting-hours`, `library-timings`, `admission-process-steps`, `departments-list`, `departments-principal`, `transport-bus-routes`, `contact-phone-email`, `policy-fee-structure-unknown`), 1–4 ms latency | PASS |
| A3-3 | `curl.exe -s -I http://127.0.0.1:5056/` (local Flask `APP_ENV=local`) | `HTTP/1.1 200 OK`, `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `X-Frame-Options: DENY` | PASS |
| A3-4 | Playwright screenshots in `tests/e2e/test_chat_ui.py` | Saved `docs/report/screens/stage-03-320.png` (no horizontal overflow) and `docs/report/screens/stage-03-1280.png` | PASS |
| A3-5 | `vercel dev` smoke | `NOT RUN` — `vercel` CLI not yet installed locally (human task H-2) | NOT RUN |

## 5. Test and coverage results
- Unit/integration: `93 passed`; E2E (`pytest -m e2e`): `3 passed in 14.44s`.
- Overall coverage >= 85%; `jcetbot/core` >= 95%; `jcetbot/security` >= 95%.

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03.4, R-03.5, R-04.5, R-06.3, R-11.1, R-11.2 PASS).

## 7. Decisions (ADRs) and assumptions
- ADR `0006-client-ip-header.md`: `X-Vercel-Forwarded-For` -> `X-Forwarded-For` -> `remote_addr`.

## 8. Defects found and fixed
- None in runtime code; `trace_matrix` caught missing `NFR-03` tag, added `@pytest.mark.req("NFR-03")` to `test_chat.py` and `test_headers.py`.

## 9. Known issues / UNVERIFIED items
- `vercel dev` smoke (`A3-5`) is `NOT RUN` because `vercel` CLI is not yet installed locally (H-2).
- `/api/feedback` validates and returns `202` without DB persistence until Stage 4 (documented in `docs/api.md`).

## 10. Human actions required next
- Run the app locally (`$env:APP_ENV="local"; flask --app app run`), ask 10 real questions, and note any misses in `docs/ASSUMPTIONS.md` (feeds Stage 6 tuning).
- Run §9.1 cross-model review on `stage/03-api-ui` (with `--e2e`), then squash-merge and tag `v0.03.0`.

## 11. Handoff
- **Current state:** Stage 3 implementation, E2E tests, and verification complete on `stage/03-api-ui`.
- **Next action:** Reviewer runs §9.1 on `stage/03-api-ui` with `--e2e`.
- **Open questions:** Confirm 10 local human test questions and `A-01`/`A-03`/H-8.
