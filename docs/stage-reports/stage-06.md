# Stage 06 — Hybrid Router, Calibration, Chaos Tests

## 1. Summary
- Implemented full Part 3.4 hybrid router (`decide_hybrid`, `is_compound`, `Thresholds` with `tau_sem=0.45`, `alpha=0.6`) in `jcetbot/core/router.py` and wired `jcetbot/api/chat.py` + `app.py` with `EMBEDDER`, `COMPOSER`, `BudgetGuard`, `CircuitBreaker`, grounding validator fallback to top-1 curated answer, `degraded` flag, and structured JSON logging.
- Added `scripts/record_embeddings.py` (`record_embeddings_fixture`) unit-tested offline with a fake embedder; live recording is `NOT RUN (human H-4/H-6)`.
- Extended `scripts/eval_retrieval.py` (`--variant lexical|hybrid`, `--fixtures`, `--tune` dev-only, `--split test --gate` -> `docs/eval/final-test.md` + `docs/eval/test-runs.log`) and `scripts/eval_grounding.py` (`--grounding-report` -> `docs/eval/grounding.md` over 32 cases in `data/golden/composer_cases.jsonl`: `32/32` matched, `0` false accepts).
- Calibrated `data/thresholds.json` on `dev` (`92.86%` top-1, `100.00%` top-3, `0.00%` OOS false-answer). Evaluated frozen `test` split lexical-only (`76.00%` top-1, `88.00%` top-3, `50.00%` OOS false-answer; `EVAL GATE FAILED` pending H-4/H-6 hybrid embeddings).
- Added `S6-01`..`S6-11` unit/chaos/performance tests, `docs/sdd.md`, `docs/traceability.md`, `docs/PROGRESS.md`, `CHANGELOG.md`, and `docs/rules-checklist.md`.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-03 | `tests/unit/test_router.py` (`S6-01`, `S6-02`), `tests/unit/test_chaos_hybrid.py` (`S6-03`, `S6-07`, `S6-11`) | PASS |
| FR-04 | `tests/unit/test_chaos_hybrid.py` (`S6-08`) | PASS |
| FR-05 | `tests/unit/test_router.py` (`S6-01`), `tests/unit/test_record_embeddings.py`, `tests/unit/test_chaos_hybrid.py` (`S6-03`, `S6-04`) | PASS |
| FR-06 | `tests/unit/test_chaos_hybrid.py` (`S6-06`), `docs/eval/grounding.md` (`32/32`) | PASS |
| NFR-01 | `tests/unit/test_chaos_hybrid.py` (`S6-10`: local p95 < 800 ms) | PASS |
| NFR-02 | `tests/unit/test_chaos_hybrid.py` (`S6-04`, `S6-05`: Part 3.7 chaos matrix) | PASS |
| NFR-05 | `tests/unit/test_eval_retrieval.py` (`S6-09`: `--tune` refuses `test`, provenance) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `jcetbot/core/router.py`, `jcetbot/api/chat.py`, `app.py` | Part 3.4 hybrid router, `is_compound`, wired `/api/chat` with `BudgetGuard`, `CircuitBreaker`, grounding fallback |
| `scripts/record_embeddings.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py`, `scripts/verify.py` | Fixture recorder, hybrid/test eval + `eval_test_gate`, grounding report |
| `data/golden/composer_cases.jsonl`, `data/thresholds.json` | 32 composer grounding cases; dev-calibrated thresholds (`tau_direct=0.32`, `tau_sem=0.45`, `tau_suggest=0.12`, `delta=0.02`, `lambda_weight=0.5`, `alpha=0.6`) |
| `tests/unit/test_{router,record_embeddings,eval_retrieval,chaos_hybrid}.py` | Stage 6 unit, recorder, provenance, chaos matrix, p95 latency, and Flask golden tests (`S6-01`..`S6-11`) |
| `docs/sdd.md`, `docs/eval/{stage-02-dev,final-test,grounding}.md`, `docs/eval/test-runs.log`, `.gitignore` | Architecture/SDD, eval reports, tracked `test-runs.log` |
| `docs/{traceability,PROGRESS,rules-checklist}.md`, `CHANGELOG.md`, `docs/stage-reports/stage-06.md` | Traceability, progress, changelog, Stage 6 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A6-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 6` | `ruff_format PASS`, `ruff_check PASS`, `mypy_strict PASS`, `bandit PASS`, `pip_audit PASS`, `check_rules PASS`, `scan_secrets PASS`, `validate_kb PASS`, `pytest PASS`, `pytest_perf PASS`, `core_coverage PASS`, `security_coverage PASS`, `eval_retrieval PASS (92.86%/100.00%/0.00%)`, `trace_matrix PASS`, `docs_gate PASS`; `eval_test_gate FAIL (lexical-only 76.00%/88.00%/50.00%)` | PARTIAL (blocked on H-4/H-6) |
| A6-2 | `.\.venv\Scripts\python.exe scripts/eval_retrieval.py --grounding-report` | `grounding_report: matched=32, false_accepts=0` (`docs/eval/grounding.md`) | PASS |
| A6-3 | `.\.venv\Scripts\python.exe scripts/eval_retrieval.py --split test --gate` | `eval_retrieval (test, lexical): top1=76.00%, top3=88.00%, oos_false=50.00%` / `EVAL GATE FAILED`; `docs/eval/test-runs.log` `thresholds_sha256` matches `data/thresholds.json` | FAIL (lexical-only; hybrid pending H-4/H-6) |
| A6-4 | `.\.venv\Scripts\python.exe -m pytest -m slow` | `pytest_perf PASS` (200 local requests p95 < 800 ms) | PASS |
| A6-5 | `.\.venv\Scripts\python.exe scripts/record_embeddings.py` | `NOT RUN (human H-4/H-6: GEMINI_API_KEY / ADR-0003 ACCEPTED not configured yet)` | NOT RUN |

## 5. Test and coverage results
- `pytest`: PASS (all unit, chaos, and `@pytest.mark.slow` p95 tests pass).
- `core_coverage`: PASS (`>= 95%` on `jcetbot/core`).
- `security_coverage`: PASS (`>= 95%` on `jcetbot/security`).
- `eval_retrieval (dev, lexical)`: PASS (`top1=92.86%`, `top3=100.00%`, `oos_false=0.00%`).
- `eval_test_gate (test, lexical)`: FAIL (`top1=76.00%`, `top3=88.00%`, `oos_false=50.00%` vs `>=90%`, `>=97%`, `<=5%`) because live Gemini embeddings (`tests/fixtures/embeddings.json`) require human H-4/H-6.

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-02.3, R-03.10, R-03.11, R-04.1, R-06.5 PASS).

## 7. Decisions (ADRs) and assumptions
- No new ADRs in Stage 6; relies on ADR-0003 (`OPEN` pending H-6), ADR-0005, and ADR-0007.

## 8. Defects found and fixed
- Fixed Stage 6 review findings F6-01 (rewrote `docs/stage-reports/stage-06.md` with §9.2 11 headings) and F6-02 (un-ignored `docs/eval/test-runs.log` in `.gitignore` and committed fresh `thresholds_sha256` run).

## 9. Known issues / UNVERIFIED items
- Frozen `test` split lexical-only (`76.00%/88.00%/50.00%`) fails Part 7.4 gates (`90%/97%/5%`); live `scripts/record_embeddings.py` and `--variant hybrid --fixtures` evaluation are `NOT RUN` until human completes H-4/H-6.

## 10. Human actions required next
- Decide Gate G1 (`docs/decisions/0003-gemini-terms-gate.md`, H-6) and set `GEMINI_API_KEY` in local `.env` (H-4).
- Run `python scripts/record_embeddings.py` to generate `tests/fixtures/embeddings.json`, then run `python scripts/eval_retrieval.py --split test --variant hybrid --fixtures tests/fixtures/embeddings.json --gate`.
- Complete §9.1 cross-model review on `stage/06-hybrid-router`, then squash-merge and tag `v0.06.0`.

## 11. Handoff
- **Current state:** Stage 6 code, tests, chaos matrix, grounding report, SDD, and offline verification complete on `stage/06-hybrid-router`; `eval_test_gate` awaits H-4/H-6 hybrid embeddings.
- **Next action:** Reviewer runs §9.1 on `stage/06-hybrid-router`.
- **Open questions:** Pending H-4/H-6 (`GEMINI_API_KEY` + Gate G1).
