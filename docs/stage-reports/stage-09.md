# Stage 09 — Release Preparation & Post-Deploy Verification

## 1. Summary
- Wrote `docs/deployment.md` (local/preview/production environments, full 24-variable Appendix C matrix matching `jcetbot/config.py`, step-by-step release procedure, prod seed command, cron verification, `curl -I` header check, Vercel dashboard checklist).
- Wrote `docs/runbook.md` covering Supabase paused, Gemini quota/429/terms change, Vercel usage near limits, bad KB answer reported, key rotation (with `IP_HASH_SALT` continuity note), Instant Rollback + `git revert`, dependency updates, monthly KB review, and quarterly quota re-check.
- Extended `scripts/smoke.py` to check `/api/health` (`status=ok`, `db=ok`), `/` + headers, 5 known Q&A slugs, OOS fallback with `0836-2002117`, `/api/cron/daily` & `/api/admin/faqs` unauthenticated `401`, `/robots.txt` (`Disallow: /admin/`), no `Traceback`, and 20-request sequential `p95 < 1.5 s`.
- Added `docs/release-checklist.md`, updated `docs/quotas.md` (`vercel build` PowerShell & bash commands + `283.62 MB` measured `.venv` footprint), added `1.0.0` entry in `CHANGELOG.md`, and added `S9-01`..`S9-04` tests in `tests/unit/test_smoke.py`.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-11 | `tests/unit/test_smoke.py` (`S9-01`) | PASS |
| NFR-02 | `tests/unit/test_smoke.py` (`S9-01`, `S9-04`) | PASS |
| NFR-07 | `tests/unit/test_smoke.py` (`S9-03`) | PASS |
| NFR-08 | `tests/unit/test_smoke.py` (`S9-02`: `deployment.md` <-> `config.py` parity) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `docs/deployment.md`, `docs/runbook.md`, `docs/release-checklist.md`, `docs/quotas.md` | Release procedure, incident runbook, checklist, quota & bundle commands |
| `scripts/smoke.py`, `tests/unit/test_smoke.py` | Extended post-deploy smoke script and `S9-01`..`S9-04` unit tests |
| `CHANGELOG.md`, `docs/{PROGRESS,traceability,stage-reports/stage-09}.md` | `1.0.0` changelog, progress, traceability, Stage 9 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A9-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 9` | `ruff`, `mypy_strict`, `bandit`, `pip_audit`, `check_rules`, `scan_secrets`, `validate_kb`, `pytest`, `pytest_perf`, `core_coverage`, `security_coverage`, `eval_retrieval`, `trace_matrix`, `docs_gate` PASS; `eval_test_gate` lexical-only pending H-4/H-6 | PARTIAL (blocked on H-4/H-6) |
| A9-2 | `python scripts/smoke.py --base-url <preview>` | `NOT RUN (human H-2/H-5: Vercel preview not deployed yet)` | NOT RUN |
| A9-3 | `python scripts/smoke.py --base-url <prod>` | `NOT RUN (human H-2/H-3/H-5/H-8: production not deployed yet)` | NOT RUN |
| A9-4 | Confirm 1 cron in Vercel dashboard | `NOT RUN (human H-5: Vercel dashboard check pending)` | NOT RUN |
| A9-5 | Rollback rehearsal on preview deployment | `NOT RUN (human H-2/H-5: preview deployment pending)` | NOT RUN |

## 5. Test and coverage results
- `S9-01`..`S9-04` (`tests/unit/test_smoke.py`), `check_rules.py`, `trace_matrix.py --check --all`, and `verify.py --fast --stage 9` pass.
- Live preview/production smoke (`A9-2`, `A9-3`), Vercel cron dashboard (`A9-4`), rollback rehearsal (`A9-5`), and `vercel build` (`H-2`) are `NOT RUN` (human-gated).

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03.11, R-07.5, R-09.3 PASS).

## 7. Decisions (ADRs) and assumptions
- No new ADRs in Stage 9.

## 8. Defects found and fixed
- `F9-01` (Stage 9 review): Increased `duration_s` from `1.2` to `2.0` in `tests/unit/test_hardening.py::test_s8_06_load_smoke_no_5xx_and_429_under_flood` so `summary.total > 15` is deterministic under `--cov` + CPU load.

## 9. Known issues / UNVERIFIED items
- Live Vercel/Supabase production deployment, `smoke.py` against live URLs (`A9-2`..`A9-5`), `vercel build` (`H-2`), and hybrid `eval_test_gate` (`H-4/H-6`) are `NOT RUN`.

## 10. Human actions required next
1. Complete H-2 (`vercel` CLI), H-3 (`jcet-faq-prod` + `0001_init.sql` + Security Advisor + admin user), H-5 (Vercel project + env vars), H-8 (KB approval), and H-4/H-6 (Gate G1 + hybrid embeddings).
2. Run `.\.venv\Scripts\python.exe scripts/seed_faqs.py` against prod, deploy preview & prod, run `smoke.py`, verify 1 cron, rehearse rollback, and tag `v1.0.0`.
3. Complete §9.1 cross-model review on `stage/09-release`.

## 11. Handoff
- **Current state:** Stage 9 release docs, runbook, extended `smoke.py`, and `S9-01`..`S9-04` complete on `stage/09-release`.
- **Next action:** Reviewer runs §9.1 review on `stage/09-release`.
- **Open questions:** Pending H-2, H-3, H-4/H-6, H-5, H-8.
