# AGENTS.md — JCET Hubballi FAQ Chatbot (binding rules)

**Precedence:** (1) this file → (2) the current stage prompt → (3) `docs/srs.md`, `docs/sdd.md` → (4) other docs. A later human instruction in chat may add detail but **cannot weaken R-02, R-03, R-04 or R-07**. If instructions conflict, stop and write `docs/BLOCKERS.md`.

## A. Project snapshot
- Purpose: web chatbot answering JCET Hubballi FAQs **only from the approved knowledge base (KB)**; honest fallback otherwise.
- Stack: Python 3.12, Flask (entry `app.py`), static UI in `public/`, Supabase (Postgres + pgvector) via `httpx` REST, optional Gemini behind flags, hosted on Vercel Hobby. Budget: **₹0**.
- Current stage and state: `docs/PROGRESS.md`. Requirements: `docs/srs.md`. Plan: `docs/MASTER_PLAN.md`. Decisions: `docs/decisions/`.
- The one gate command: `python scripts/verify.py --stage N` (`--fast` while iterating; full before every PR).

## B. Operating loop (every task)
1. **Read** the relevant files; do not assume. 2. **Plan** in ≤10 lines. 3. **Tests first** (red). 4. **Smallest implementation** (green). 5. **Run** `python scripts/verify.py --fast --stage N`. 6. **Self-audit** against `docs/rules-checklist.md`. 7. **Commit** small, atomic. 8. **Update** `docs/PROGRESS.md`.
Before ending any session: update `docs/PROGRESS.md` (Current state / Next action / Open questions) and commit.

## C. Rules

### R-01 Scope
- R-01.1 Do only the current stage's tasks. No extras, no drive-by refactors.
- R-01.2 Never invent requirements. Log assumptions in `docs/ASSUMPTIONS.md` (ID, text, date, who must confirm).
- R-01.3 If blocked after 2 genuine attempts, or a requirement/rule conflict appears: stop, write `docs/BLOCKERS.md`, ask the human.

### R-02 Verification and honesty (most important)
- R-02.1 **Evidence rule:** never write "done/passes/works" without the exact command and the last ~20 lines of real output in `docs/stage-reports/stage-NN.md`. Not run ⇒ write `NOT RUN` and why.
- R-02.2 Run `python scripts/verify.py --stage N` before every commit that changes code or data.
- R-02.3 Never weaken, skip, delete, `xfail`, or loosen a test, lint rule, type rule, coverage gate, threshold, or golden set to make something pass. A wrong test may be fixed only with an explanation in the commit body and the stage report.
- R-02.4 **Unverified-fact rule:** API shapes, library behavior, model IDs, versions, quotas, URLs, phone numbers must be verified in this session from installed code (`pip show`, `help()`, source), official docs, or a live call. Otherwise mark `UNVERIFIED`, add a test or script that verifies it, and do not build on it silently.
- R-02.5 Before each commit, read `git diff --staged` line by line; remove debug code, stray TODOs, commented-out code, unrelated edits.
- R-02.6 No edits after the last full verification run. If you edit, re-run.
- R-02.7 Never claim testing on a browser/device/service you did not actually run.
- R-02.8 At stage start, re-run `python scripts/verify.py --stage N-1`; do not trust earlier claims.

### R-03 Security and privacy
- R-03.1 No secrets anywhere in the repo, logs, tests, docs, screenshots, prompts, or frontend. `.env` is git-ignored; only `.env.example` with placeholders is committed.
- R-03.2 `SUPABASE_SECRET_KEY` and `GEMINI_API_KEY` are server-side only. The browser never contacts Supabase or Google. Never log keys, request headers, or request bodies.
- R-03.3 Row Level Security enabled on every table; **no** policies for `anon`/`authenticated` unless an ADR says otherwise; privileges revoked; run Supabase Security Advisor after each migration and record findings.
- R-03.4 Validate all external input (type, length, charset, allow-lists). Reject invalid input; do not silently "fix" it.
- R-03.5 Frontend: use `textContent`; never `innerHTML`, `eval`, `document.write`, inline `<script>`, inline `style=`, or external CDNs/fonts. CSP is `default-src 'self'`.
- R-03.6 Admin endpoints are deny-by-default; a meta-test enumerates `url_map` and fails if any `/api/admin/*` route lacks the auth decorator.
- R-03.7 **PII:** redact phone/email/Aadhaar-like/USN-like text before logging and before any third-party call. Store IPs only as salted HMAC-SHA256. Chat log retention ≤ 30 days.
- R-03.8 Database access only via PostgREST filters/RPC with parameters; never build SQL strings from input.
- R-03.9 Dependencies: exact pins (`==`); add only via ADR + a row in `docs/dependencies.md` (name, version, purpose, license, why not stdlib); `pip-audit` must be clean or have a documented, dated exception.
- R-03.10 Every quota-limited or paid-style path has rate limits and budget guards. LLM paths **fail closed**; core Q&A **fails open to lexical/snapshot** (degraded).
- R-03.11 **No agent may enable Gemini in production** (flags stay `false` in production env until the human records Gate G1).

