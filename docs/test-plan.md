# Test Plan — JCET Hubballi FAQ Chatbot

## 1. Test Levels
- **Unit (`tests/unit/`):** Offline, deterministic tests covering core retrieval, PII redaction, grounding, security/auth, store repos, and API routes.
- **Integration (`tests/unit/` + Flask `test_client()`):** Full request/response, fuzzing (`>= 1,000` inputs), canary PII/secret checks, chaos matrix, and golden dev parity.
- **End-to-End (`tests/e2e/`, `--e2e`):** Playwright Chromium + `axe-core` accessibility & viewport reflow tests on `/` and `/admin/`.
- **Performance (`scripts/load_smoke.py`, `@pytest.mark.slow`):** Local p95 `< 800 ms`, flood rate-limit `429`, `0` 5xx.
- **Live (`tests/integration/test_db_live.py`, `tests/live/`, `--live`):** Optional smoke tests against live Supabase/Gemini when env vars are configured.

## 2. Entry & Exit Criteria
- **Entry:** Stage code/docs committed on `stage/NN-*` branch; `ruff`, `mypy --strict`, `check_rules.py`, `scan_secrets.py`, `validate_kb.py` clean.
- **Exit:** `python scripts/verify.py --stage N --e2e` passes all offline, coverage (`>= 85%` overall, `>= 95%` core & security), `bandit`, `pip-audit`, `trace_matrix --check --all`, and `docs_gate` checks; any human-gated items (`--live`, `eval_test_gate` hybrid embeddings) explicitly documented.

## 3. Environments & Tools
- Python `3.11.9` (`.venv`) targeting `3.12` (`pyproject.toml`), `pytest`, `pytest-cov`, `mypy --strict`, `ruff`, `bandit`, `pip-audit`, `playwright`, `axe-playwright-python`, `httpx`.

## 4. Risks
- Human-gated credentials (`H-2` Vercel CLI, `H-3` `jcet-faq-dev`, `H-4/H-6` `GEMINI_API_KEY` + Gate G1) defer live Supabase/Gemini/Vercel checks until configured by the human owner.
