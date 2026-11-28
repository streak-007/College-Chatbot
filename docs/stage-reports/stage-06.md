# Stage 06 Report — Hybrid Router, Calibration, Chaos Tests

- **Stage:** `06`
- **Branch:** `stage/06-hybrid-router`
- **Status:** `IN REVIEW` (all offline/unit/chaos/coverage/grounding/lint/type/security gates PASS; `eval_test_gate` lexical-only FAIL pending human H-4/H-6 for live Gemini embeddings)

## 1. Summary of Changes
- **Hybrid Router (`jcetbot/core/router.py`):** Implemented full Part 3.4 decision table (`decide_hybrid`), compound query detection (`is_compound`), and `Thresholds` with `tau_sem` and `alpha`.
- **Chat Endpoint (`jcetbot/api/chat.py`, `app.py`):** Wired lexical -> hybrid router -> optional semantic (`EMBEDDER` + `match_faqs` RPC) -> optional grounded composer (`COMPOSER` + `validate_composer_output` fallback to curated answer) with `BudgetGuard`, `CircuitBreaker`, `degraded` flag, and structured JSON logging (`route`, `score`, `llm_used`, `latency_ms`, `degraded`).
- **Embeddings Recorder (`scripts/record_embeddings.py`):** Added fixture recorder (`record_embeddings_fixture`) unit-tested with fake embedder (`tests/unit/test_record_embeddings.py`). Live execution `NOT RUN (human H-4/H-6)`.
- **Evaluation & Grounding (`scripts/eval_retrieval.py`, `scripts/eval_grounding.py`, `data/golden/composer_cases.jsonl`):**
  - Calibrated `data/thresholds.json` on `dev` (`--split dev --tune --gate`): `top1=92.86%`, `top3=100.00%`, `oos_false=0.00%`.
  - Evaluated 32 cases in `data/golden/composer_cases.jsonl` -> `docs/eval/grounding.md`: `32/32` matched expected, `0` grounding violations accepted.
  - Evaluated frozen `test` split (`--split test --gate`, lexical-only) -> `docs/eval/final-test.md`, `docs/eval/test-runs.log`: `top1=76.00%`, `top3=88.00%`, `oos_false=50.00%` (fails Part 7.4 gates `>=90%`, `>=97%`, `<=5%` without hybrid semantic embeddings).
- **Tests (`S6-01`..`S6-11`):** Added router table & compound tests (`tests/unit/test_router.py`), recorder test (`tests/unit/test_record_embeddings.py`), provenance test (`tests/unit/test_eval_retrieval.py`), and chaos/grounding/p95/golden-repro tests (`tests/unit/test_chaos_hybrid.py`).
- **Documentation:** Added `docs/sdd.md`; updated `docs/traceability.md`, `docs/PROGRESS.md`, `CHANGELOG.md`, `docs/rules-checklist.md`.

## 2. Verification Evidence (`R-02.1`)

Command:
```powershell
.\.venv\Scripts\python.exe scripts/verify.py --stage 6
```

Output (last ~25 lines):
```text
trace_matrix: PASS (stage 6)
STEP               STATUS    TIME(s)  DETAIL
------------------------------------------------------------------------
ruff_format        PASS         0.39  137 files already formatted
ruff_check         PASS         0.33  All checks passed!
mypy_strict        PASS         2.48  Success: no issues found in 50 source files
bandit             PASS         1.59
pip_audit          PASS        87.78  No known vulnerabilities found
check_rules        PASS         0.47  check_rules: all checks passed
scan_secrets       PASS         0.50  scan_secrets: clean
validate_kb        PASS         0.64  validate_kb: PASS (facts=53, entries=47, approved=47, categories=12)
pytest             PASS        36.89  jcetbot\store\snapshot.py           36      3     10      3    87%   38, 43, 47
pytest_perf        PASS        11.05  rootdir: D:\MyProjects\College-Chatbot
core_coverage      PASS        39.22  jcetbot\core\semantic.py       19      0      6      0   100%
security_coverage  PASS        34.86  jcetbot\security\ratelimit.py       40      0     14      1    98%   21->17
pytest_e2e         SKIP         0.00  requires --e2e and Stage >= 3
pytest_live        SKIP         0.00  requires --live and Stage >= 4
eval_retrieval     PASS         0.94  eval_retrieval (dev, lexical): top1=92.86%, top3=100.00%, oos_false=0.00%
eval_test_gate     FAIL         1.06  eval_retrieval (test, lexical): top1=76.00%, top3=88.00%, oos_false=50.00%
trace_matrix       PASS         0.33  trace_matrix: PASS (stage 6)
docs_gate          FAIL         0.00  Missing docs/stage-reports/stage-06.md
```
*(Note: `docs/stage-reports/stage-06.md` was created immediately after this run; `eval_test_gate` remains `FAIL` for lexical-only until `GEMINI_API_KEY` is provided under H-4/H-6 to record `tests/fixtures/embeddings.json`.)*

## 3. Acceptance Checks (`A6-1`..`A6-5`)
- **A6-1 (Hybrid router decision table & compound):** PASS (`tests/unit/test_router.py`).
- **A6-2 (Chaos matrix & grounding fallback):** PASS (`tests/unit/test_chaos_hybrid.py`).
- **A6-3 (Grounding report):** PASS (`docs/eval/grounding.md`: 32/32 matched, 0 false accepts).
- **A6-4 (Local p95 < 800 ms & Flask golden repro):** PASS (`pytest_perf` PASS).
- **A6-5 (Live semantic / hybrid test gate):** `NOT RUN (human H-4/H-6)` — `GEMINI_API_KEY` and Gate G1 not yet configured; lexical-only test split scored `76.00% / 88.00% / 50.00%`.