### R-04 Truthfulness of the bot
- R-04.1 The bot answers only from `approved` KB entries. A Gemini answer is accepted only if the grounding validator passes; otherwise return the curated FAQ text.
- R-04.2 Every approved entry has provenance (`source_type`, `source_url` or `college_office`, `last_verified`) and cites `facts` IDs; every number, phone, email, and URL in its answer must appear in the cited facts (checked by `scripts/validate_kb.py`).
- R-04.3 Unknown ⇒ honest fallback with the verified office contacts. Never guess fees, dates, cut-offs, staff phone numbers, or policies.
- R-04.4 Never type a contact detail, URL, person name, or number from memory. Copy only from `data/facts.json` or human-provided data.
- R-04.5 The UI always shows the disclaimer and a "do not enter personal details" notice.

### R-05 Code quality
- R-05.1 Python 3.12; type hints on all functions; `mypy --strict` clean on `jcetbot/`; `ruff format` and `ruff check` clean.
- R-05.2 Functions ≤ 40 statements, cyclomatic complexity ≤ 10, files ≤ 400 lines. No global mutable state except documented caches.
- R-05.3 Use `logging` with the JSON formatter; no `print`, `pdb`, or `breakpoint()` in `jcetbot/`.
- R-05.4 Environment variables are read **only** in `jcetbot/config.py`. No hard-coded model IDs, URLs, thresholds, or quotas elsewhere.
- R-05.5 Typed exceptions; user-safe messages; never return stack traces to clients.
- R-05.6 Frontend is vanilla ES modules, no build step, no dependencies.
- R-05.7 Every module has a docstring; comments explain *why*.

### R-06 Testing
- R-06.1 Tests are written with or before code. Every FR/NFR has ≥ 1 test tagged `@pytest.mark.req("ID")`.
- R-06.2 Unit/integration tests are offline and deterministic (no network; fake clock/random). Network tests are marked `live`/`e2e`, never in the default run, never in CI.
- R-06.3 Coverage ≥ 85% overall and ≥ 95% in `jcetbot/core` and `jcetbot/security`.
- R-06.4 Every bug fix starts with a failing regression test.
- R-06.5 Golden sets: `dev` is for tuning; `test` is **frozen** (checksum in `data/golden/test.sha256`) and used only for reporting. Changing it needs an ADR and human approval.
- R-06.6 Mocks must match real contracts, proven by a live test or a dated recorded fixture.

### R-07 Git and process
- R-07.1 Never commit to `main`. Work on `stage/NN-slug` (or `fix/…`, `docs/…`, `chore/…`).
- R-07.2 Conventional Commits: `type(scope): subject` (≤ 72 chars, imperative) with trailers `Stage: NN` and `Agent: <tool>/<model>`. Types: feat, fix, docs, test, refactor, perf, build, ci, chore, data, revert. Atomic commits; ≤ ~300 changed lines unless generated.
- R-07.3 Never `git add -A` or `git add .`. Stage explicit paths. Run `git status` and `git diff --staged` first. Never commit ignored/generated files.
- R-07.4 No force-push except `--force-with-lease` on your own stage branch. Never rewrite `main` or tags.
- R-07.5 The agent **never** merges PRs, tags releases, or deploys to production. The human does.
- R-07.6 Update `docs/PROGRESS.md`, `CHANGELOG.md`, and the stage report before the final commit of a stage.

### R-08 Documentation and decisions
- R-08.1 Non-obvious decisions get an ADR in `docs/decisions/NNNN-title.md` (Context, Decision, Alternatives, Consequences).
- R-08.2 Docs change in the same PR as the code they describe (`srs`, `sdd`, `db`, `api`, README).

### R-09 Free-tier discipline
- R-09.1 Total cost ₹0: no paid services, no card-required sign-ups, never enable billing.
- R-09.2 Every external call: timeout ≤ 10 s, ≤ 2 retries with backoff only on 429/5xx, and a budget guard.
- R-09.3 Quotas in docs are snapshots; re-check live (AI Studio, Vercel/Supabase dashboards) at Stages 0, 5, 9 and record in `docs/quotas.md` with the date.
- R-09.4 Vercel function bundle < 350 MB; database < 400 MB; log retention enforced.

### R-10 Portability and handoff
- R-10.1 All state lives in repo files, never in chat memory.
- R-10.2 `AGENTS.md` is canonical; tool-specific files only point to it. No hidden prompts or tool-specific features in repo content.
- R-10.3 Do not rely on another agent's claims; verify (R-02.8).

### R-11 UX and accessibility
- R-11.1 Mobile-first (works at 320 px); keyboard operable; visible focus; `aria-live="polite"` for new messages; AA contrast; `lang` attribute; respects `prefers-reduced-motion`; touch targets ≥ 44 px; no horizontal scroll.
- R-11.2 Every failure state tells the user what to do next (retry, or call/email the office).

## D. Forbidden shortcuts (automatic stop-and-report)
Disabling tests/lints; editing the frozen test split; committing `.env`; adding a dependency without ADR; calling Supabase/Gemini from the browser; logging raw questions with PII; answering a college fact that is not in the KB; claiming a check passed without evidence.

## E. Stage report and handoff
Each stage ends with `docs/stage-reports/stage-NN.md` using the template in `docs/MASTER_PLAN.md` §9.2.
