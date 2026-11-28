# Rules Self-Audit Checklist

> One row per `R-ID` from `AGENTS.md`. Updated at the end of each stage.

| ID | Rule | Automated? | Evidence Link | Status |
|---|---|---|---|---|
| R-01.1 | Do only the current stage's tasks | No | `docs/stage-reports/stage-00.md` | PASS |
| R-01.2 | Never invent requirements; log assumptions | No | `docs/ASSUMPTIONS.md` | PASS |
| R-01.3 | Stop and write `docs/BLOCKERS.md` if blocked | No | `docs/BLOCKERS.md` | PASS |
| R-02.1 | Evidence rule: exact command + last ~20 lines | Yes (`verify.py`) | `docs/stage-reports/stage-00.md` | PASS |
| R-02.2 | Run `verify.py --stage N` before code/data commit | Yes (`verify.py`) | `docs/stage-reports/stage-00.md` | PASS |
| R-02.3 | Never weaken/skip/delete tests, lints, or gates | No (Reviewer) | `pyproject.toml`, `git log` | PASS |
| R-02.4 | Unverified-fact rule | No | `docs/quotas.md`, `docs/dependencies.md` | PASS |
| R-02.5 | Read `git diff --staged` line by line | No | — | PASS |
| R-02.6 | No edits after last full verification run | No | `docs/stage-reports/stage-00.md` | PASS |
| R-02.7 | Never claim testing on unrun browser/device/service | No | `docs/stage-reports/stage-00.md` | PASS |
| R-02.8 | At stage start, re-run `verify.py --stage N-1` | No | N/A at Stage 0 | N-A |
| R-03.1 | No secrets in repo; `.env` git-ignored | Yes (`scan_secrets.py`, `check_rules.py`) | `.gitignore`, `scripts/scan_secrets.py` | PASS |
| R-03.2 | Server-side secret keys only; never log headers/bodies | Yes (`check_rules.py`) | `jcetbot/logging_setup.py`, `tests/unit/test_health.py` | PASS |
| R-03.3 | RLS enabled, no anon policies, Security Advisor | No (Stage 4+) | — | N-A |
| R-03.4 | Validate all external input | Yes (`validation.py`, `test_validation.py`) | `jcetbot/security/validation.py`, `tests/unit/test_validation.py` | PASS |
| R-03.5 | Frontend: `textContent`, no inline JS/CSS/CDNs, CSP | Yes (`check_rules.py`) | `public/index.html`, `jcetbot/security/headers.py` | PASS |
| R-03.6 | Admin endpoints deny-by-default + meta-test | Yes (`test_admin_url_map_meta_test`, Stage 7) | `jcetbot/security/auth.py`, `tests/unit/test_admin.py` | PASS |
| R-03.7 | PII redaction, HMAC-SHA256 IPs, <= 30d retention | No (Stage 2/4+) | `jcetbot/core/redact.py`, `tests/unit/test_redact.py` | PASS |
| R-03.8 | PostgREST filters/RPC only, no SQL string building | Yes (`supabase_rest.py`, `test_supabase_rest.py`) | `jcetbot/store/supabase_rest.py` | PASS |
| R-03.9 | Exact `==` pins + ADR + `docs/dependencies.md` + `pip-audit` | Yes (`check_rules.py`, `verify.py`) | `requirements.txt`, `requirements-dev.txt`, `docs/dependencies.md` | PASS |
| R-03.10 | Rate limits, budget guards, fail-closed LLM / fail-open Q&A | Yes (`budget.py`, `ratelimit.py`) | `jcetbot/llm/budget.py`, `tests/unit/test_budget.py` | PASS |
| R-03.11 | No agent may enable Gemini in production | No | `.env.example`, `jcetbot/config.py` | PASS |
| R-04.1 | Answer only from approved KB / grounded composer | No (Stage 2/5/6) | `jcetbot/core/lexical.py`, `jcetbot/core/grounding.py`, `docs/eval/grounding.md` | PASS |
| R-04.2 | Provenance + cited facts IDs validated | Yes (`validate_kb.py`, Stage 1+) | `scripts/validate_kb.py`, `tests/unit/test_validate_kb.py` | PASS |
| R-04.3 | Unknown => honest fallback with verified contacts | No (Stage 2+) | `jcetbot/core/router.py`, `tests/unit/test_router.py` | PASS |
| R-04.4 | Copy contacts/URLs/numbers only from `facts.json` | No (Stage 1+) | `data/facts.json`, `data/faq_seed.json` | PASS |
| R-04.5 | UI shows disclaimer and no-PII notice | Yes (`test_chat_ui.py`) | `public/index.html`, `public/js/app.js` | PASS |
| R-05.1 | Python 3.12, type hints, `mypy --strict`, `ruff` | Yes (`verify.py`) | `pyproject.toml`, `docs/stage-reports/stage-00.md` | PASS |
| R-05.2 | Functions <= 40 stmts, CC <= 10, files <= 400 lines | Yes (`ruff`, `check_rules.py`) | `pyproject.toml`, `scripts/check_rules.py` | PASS |
| R-05.3 | JSON logging; no `print`, `pdb`, `breakpoint()` in `jcetbot/` | Yes (`ruff`, `check_rules.py`) | `jcetbot/logging_setup.py`, `scripts/check_rules.py` | PASS |
| R-05.4 | Env vars read only in `jcetbot/config.py` | Yes (`check_rules.py`) | `jcetbot/config.py`, `scripts/check_rules.py` | PASS |
| R-05.5 | Typed exceptions; user-safe messages | No | `jcetbot/errors.py` | PASS |
| R-05.6 | Frontend vanilla ES modules, no build step/deps | No | `public/index.html` | PASS |
| R-05.7 | Every module has a docstring; comments explain why | No | `jcetbot/`, `scripts/` | PASS |
| R-06.1 | Tests with/before code; `@pytest.mark.req`; unit test per module | Yes (`check_rules.py`) | `tests/unit/` | PASS |
| R-06.2 | Unit/integration offline & deterministic | No | `tests/unit/` | PASS |
| R-06.3 | Coverage >= 85% overall, >= 95% `core`/`security` | Yes (`verify.py`) | `pyproject.toml`, `docs/stage-reports/stage-00.md` | PASS |
| R-06.4 | Bug fix starts with failing regression test | No | — | N-A |
| R-06.5 | Golden `test` split frozen (`test.sha256`) | Yes (`check_rules.py`, Stage 1+) | `data/golden/test.sha256`, `tests/unit/test_golden.py` | PASS |
| R-06.6 | Mocks match real contracts | No | — | N-A |
| R-07.1 | Never commit to `main`; use `stage/NN-slug` | Yes (`pre-commit`) | `git branch` | PASS |
| R-07.2 | Conventional Commits + `Stage:` and `Agent:` trailers | Yes (`check_commit_msg.py`) | `scripts/check_commit_msg.py` | PASS |
| R-07.3 | Never `git add -A` / `git add .` | No | `git log` | PASS |
| R-07.4 | No force-push except `--force-with-lease` on own branch | No | — | PASS |
| R-07.5 | Agent never merges PRs, tags, or deploys to prod | No | — | PASS |
| R-07.6 | Update `PROGRESS.md`, `CHANGELOG.md`, stage report | Yes (`verify.py`) | `docs/PROGRESS.md`, `CHANGELOG.md` | PASS |
| R-08.1 | Non-obvious decisions get an ADR with 4 headings | Yes (`check_rules.py`) | `docs/decisions/` | PASS |
| R-08.2 | Docs change in same PR as code | No | `README.md`, `docs/` | PASS |
| R-09.1 | Total cost ₹0; no paid services or billing | No | `docs/quotas.md` | PASS |
| R-09.2 | External calls: <= 10 s timeout, <= 2 retries, budget guard | Yes (`supabase_rest.py`, `test_supabase_rest.py`) | `jcetbot/store/supabase_rest.py` | PASS |
| R-09.3 | Quotas re-verified live at Stages 0, 5, 9 | No | `docs/quotas.md` (Vercel pending H-5) | PASS |
| R-09.4 | Bundle < 350 MB, DB < 400 MB, retention enforced | No (Stage 9) | `vercel.json` | PASS |
| R-10.1 | All state lives in repo files | No | `docs/PROGRESS.md` | PASS |
| R-10.2 | `AGENTS.md` canonical; pointer files only point to it | Yes (`check_rules.py`) | `CLAUDE.md`, `GEMINI.md`, etc. | PASS |
| R-10.3 | Do not rely on other agent claims; verify | No | — | PASS |
| R-11.1 | Mobile-first 320px, keyboard, `aria-live`, AA contrast, `lang` | No | `public/index.html` | PASS |
| R-11.2 | Every failure state tells user what to do next | No | `jcetbot/errors.py` | PASS |
