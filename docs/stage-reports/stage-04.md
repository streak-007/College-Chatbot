# Stage 04 — Supabase integration (KB, logs, feedback, counters, cron)

## 1. Summary
- Implemented `jcetbot/store/supabase_rest.py` (`httpx==0.29.0`, `apikey` header only, non-browser User-Agent, timeout `<= 8 s`, `<= 2` retries on 429/5xx, typed errors, zero key/header/body logging).
- Implemented `jcetbot/store/faq_repo.py` (TTL cache + fallback to cache -> snapshot with `degraded=True`), `jcetbot/store/logs_repo.py` (PII-redacted chat logs, salted-HMAC `ip_hash`, feedback, retention purge), and `jcetbot/store/counters.py` (fail-closed `incr_counter` RPC).
- Wired `/api/chat`, `/api/feedback`, `/api/health` (`db: ok|degraded|off` cached 30 s), added `jcetbot/api/cron.py` (`GET /api/cron/daily` with `hmac.compare_digest`), and registered daily cron `30 2 * * *` in `vercel.json`.
- Added `scripts/seed_faqs.py`, `scripts/export_kb.py`, and `scripts/build_snapshot.py --from-db`.
- Live Supabase tests (`S4-14`..`S4-16` / `A4-2` / `A4-3` / `A4-5` live) are `NOT RUN` because `.env` and `jcet-faq-dev` (human task H-3) are not configured yet; all offline `MockTransport` tests (`S4-01`..`S4-13`) pass.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-06 | `tests/unit/test_logs_repo.py` (`S4-09`), `tests/unit/test_feedback.py` (`S3-11`) | PASS |
| FR-08 | `tests/unit/test_faq_repo.py` (`S4-05`), `tests/unit/test_chat.py` (`S4-06`) | PASS |
| FR-10 | `tests/unit/test_validate_kb.py`, `tests/unit/test_lexical.py` | PASS |
| FR-11 | `tests/unit/test_health.py` (`S0-03`, `S0-04`, `S4-12`) | PASS |
| FR-12 | `tests/unit/test_cron.py` (`S4-11`) | PASS |
| FR-13 | `tests/unit/test_logs_repo.py` (`S4-07`, `S4-08`), `tests/unit/test_redact.py` (`S2-02`) | PASS |
| NFR-04 | `tests/unit/test_logs_repo.py` (`S4-07`..`S4-09`), `tests/unit/test_cron.py` (`S4-11`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `requirements.txt`, `requirements-dev.txt`, `docs/dependencies.md`, `.env.example`, `.gitignore` | Pinned `httpx==0.29.0`, Stage 4 env placeholders, `backups/` ignored |
| `jcetbot/config.py` | Strict `true`/`false` booleans + `KB_CACHE_TTL_SECONDS`, `LOG_RETENTION_DAYS`, `THRESHOLDS_FILE` |
| `jcetbot/store/{supabase_rest,faq_repo,logs_repo,counters}.py` | Thin `httpx` REST client and repositories |
| `jcetbot/api/{cron,chat,feedback,health}.py`, `app.py`, `vercel.json` | Wired DB/cache/logs/health + `/api/cron/daily` |
| `scripts/{seed_faqs,export_kb,build_snapshot}.py` | Seeding, KB backup export, and `--from-db` snapshot |
| `tests/unit/test_{supabase_rest,faq_repo,logs_repo,counters,cron,seed_faqs}.py`, `tests/integration/test_db_live.py` | Offline `MockTransport` tests (`S4-01`..`S4-13`) + live stubs |
| `docs/{api,db,quotas,traceability,PROGRESS,rules-checklist}.md`, `CHANGELOG.md`, `docs/stage-reports/stage-04.md` | Updated docs and Stage 4 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A4-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 4` | All applicable steps PASS (`ruff_format`, `ruff_check`, `mypy_strict`, `bandit`, `pip_audit`, `check_rules`, `scan_secrets`, `validate_kb`, `pytest`, `pytest_perf`, `core_coverage`, `security_coverage`, `eval_retrieval`, `trace_matrix`, `docs_gate`) | PASS |
| A4-2 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 4 --live` | `NOT RUN (human H-3: jcet-faq-dev / .env not configured yet)` | NOT RUN |
| A4-3 | Supabase Security Advisor after `0001_init.sql` | `NOT RUN (human H-3: jcet-faq-dev / .env not configured yet)` | NOT RUN |
| A4-4 | `test_cron_daily_auth_and_purge` (offline `app.test_client()`) | `/api/cron/daily` without Bearer returns `401`; with wrong Bearer returns `401`; with valid Bearer returns `200 {"kb_count": 2, "purged": 1}` | PASS |
| A4-5 | `test_chat_degraded_true_when_supabase_unavailable` (offline `MockTransport`) | Degraded path (`503` from Supabase) returns `200` from snapshot with `degraded=true`; live DB path `NOT RUN (human H-3: jcet-faq-dev / .env not configured yet)` | PARTIAL (offline PASS; live NOT RUN) |

## 5. Test and coverage results
- Offline unit/integration tests pass (`>= 85%` overall, `>= 95%` `jcetbot/core`, `>= 95%` `jcetbot/security`).
- Live tests (`S4-14`, `S4-16`) skipped/not run until H-3.

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03.8, R-09.2 PASS).

## 7. Decisions (ADRs) and assumptions
- Followed ADR-0002 (`httpx` REST client with `apikey` header).

## 8. Defects found and fixed
- `F4-01` (found in §9.1 review): `vercel.json` had a duplicated `crons`/`headers` block nested inside `headers[0]`; fixed to have top-level `crons` and valid `headers[0]` schema.
- Tightened `jcetbot/config.py` boolean parsing to strict `true`/`false` per Appendix C.

## 9. Known issues / UNVERIFIED items
- Live Supabase integration (`S4-14`..`S4-16`, `A4-2`, `A4-3`, `A4-5` live) is `NOT RUN` until human completes H-3 (`jcet-faq-dev` project, `.env`, `0001_init.sql`, Security Advisor, `seed_faqs.py`).

## 10. Human actions required next
- Complete H-3: create `jcet-faq-dev` (Free), apply `supabase/migrations/0001_init.sql`, run Security Advisor, populate `.env`, run `python scripts/seed_faqs.py`, and run `python scripts/verify.py --stage 4 --live`.
- Run §9.1 cross-model review on `stage/04-supabase`, then squash-merge and tag `v0.04.0`.

## 11. Handoff
- **Current state:** Stage 4 offline implementation, scripts, and tests complete on `stage/04-supabase`.
- **Next action:** Reviewer runs §9.1 on `stage/04-supabase`.
- **Open questions:** Pending H-3 (`jcet-faq-dev`) live verification.
