# Deployment Guide — JCET Hubballi FAQ Chatbot

## 1. Environments
| Environment | Branch / Trigger | Supabase Project | Gemini Flags | Hosting |
|---|---|---|---|---|
| `local` | Developer workstation (`APP_ENV=local`) | `jcet-faq-dev` (optional; snapshot fallback) | `false` | Local Flask (`127.0.0.1:5000`) |
| `preview` | PR / feature branch on Vercel | `jcet-faq-dev` | `false` (unless testing Gate G1) | Vercel Preview URL |
| `production` | Merge to `main` | `jcet-faq-prod` | `false` (`R-03.11`) | Vercel Production |

## 2. Environment Variable Matrix (`jcetbot/config.py`)
| Variable | Scope | Sensitive? | Default / Example | Purpose |
|---|---|---|---|---|
| `APP_ENV` | Local / Preview / Prod | No | `local` / `preview` / `production` | Runtime environment mode |
| `APP_VERSION` | Local | No | `dev` | Fallback version string when commit SHA absent |
| `VERCEL_GIT_COMMIT_SHA` | Preview / Prod (auto) | No | Vercel-injected | Short SHA for `/api/health` |
| `LOG_LEVEL` | All | No | `INFO` | Python logging level (`DEBUG`..`CRITICAL`) |
| `SUPABASE_URL` | All | No | `https://<ref>.supabase.co` | Supabase project REST/Auth base URL |
| `SUPABASE_PUBLISHABLE_KEY` | All | No | `sb_publishable_...` | Supabase `apikey` for Auth endpoints |
| `SUPABASE_SECRET_KEY` | Preview / Prod | **Yes** | `sb_secret_...` | Server-side PostgREST/RPC key (never in browser) |
| `GEMINI_API_KEY` | Preview / Prod (optional) | **Yes** | `""` | Server-side Gemini API key (only if Gate G1 approved) |
| `GEMINI_EMBEDDINGS_ENABLED` | All | No | `false` | Feature flag for pgvector semantic search |
| `GEMINI_GENERATION_ENABLED` | All | No | `false` | Feature flag for grounded answer composer |
| `GEMINI_EMBEDDING_MODEL` | Preview / Prod (optional) | No | `""` | Embedding model ID (required if embeddings enabled) |
| `GEMINI_EMBEDDING_DIM` | All | No | `768` | Vector dimension (`extensions.vector(768)`) |
| `GEMINI_GENERATION_MODELS` | Preview / Prod (optional) | No | `""` | Comma-separated generation fallback model list |
| `GEMINI_TIMEOUT_SECONDS` | All | No | `8` | Hard timeout per Gemini call (`<= 8 s`) |
| `GEMINI_DAILY_BUDGET` | All | No | `150` | Global daily Gemini call cap |
| `GEMINI_PER_IP_DAILY` | All | No | `10` | Per-IP daily Gemini call cap |
| `GEMINI_BREAKER_FAILURES` | All | No | `3` | Consecutive failures to open circuit breaker |
| `GEMINI_BREAKER_SECONDS` | All | No | `120` | Circuit breaker cooldown seconds |
| `RATE_LIMIT_PER_MIN` | All | No | `20` | Per-IP requests/min on `/api/chat` |
| `KB_CACHE_TTL_SECONDS` | All | No | `300` | In-memory approved FAQ cache TTL |
| `LOG_RETENTION_DAYS` | All | No | `30` | Chat log retention window (`<= 30 days`) |
| `THRESHOLDS_FILE` | All | No | `data/thresholds.json` | Calibrated router thresholds JSON path |
| `IP_HASH_SALT` | Preview / Prod | **Yes** | Random 32+ hex chars | Salted HMAC-SHA256 key for IP hashing |
| `CRON_SECRET` | Preview / Prod | **Yes** | Random 32+ hex chars | Bearer token for `GET /api/cron/daily` |

## 3. Step-by-Step Release Procedure (Human-Executed)
1. Confirm `verify.py --stage 9` and `check_rules.py` pass on the release branch.
2. Apply `supabase/migrations/0001_init.sql` to `jcet-faq-prod` and run Supabase Security Advisor.
3. Seed the approved knowledge base into production (run with prod env vars loaded):
```powershell
.\.venv\Scripts\python.exe scripts/seed_faqs.py
```
4. Configure all Production & Preview environment variables in Vercel Project Settings (mark `SUPABASE_SECRET_KEY`, `GEMINI_API_KEY`, `IP_HASH_SALT`, `CRON_SECRET` as **Sensitive**; keep `GEMINI_EMBEDDINGS_ENABLED=false` and `GEMINI_GENERATION_ENABLED=false`).
5. Promote/merge to `main` and tag `v1.0.0`.
6. Run post-deploy smoke test against Preview and Production:
```powershell
.\.venv\Scripts\python.exe scripts/smoke.py --base-url https://<your-deployment-url>
```

## 4. Cron, Custom Domain & Security Header Verification
- **Cron (`vercel.json`):** `GET /api/cron/daily` scheduled at `30 2 * * *` (UTC). Verify in **Vercel Dashboard -> Settings -> Cron Jobs** that exactly 1 cron job is registered.
- **Custom Domain (Optional):** Add domain in Vercel Project Settings -> Domains and update DNS CNAME/A records.
- **Security Headers (`curl -I`):**
```bash
curl -I https://<your-deployment-url>/
```
Verify `Content-Security-Policy: default-src 'self'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.

## 5. Vercel Dashboard Checks (Within 24h)
- **Usage:** Confirm invocations, CPU-hrs, and GB-hrs are well within Hobby limits.
- **Deployments:** Confirm `main` is active and Instant Rollback target is healthy.
- **Cron:** Confirm `/api/cron/daily` returned HTTP `200` on schedule.
- **Logs:** Confirm no `5xx` spikes and no PII/secret leakage.
