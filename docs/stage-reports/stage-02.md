# Stage 02 — Core lexical retrieval + evaluation harness

## 1. Summary
- Implemented pure-Python core retrieval modules (`jcetbot/core/{stopwords,normalize,redact,lexical,router}.py`) with zero external ML dependencies.
- Encountered `STOP IF: install size > 150 MB` when `scikit-learn==1.9.1` + `numpy==2.4.6` + transitive deps (`scipy==1.17.1`, `joblib`, `threadpoolctl`) measured **225.29 MB** on `win_amd64`; logged `[B-01]` and resolved per coordinator/human decision in `docs/decisions/0005-scikit-learn-tfidf.md` (`Accepted: Pure-Python TF-IDF`).
- Implemented `scripts/eval_retrieval.py` (`--split dev --tune --gate`), calibrated `data/thresholds.json`, and generated `docs/eval/stage-02-dev.md`.
- Extended `scripts/verify.py` with `core_coverage` (`>= 95%`) and added unit tests `S2-01`..`S2-11`.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-02 | `tests/unit/test_lexical.py` (`S2-03`, `S2-08`) | PASS |
| FR-03 | `tests/unit/test_router.py` (`S2-07`) | PASS |
| FR-10 | `tests/unit/test_lexical.py` (`S2-08`), `tests/unit/test_validate_kb.py` (`S1-02`, `S1-03`) | PASS |
| FR-11 | `tests/unit/test_health.py` (`S0-03`, `S0-04`) | PASS |
| FR-13 | `tests/unit/test_redact.py` (`S2-02`) | PASS |
| NFR-08 | `tests/unit/test_trace_matrix.py` (`S1-08`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `docs/decisions/0005-scikit-learn-tfidf.md`, `docs/BLOCKERS.md` | ADR-0005 (Pure-Python TF-IDF) and resolved `[B-01]` |
| `jcetbot/core/__init__.py`, `stopwords.py`, `normalize.py`, `redact.py`, `lexical.py`, `router.py` | Pure-Python normalization, PII redaction, dual TF-IDF index, and lexical router |
| `data/thresholds.json`, `docs/eval/stage-02-dev.md` | Calibrated dev thresholds with provenance and evaluation report |
| `scripts/eval_retrieval.py`, `scripts/verify.py` | Retrieval evaluation/tuning script and `core_coverage` (`>= 95%`) gate |
| `tests/unit/test_{stopwords,normalize,redact,lexical,router,eval_retrieval}.py` | Stage 2 unit tests (`S2-01`..`S2-11`) |
| `docs/traceability.md`, `docs/PROGRESS.md`, `CHANGELOG.md`, `docs/rules-checklist.md`, `docs/stage-reports/stage-02.md` | Traceability and Stage 2 governance updates |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A2-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 2` | `ruff_format PASS`, `ruff_check PASS`, `mypy_strict PASS`, `bandit PASS`, `pip_audit PASS`, `check_rules PASS`, `scan_secrets PASS`, `validate_kb PASS`, `pytest PASS`, `core_coverage PASS (95.78%)`, `eval_retrieval PASS (top1=92.86%, top3=100.00%, oos_false=0.00%)`, `trace_matrix PASS (stage 2)`, `docs_gate PASS` | PASS |
| A2-2 | `.\.venv\Scripts\python.exe scripts/eval_retrieval.py --split dev --gate` | `eval_retrieval (dev): top1=92.86%, top3=100.00%, oos_false=0.00%` (`docs/eval/stage-02-dev.md`: In-scope Top-1 92.86% >= 80%, Top-3 100.00% >= 92%, OOS false-answer 0.00% <= 10%, Query p95 latency 3.23 ms) | PASS |
| A2-3 | `.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; print(list(json.loads(Path('data/thresholds.json').read_text())['provenance'].keys()))"` | `['date', 'split', 'golden_sha256', 'git_sha', 'grid']` | PASS |
| A2-4 | `.\.venv\Scripts\python.exe -m pytest --cov=jcetbot/core --cov-report=term-missing --cov-fail-under=95 -q` | `TOTAL 185 4 52 6 96%` (`Required test coverage of 95% reached. Total coverage: 95.78%`, `75 passed in 3.61s`) | PASS |
| A2-5 | Measured `scikit-learn==1.9.1` + `numpy==2.4.6` + transitive deps (`scipy==1.17.1`, `joblib`, `threadpoolctl`) in `.venv/Lib/site-packages` | `TOTAL: 225.29 MB` (> 150 MB `STOP IF` threshold → resolved via ADR-0005 pure-Python TF-IDF = **0 MB** added runtime deps) | PASS |

## 5. Test and coverage results
- `75 passed in 3.61s` (`S0-01`..`S0-11` + `S1-01`..`S1-10` + `S2-01`..`S2-11`).
- `jcetbot/core` coverage: **95.78%** (185 statements, 4 missed, 52 branches, 6 partial; gate 95%).

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03.7, R-04.1, R-04.3, R-06.3 PASS).

## 7. Decisions (ADRs) and assumptions
- ADR `0005-scikit-learn-tfidf.md`: Accepted Pure-Python TF-IDF (0 MB extra deps).

## 8. Defects found and fixed
- `S2-09` build latency under `pytest --cov` (`sys.settrace()` overhead) reduced from 358.8 ms to < 150 ms by caching per-word `char_wb` 3–5-grams (`@lru_cache(maxsize=4096)`), using `df.update(counts.keys())`, and multiplying by `inv_norm`.

## 9. Known issues / UNVERIFIED items
- `eval_retrieval` on `test` split is intentionally NOT run in Stage 2 (frozen for Stage 6).

## 10. Human actions required next
- Review `docs/eval/stage-02-dev.md` baseline report.
- Run §9.1 cross-model review on `stage/02-lexical-core`, then squash-merge and tag `v0.02.0`.

## 11. Handoff
- **Current state:** Stage 2 implementation and verification complete on `stage/02-lexical-core`.
- **Next action:** Reviewer runs §9.1 on `stage/02-lexical-core`.
- **Open questions:** Confirm `A-01`, `A-03` (Stage 0) and KB review (Stage 1 / H-8).
