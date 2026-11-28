# Stage 00 — Governance, scaffold, and walking-skeleton deploy

## 1. Summary
- Built Stage 0 governance (`AGENTS.md`, pointer files, hygiene files, ADRs 0001–0004, `docs/` skeleton).
- Implemented verification scripts (`verify.py`, `check_rules.py`, `scan_secrets.py`, `check_commit_msg.py`, `current_stage.py`, `smoke.py`) with unit tests.
- Implemented minimal Flask walking skeleton (`app.py`, `jcetbot/config.py`, `jcetbot/logging_setup.py`, `jcetbot/errors.py`, `jcetbot/security/headers.py`, `jcetbot/api/health.py`), `vercel.json`, and `public/index.html` placeholder.
- Deviation noted in `docs/ASSUMPTIONS.md` (A-02): local `.venv` uses Python 3.11.9 while `.python-version` and `pyproject.toml` target `3.12` per spec.

## 2. Requirements covered
| Req ID | Tests (IDs) | Result |
|---|---|---|
| FR-11 | `tests/unit/test_health.py` (`S0-03`, `S0-04`) | PASS |

## 3. Files added/changed
| Path | Purpose |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/00-project.mdc` | Canonical rules and tool pointers |
| `.gitignore`, `.gitattributes`, `.editorconfig`, `CODEOWNERS`, `.github/dependabot.yml`, `.github/pull_request_template.md`, `LICENSE`, `README.md`, `.env.example` | Repository hygiene and docs |
| `.python-version`, `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `docs/dependencies.md` | Toolchain and pinned dependencies |
| `docs/PROGRESS.md`, `docs/ASSUMPTIONS.md`, `docs/BLOCKERS.md`, `docs/rules-checklist.md`, `docs/quotas.md`, `docs/decisions/0001..0004.md`, `CHANGELOG.md` | Governance docs and ADRs |
| `scripts/*.py` | Verification gate, rule checks, secret scan, commit check, stage parser, smoke test |
| `app.py`, `jcetbot/**`, `vercel.json`, `public/**` | Minimal Flask app, security headers, health endpoint, static placeholder |
| `tests/unit/test_*.py` | Stage 0 unit tests (`S0-01`..`S0-11`) |
| `.pre-commit-config.yaml`, `.github/workflows/ci.yml` | Local hooks and CI pipeline |

