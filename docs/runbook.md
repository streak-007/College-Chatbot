# Operations Runbook — JCET Hubballi FAQ Chatbot

## 1. Incident: Supabase Paused
- **Symptoms:** `/api/health` shows `db: "degraded"`, `/api/chat` responses have `degraded: true`, daily cron fails.
- **Checks:** Open Supabase Dashboard -> Project Status; check `/api/cron/daily` logs in Vercel.
- **Actions:** Click **Restore / Resume** in Supabase Dashboard. Re-run `GET /api/cron/daily` with `Authorization: Bearer <CRON_SECRET>` to verify connectivity.
- **Prevention:** Ensure `vercel.json` cron (`30 2 * * *`) runs daily to keep the free-tier project active.

## 2. Incident: Gemini Quota / 429 / Terms Change
- **Symptoms:** `/api/chat` degrades to lexical/snapshot (`degraded: true`), `GeminiError` / `QuotaError` in Vercel Logs, or Google terms change.
- **Checks:** Check Google AI Studio quota dashboard and `CircuitBreaker` log entries.
- **Actions:** Set `GEMINI_EMBEDDINGS_ENABLED=false` and `GEMINI_GENERATION_ENABLED=false` in Vercel Production env and redeploy (core lexical Q&A continues at 100% availability).
- **Prevention:** Keep `GEMINI_DAILY_BUDGET` (`<= 150`) and `GEMINI_PER_IP_DAILY` (`<= 10`) enforced; never enable billing.

## 3. Incident: Vercel Usage Near Limits
- **Symptoms:** Monthly invocations approaching 70% of 1M or CPU-hrs approaching 4 hrs/mo.
- **Checks:** Vercel Dashboard -> Usage -> Invocations / Edge / Functions.
- **Actions:** Tighten `RATE_LIMIT_PER_MIN`, increase `KB_CACHE_TTL_SECONDS`, and verify no automated scraper is hitting `/api/chat`.
- **Prevention:** Monitor Usage weekly and after any college announcement spike.

## 4. Incident: Bad KB Answer Reported
- **Symptoms:** User or staff reports an inaccurate/outdated answer.
- **Checks:** Inspect the matched `faq_slug` in `/admin/` and compare against `data/facts.json` and `jcethbl.edu.in`.
- **Actions:** Sign in to `/admin/`, archive (`DELETE`) or update the FAQ with verified facts and `last_verified`, verify via **Preview**, and run `smoke.py`.
- **Prevention:** Run the Monthly KB Review Checklist below and keep `validate_kb.py` strict.

## 5. Key Rotation
- **Procedure:** Generate new keys in Supabase (`SUPABASE_SECRET_KEY`), Google AI Studio (`GEMINI_API_KEY`), or locally (`CRON_SECRET`, `IP_HASH_SALT`), update Vercel Environment Variables, and redeploy.
- **Important `IP_HASH_SALT` note:** Rotating `IP_HASH_SALT` resets rate-limit and per-IP daily budget continuity (existing `ip_hash` keys in `usage_counters` and `chat_logs` will no longer match new hashes).

## 6. Rollback Procedure
- **Vercel Instant Rollback:** In Vercel Dashboard -> Deployments, select the last known-good production deployment and click **Instant Rollback**.
- **Git Revert:** On a branch, run `git revert <bad-commit-sha>`, verify with `python scripts/verify.py --stage 9`, and merge to `main`.

## 7. Dependency Update Procedure
- Review Dependabot PR -> verify exact `==` pins in `requirements.txt` and `requirements-dev.txt` -> update `docs/dependencies.md` if needed -> run `python scripts/verify.py --stage 9` (`pip-audit` + `bandit` + full tests).

## 8. Monthly KB Review Checklist
1. Export FAQs from `/admin/` (`GET /api/admin/export`) and filter `last_verified` older than 90 days.
2. Re-verify fees, intake, dates, and contacts against `https://jcethbl.edu.in/` or the college office (`0836-2002117`, `contactus@jcethbl.edu.in`).
3. Update `data/facts.json` / `data/faq_seed.json`, run `python scripts/validate_kb.py`, and rebuild `data/faq_snapshot.json` (`scripts/build_snapshot.py`).

## 9. Quarterly Quota Re-Check
- Re-check live Vercel Hobby, Supabase Free, and Google AI Studio limits every quarter and update `docs/quotas.md` with the verification date (`R-09.3`).

## 10. Contacts
- **College Office:** Phone `0836-2002117`, Email `contactus@jcethbl.edu.in` (Mon–Fri, 9:00 AM–5:00 PM).
- **Project Maintainer:** Repository owner / Vercel & Supabase project admin.
