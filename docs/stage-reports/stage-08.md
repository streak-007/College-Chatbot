# Stage 08 — Hardening & QA (Security, Privacy, Accessibility, Performance, Traceability)

## 1. Summary
- Produced `docs/security.md` (assets, trust boundaries, STRIDE-lite threat model, OWASP ASVS-L1 checklist) and `docs/privacy.md` (data inventory, Gemini disclosure, UI notice, retention/incident steps, DPDP Act under-18 note).
- Extended `scripts/scan_secrets.py` with `--history` (full git commit patch scan) and `scripts/trace_matrix.py` with `--all` (verifying 100% FR/NFR coverage: `0` missing requirements).
- Added `scripts/load_smoke.py` (`asyncio` + `httpx`) and `tests/unit/test_hardening.py` (`S8-01`..`S8-08`: strict CSP/headers, `1,000` seeded fuzz inputs never 5xx, canary secret/phone/email never logged/stored, route inventory snapshot, traceability, load smoke, UI privacy notice).
- Added `tests/e2e/test_hardening_e2e.py` (`S8-09`: `axe-core`, 200% zoom reflow at `640px`, `prefers-reduced-motion`) and produced `docs/test-plan.md` + `docs/test-report.md`.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-13, NFR-04 | `tests/unit/test_hardening.py` (`S8-03`, `S8-07`) | PASS |
| FR-14, NFR-06 | `tests/e2e/test_hardening_e2e.py` (`S8-09`) | PASS |
| NFR-01 | `tests/unit/test_hardening.py` (`S8-06`: `scripts/load_smoke.py`) | PASS |
| NFR-03 | `tests/unit/test_hardening.py` (`S8-01`, `S8-02`, `S8-04`), `tests/unit/test_admin.py` (`S8-10`) | PASS |
| NFR-08, NFR-09, NFR-10 | `tests/unit/test_hardening.py` (`S8-05`, `S8-07`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `docs/security.md`, `docs/privacy.md`, `docs/test-plan.md`, `docs/test-report.md` | Security/ASVS-L1 audit, privacy/DPDP doc, test plan, test report + defect log |
| `scripts/load_smoke.py`, `scripts/scan_secrets.py`, `scripts/trace_matrix.py` | Async load smoke, `--history` secret scan, `--all` traceability check |
| `tests/unit/test_hardening.py`, `tests/e2e/test_hardening_e2e.py` | Stage 8 hardening, fuzz, canary, load smoke, and axe/reflow E2E tests (`S8-01`..`S8-09`) |
| `docs/{traceability,PROGRESS,rules-checklist}.md`, `CHANGELOG.md`, `docs/stage-reports/stage-08.md` | Full traceability, progress, changelog, Stage 8 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A8-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 8 --e2e` | `ruff_format PASS`, `ruff_check PASS`, `mypy_strict PASS`, `bandit PASS`, `pip_audit PASS`, `check_rules PASS`, `scan_secrets PASS`, `validate_kb PASS`, `pytest PASS`, `pytest_perf PASS`, `core_coverage PASS`, `security_coverage PASS`, `pytest_e2e PASS`, `eval_retrieval PASS`, `trace_matrix PASS`, `docs_gate PASS`; `eval_test_gate FAIL (lexical-only pending H-4/H-6)` | PARTIAL (blocked on H-4/H-6) |
| A8-2 | `docs/security.md` + `.\.venv\Scripts\python.exe scripts/scan_secrets.py --history` | `scan_secrets: clean`; ASVS-L1 rows PASS (`Live RLS` `NOT RUN` pending H-3) | PASS (offline) |
| A8-3 | `.\.venv\Scripts\python.exe scripts/trace_matrix.py --write --check --all` | `trace_matrix: PASS (all)` — 0 requirements without tests | PASS |
| A8-4 | `tests/unit/test_hardening.py::test_s8_06_load_smoke_no_5xx_and_429_under_flood` | `0` 5xx, `429` under flood, `p95 < 800 ms` | PASS |
| A8-5 | Local runtime footprint check (`vercel build` `NOT RUN` — human H-2) | Dependencies well below `350 MB` (`google-genai` `39.75 MB`, pure-Python TF-IDF `0 MB`) | PARTIAL (H-2 pending) |
| A8-6 | `docs/test-report.md` §5 | Defect log (`DEF-01`) + regression test recorded | PASS |

## 5. Test and coverage results
- All unit, fuzz (`1,000` inputs), canary, load smoke, Playwright + `axe-core` E2E, `bandit`, `pip-audit`, `core_coverage` (`>=95%`), `security_coverage` (`>=95%`), and `trace_matrix --check --all` pass.
- `vercel build` (`H-2`), live RLS re-verify (`H-3`), manual screen-reader/real-phone checks, and `eval_test_gate` hybrid embeddings (`H-4/H-6`) are `NOT RUN` (human-gated).

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03, R-06, R-11 PASS).

## 7. Decisions (ADRs) and assumptions
- No new ADRs in Stage 8.

## 8. Defects found and fixed
- `DEF-01` (Stage 7): Fixed DOM detachment race on Admin table Edit button during live search filtering (`data-slug` attribute + regression E2E test).
- `F8-01` (Stage 8 review): Fixed `test_s8_06_load_smoke_no_5xx_and_429_under_flood` running `asyncio.run` on the main thread after Playwright's sync loop by executing `asyncio.run` in a `ThreadPoolExecutor` with `_AsyncWSGITransport`.

## 9. Known issues / UNVERIFIED items
- Live RLS re-verify (`H-3`), `vercel build` (`H-2`), manual screen-reader/real-phone checks, and hybrid `eval_test_gate` (`H-4/H-6`) are `NOT RUN`.

## 10. Human actions required next
- Run manual screen-reader (NVDA/VoiceOver/TalkBack) and real-phone checks (`docs/test-report.md`).
- Complete H-2 (`vercel build`), H-3 (`jcet-faq-dev` live RLS check), and H-4/H-6 (`GEMINI_API_KEY` + Gate G1).
- Complete §9.1 cross-model review (with `--e2e`) on `stage/08-hardening`, then squash-merge and tag `v0.08.0`.

## 11. Handoff
- **Current state:** Stage 8 hardening audits, tests, load smoke, and full traceability complete on `stage/08-hardening`.
- **Next action:** Reviewer runs §9.1 review (with `--e2e`) on `stage/08-hardening`.
- **Open questions:** Pending H-2, H-3, H-4/H-6, and manual accessibility checks.