## 4. Evidence
| ID | Command (verbatim, one line) | Last ≤20 lines of real output | PASS/FAIL/NOT RUN |
|---|---|---|---|
| A0-1 | `.venv\Scripts\python.exe scripts/verify.py --stage 0` | `STEP               STATUS    TIME(s)  DETAIL`<br>`ruff_format        PASS         0.59  48 files already formatted`<br>`ruff_check         PASS         0.50  All checks passed!`<br>`mypy_strict        PASS         1.70  Success: no issues found in 15 source files`<br>`bandit             PASS         0.94`<br>`pip_audit          PASS        75.25  No known vulnerabilities found`<br>`check_rules        PASS         0.47  check_rules: all checks passed`<br>`scan_secrets       PASS         0.47  scan_secrets: clean`<br>`validate_kb        SKIP         0.00  Stage < 1`<br>`pytest             PASS         4.09  jcetbot\api\health.py 8 0 0 0 100%`<br>`docs_gate          PASS         0.00` | PASS |
| A0-2 | `pre-commit run --all-files` | `check json...Passed`, `check yaml...Passed`, `fix end of files...Passed`, `trim trailing whitespace...Passed`, `don't commit to branch...Passed`, `ruff...Passed`, `ruff-format...Passed`, `scan-secrets...Passed` | PASS |
| A0-3 | `git commit --allow-empty -m "Bad msg."` | `check-commit-msg...Failed (exit code 1)`: `COMMIT MSG ERROR: Subject must not end with a trailing period`, `Subject must match 'type(scope): imperative lower-case subject'`, `Missing required trailer: 'Stage: NN'`, `Missing required trailer: 'Agent: <tool>/<model>'` | PASS |
| A0-4 | `.venv\Scripts\python.exe -c "from pathlib import Path; import difflib, sys; txt = Path('docs/MASTER_PLAN.md').read_text(encoding='utf-8'); s = txt.index('<!-- BEGIN AGENTS.md -->\n') + len('<!-- BEGIN AGENTS.md -->\n'); e = txt.index('<!-- END AGENTS.md -->'); part5 = (txt[s:e].strip('\n') + '\n').splitlines(keepends=True); agents = Path('AGENTS.md').read_text(encoding='utf-8').splitlines(keepends=True); diff = list(difflib.unified_diff(part5, agents, fromfile='MASTER_PLAN.md:Part5', tofile='AGENTS.md')); print('DIFF_LINES:', len(diff)); sys.exit(1 if diff else 0)"` | `DIFF_LINES: 0` | PASS |
| A0-5 | `.venv\Scripts\python.exe -c "from pathlib import Path; req = ('## Context', '## Decision', '## Alternatives', '## Consequences'); [print(p.name, [h for h in req if h in p.read_text(encoding='utf-8')]) for p in sorted(Path('docs/decisions').glob('*.md'))]"` | `0001-flask-on-vercel.md ['## Context', '## Decision', '## Alternatives', '## Consequences']`<br>`0002-supabase-via-httpx.md ['## Context', '## Decision', '## Alternatives', '## Consequences']`<br>`0003-gemini-terms-gate.md ['## Context', '## Decision', '## Alternatives', '## Consequences']`<br>`0004-git-flow-and-verification.md ['## Context', '## Decision', '## Alternatives', '## Consequences']` | PASS |
| A0-6 | `$p = Start-Process -FilePath ".venv\Scripts\python.exe" -ArgumentList "-m","flask","--app","app","run","--port","5055" -PassThru -WindowStyle Hidden; Start-Sleep -Seconds 2; try { curl.exe -s -i http://127.0.0.1:5055/api/health; Write-Output "---"; .venv\Scripts\python.exe scripts/smoke.py --base-url http://127.0.0.1:5055 } finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }` | `HTTP/1.1 200 OK`, `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `X-Frame-Options: DENY`, `{"db":"off","llm":"off","status":"ok","version":"dev"}`, `smoke: PASS (http://127.0.0.1:5055)` | PASS |

## 5. Test and coverage results
- `36 passed in 2.59s` (`S0-01`..`S0-11` across `tests/unit/test_*.py`).
- Overall coverage: **95.24%** (140 statements, 4 missed, 28 branches, 4 partial; gate 85%).
- `jcetbot/security/headers.py`: **100%** coverage.

## 6. Rules self-audit
See `docs/rules-checklist.md` (all Stage 0 applicable rules PASS; Stage 1+ rules marked N-A).

## 7. Decisions (ADRs) and assumptions
- ADRs: `0001-flask-on-vercel.md`, `0002-supabase-via-httpx.md`, `0003-gemini-terms-gate.md` (`OPEN`), `0004-git-flow-and-verification.md`.
- Assumptions: `A-01` (MIT License holder), `A-02` (Python 3.11.9 local venv), `A-03` (`CODEOWNERS`).

## 8. Defects found and fixed
- `S603` / `RUF100` mismatch between `ruff-pre-commit` v0.11.0 and pinned `ruff==0.17.6` fixed by running `ruff` and `ruff-format` via `language: system` in `.pre-commit-config.yaml`.
- `scan_secrets.py` flagged literal fake secrets in `tests/unit/test_health.py` and `tests/unit/test_logging_setup.py`; fixed by constructing test fixtures via string concatenation.

## 9. Known issues / UNVERIFIED items
- Local Python is 3.11.9; Python 3.12 not yet installed locally (H-2).
- `vercel` CLI not yet installed; Vercel preview deployment and `docs/quotas.md` live check pending human H-2/H-5.

## 10. Human actions required next
- H-1: Enable branch protection on `main`.
- H-2: Install Python 3.12 and `vercel` CLI locally.
- H-5: Link repo in Vercel (`framework preset: Other`), verify Preview deployment, run `python scripts/smoke.py --base-url <URL>` (if not login-protected), and record Vercel plan limits date in `docs/quotas.md`.
- Review PR, run §9.1 cross-model review, squash-merge, and tag `v0.00.0`.

## 11. Handoff
- **Current state:** Stage 0 implementation and verification complete on `stage/00-governance`.
- **Next action:** Reviewer runs §9.1 on `stage/00-governance`.
- **Open questions:** Confirm `A-01` (MIT copyright holder) and `A-03` (`CODEOWNERS`).
