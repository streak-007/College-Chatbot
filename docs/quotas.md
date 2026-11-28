# Quotas & Free-Tier Limits (`docs/quotas.md`)

> Per rule **R-09.3**, limits below are snapshots from `docs/MASTER_PLAN.md` Part 2 (27 Nov 2026) and must be re-verified live at Stages 0, 5, and 9.

| Service | Plan | Key Limits (Snapshot) | Re-verify Status | Last Verified Date | Notes |
|---|---|---|---|---|---|
| Vercel | Hobby (Free) | Non-commercial/personal use only; Python bundle 500 MB uncompressed; 300 s max duration; 2 GB memory; 4 CPU-hrs/mo, 360 GB-hrs/mo, 1M invocations/mo; 1 cron/day max | `NOT RUN (human H-2/H-5)` | `2026-11-28` (Stage 9 snapshot) | Live Vercel dashboard check pending human H-2/H-5 |
| Supabase | Free | 500 MB DB per project; 2 active projects max; shared CPU; no backups/PITR; pauses after 7 days inactivity; `pgvector` included | `NOT RUN (human H-3)` | `2026-11-28` (Stage 9 snapshot) | Live DB-size check (`select pg_size_pretty(pg_database_size(current_database()));`) pending H-3 |
| Google Gemini API | Free Tier | Per-project RPM/TPM/RPD in AI Studio (unpublished fixed table; resets midnight Pacific); 18+ & under-18 restriction (terms 23 Mar 2026); unpaid inputs may be human-reviewed | `NOT RUN (human H-4/H-6)` | `2026-11-28` (Stage 9 snapshot) | Gate G1-A default keeps Gemini flags `false` in prod (`R-03.11`) |

## Function Bundle Size Measurement
- **Measured local `.venv/Lib/site-packages` (including dev/Playwright tools):** `283.62 MB` (< `350 MB` target, < `500 MB` Vercel limit).
- **Windows (PowerShell) `vercel build` command:**
```powershell
vercel build --prod; "{0:N2} MB" -f ((Get-ChildItem .vercel\output\functions -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB)
```
- **macOS / Linux (bash) `vercel build` command:**
```bash
vercel build --prod && du -sh .vercel/output/functions
```
- **Stage 9 `vercel build` result:** `NOT RUN (human H-2: vercel CLI not installed locally)`.
