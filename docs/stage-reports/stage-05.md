# Stage 05 — Gemini adapter, embeddings, grounded composer (flag-gated)

## 1. Summary
- Pinned `google-genai==3.6.1` (`39.75 MB` incl. transitive deps) via ADR `0007-google-genai-sdk.md` and `docs/dependencies.md`, and verified SDK API shapes in `docs/llm.md`.
- Aligned `jcetbot/config.py` and `.env.example` with Appendix C Gemini env vars; all `GEMINI_*` flags default to `false` (R-03.11).
- Implemented `jcetbot/llm/{base,gemini,prompts,budget}.py` (`NullProvider`, `GeminiAdapter` with `<= 8 s` timeout, `<= 2` retries, fallback chain, `CircuitBreaker`, L2-normalized embeddings, fail-closed `BudgetGuard`).
- Implemented `jcetbot/core/{grounding,semantic}.py` (`validate_composer_output`, `semantic_search`, `combine_scores`), `scripts/list_gemini_models.py`, and `scripts/embed_faqs.py`.
- Added offline tests `S5-01`..`S5-10` (incl. 20-case grounding table & `adversarial.jsonl` corpus); live tests `S5-11`..`S5-12` / `A5-2` / `A5-5` are `NOT RUN` (H-4/H-6: `GEMINI_API_KEY` / `ADR-0003` `OPEN`).

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-07 | `tests/unit/test_grounding.py` (`S5-06`), `tests/unit/test_semantic.py` (`S5-08`) | PASS |
| NFR-05 | `tests/unit/test_grounding.py` (`S5-06`), `tests/unit/test_prompts.py` (`S5-07`) | PASS |
| NFR-07 | `tests/unit/test_budget.py` (`S5-05`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `requirements.txt`, `requirements-dev.txt`, `docs/dependencies.md`, `docs/decisions/0007-google-genai-sdk.md` | Pinned `google-genai==3.6.1` (39.75 MB) and ADR-0007 |
| `docs/llm.md`, `jcetbot/config.py`, `.env.example`, `tests/unit/test_config.py` | Verified SDK docs and Appendix C Gemini config |
| `jcetbot/llm/{__init__,base,gemini,prompts,budget}.py` | Protocols, `NullProvider`, `GeminiAdapter`, Appendix D prompts, `BudgetGuard` |
| `jcetbot/core/{grounding,semantic}.py` | Grounding validator and pgvector semantic search / score combiner |
| `scripts/{list_gemini_models,embed_faqs}.py` | Model listing and KB-only FAQ embedding script |
| `tests/unit/test_{base,gemini,budget,grounding,prompts,semantic,embed_faqs}.py`, `tests/live/test_gemini_live.py` | Offline tests (`S5-01`..`S5-10`) and `--live` smoke tests (`S5-11`, `S5-12`) |
| `docs/{traceability,PROGRESS,rules-checklist}.md`, `CHANGELOG.md`, `docs/stage-reports/stage-05.md` | Updated traceability and Stage 5 report |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A5-1 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 5` | All applicable steps PASS (`ruff_format`, `ruff_check`, `mypy_strict`, `bandit`, `pip_audit`, `check_rules`, `scan_secrets`, `validate_kb`, `pytest`, `pytest_perf`, `core_coverage`, `security_coverage`, `eval_retrieval`, `trace_matrix`, `docs_gate`) | PASS |
| A5-2 | `.\.venv\Scripts\python.exe scripts/verify.py --stage 5 --live` | `NOT RUN (human H-4/H-6: GEMINI_API_KEY / ADR-0003 ACCEPTED not configured yet)` | NOT RUN |
| A5-3 | `docs/llm.md` | Lists verified SDK shapes (`Client.models.*`, `EmbedContentConfig`, `GenerateContentConfig`) vs `UNVERIFIED` live model IDs/quotas | PASS |
| A5-4 | `.env.example` | `GEMINI_EMBEDDINGS_ENABLED=false`, `GEMINI_GENERATION_ENABLED=false` | PASS |
| A5-5 | Total live calls made in Stage 5 | `0` live calls (`NOT RUN` — H-4/H-6 pending) | NOT RUN |

## 5. Test and coverage results
- Offline tests pass (`>= 85%` overall, `>= 95%` `jcetbot/core`, `>= 95%` `jcetbot/security`).
- Live tests (`S5-11`, `S5-12`) `NOT RUN` until H-4/H-6.

## 6. Rules self-audit
See `docs/rules-checklist.md` (R-03.10, R-03.11 PASS).

## 7. Decisions (ADRs) and assumptions
- ADR `0007-google-genai-sdk.md`: Accepted `google-genai==3.6.1` (39.75 MB).
- ADR `0003-gemini-terms-gate.md`: Remains `OPEN` pending human H-6.

## 8. Defects found and fixed
- None in runtime code.

## 9. Known issues / UNVERIFIED items
- Live Gemini model IDs, RPM/TPM/RPD quotas, and live smoke tests (`S5-11`, `S5-12`, `A5-2`, `A5-5`) are `NOT RUN` until human completes H-4/H-6.

## 10. Human actions required next
- Decide Gate G1 in `docs/decisions/0003-gemini-terms-gate.md` (H-6) and set `GEMINI_API_KEY` in local `.env` if testing live (H-4, no billing).
- Run `python scripts/list_gemini_models.py` and `python scripts/verify.py --stage 5 --live`.
- Run §9.1 cross-model review on `stage/05-gemini`, then squash-merge and tag `v0.05.0`.

## 11. Handoff
- **Current state:** Stage 5 offline implementation and verification complete on `stage/05-gemini`.
- **Next action:** Reviewer runs §9.1 on `stage/05-gemini`.
- **Open questions:** Pending H-4/H-6 (`ADR-0003` Gate G1).
