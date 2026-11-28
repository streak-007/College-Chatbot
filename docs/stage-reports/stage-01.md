# Stage 01 — Requirements, KB schema, seed knowledge base, golden sets

## 1. Summary
- Created `docs/srs.md` (actors, use cases UC-01..UC-04, constraints, FR-01..FR-14, NFR-01..NFR-10) and `docs/db.md`.
- Extracted `data/facts.json` (42 facts + 11 known-unknowns verbatim from Appendix A) and `supabase/migrations/0001_init.sql` (verbatim from Appendix B).
- Created `data/schema/faq.schema.json` (Draft 2020-12), `data/faq_seed.json` (47 approved entries covering all 12 categories), and `data/synonyms.json`.
- Created frozen golden sets (`data/golden/dev.jsonl` 62 items, `test.jsonl` 32 items + `test.sha256`, `adversarial.jsonl` 16 items).
- Built `scripts/validate_kb.py`, `scripts/trace_matrix.py`, `docs/traceability.md`, extended `scripts/check_rules.py` (R-06.5), and added `S1-01`..`S1-10` unit tests.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-10 | `tests/unit/test_validate_kb.py` (`S1-02`, `S1-03`) | PASS |
| FR-11 | `tests/unit/test_health.py` (`S0-03`, `S0-04`) | PASS |
| NFR-08 | `tests/unit/test_trace_matrix.py` (`S1-08`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `docs/srs.md`, `docs/db.md`, `docs/traceability.md` | SRS, DB design, requirement traceability matrix |
| `data/facts.json`, `data/schema/faq.schema.json`, `data/faq_seed.json`, `data/synonyms.json` | Verbatim fact sheet, FAQ schema, 47 approved FAQs, synonyms |
| `supabase/migrations/0001_init.sql` | Verbatim Supabase Postgres + pgvector + RLS migration |
| `data/golden/dev.jsonl`, `data/golden/test.jsonl`, `data/golden/test.sha256`, `data/golden/adversarial.jsonl` | Golden evaluation splits and frozen test checksum |
| `scripts/validate_kb.py`, `scripts/trace_matrix.py`, `scripts/check_rules.py` | KB/grounding/leakage validator, traceability generator, R-06.5 check |
| `tests/unit/test_validate_kb.py`, `tests/unit/test_golden.py`, `tests/unit/test_trace_matrix.py`, `tests/unit/test_sql_migration.py` | Stage 1 unit tests (`S1-01`..`S1-10`) |
| `requirements-dev.txt`, `docs/dependencies.md` | Pinned `types-jsonschema==4.26.0.20261006` for `mypy --strict` |
| `docs/PROGRESS.md`, `CHANGELOG.md`, `docs/rules-checklist.md`, `docs/stage-reports/stage-01.md` | Stage 1 governance updates and report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A1-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 1` | `ruff_format PASS`, `ruff_check PASS`, `mypy_strict PASS`, `bandit PASS`, `pip_audit PASS`, `check_rules PASS`, `scan_secrets PASS`, `validate_kb PASS (facts=53, entries=47, approved=47, categories=12)`, `pytest PASS (45 passed, 95.24% cov)`, `trace_matrix PASS (stage 1)`, `docs_gate PASS` | PASS |
| A1-2 | `.\.venv\Scripts\python.exe scripts/validate_kb.py` | `validate_kb: PASS (facts=53, entries=47, approved=47, categories=12)` | PASS |
| A1-3 | `.\.venv\Scripts\python.exe -c "import hashlib; from pathlib import Path; h = hashlib.sha256(Path('data/golden/test.jsonl').read_bytes()).hexdigest(); s = Path('data/golden/test.sha256').read_text().strip(); print('sha256_match:', h == s, h)"` | `sha256_match: True 692c9c3376d937e7fc137d49b2c7fb289b6e0ebf09d3165daadce1a6c7f1fbe7` | PASS |
| A1-4 | `.\.venv\Scripts\python.exe -c "import re; from pathlib import Path; srs = Path('docs/srs.md').read_text(encoding='utf-8'); frs = sorted(set(re.findall(r'\bFR-\d{2}\b', srs))); nfrs = sorted(set(re.findall(r'\bNFR-\d{2}\b', srs))); print('FRs:', len(frs), frs[0], '..', frs[-1]); print('NFRs:', len(nfrs), nfrs[0], '..', nfrs[-1])"` | `FRs: 14 FR-01 .. FR-14`<br>`NFRs: 10 NFR-01 .. NFR-10` | PASS |
| A1-5 | `.\.venv\Scripts\python.exe scripts/validate_kb.py --print-grounded` | 34 grounded entries printed (`about-jcet-overview \| facts=['F-01'] \| tokens=['2017']` ... `policy-bonafide-unknown \| facts=['KU-05', 'F-03', 'F-04'] \| tokens=['contactus@jcethbl.edu.in', '27', '2026', '0836-2002117']`), `validate_kb: PASS (facts=53, entries=47, approved=47, categories=12)` | PASS |

## 5. Test and coverage results
- `45 passed in 2.30s` (`S0-01`..`S0-11` + `S1-01`..`S1-10`).
- Overall `jcetbot/` coverage: **95.24%** (140 statements, 4 missed, 28 branches, 4 partial; gate 85%).

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-04.2, R-04.4, R-06.5 marked PASS for Stage 1).

## 7. Decisions (ADRs) and assumptions
- Added `types-jsonschema==4.26.0.20261006` to `requirements-dev.txt` and `docs/dependencies.md` (dev-only stub package per MASTER_PLAN §7.3).
- No changes to `supabase/migrations/0001_init.sql` or `data/facts.json` vs Appendices B and A.

## 8. Defects found and fixed
- None in runtime code; refactored `scripts/validate_kb.py` with `_ValidationState` dataclass to satisfy `ruff` `C901`/`PLR0912`/`PLR0913`/`PLR0915`.

## 9. Known issues / UNVERIFIED items
- Website inconsistencies from Appendix A.4 (e.g. PIN 580031 vs 580032, placement PDFs) remain flagged for college office confirmation (H-8).
- `0001_init.sql` has not yet been applied to a live Supabase project (scheduled for Stage 4 / H-3).

## 10. Human actions required next
- Review every answer in `data/faq_seed.json` (first approver, H-8) and spot-check 20% of golden items.
- Confirm open questions in `docs/ASSUMPTIONS.md`.
- Send Appendix A.4 discrepancy list to college office when convenient.
- Run §9.1 cross-model review on `stage/01-requirements-kb`, then squash-merge and tag `v0.01.0`.

## 11. Handoff
- **Current state:** Stage 1 implementation and verification complete on `stage/01-requirements-kb`.
- **Next action:** Reviewer runs §9.1 on `stage/01-requirements-kb`.
- **Open questions:** Confirm `data/faq_seed.json` wording and `docs/ASSUMPTIONS.md`.
