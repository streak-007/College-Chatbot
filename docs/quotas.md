# Quotas & Free-Tier Limits (`docs/quotas.md`)

> Per rule **R-09.3**, limits below are snapshots from `docs/MASTER_PLAN.md` Part 2 (27 Nov 2026) and must be re-verified live at Stages 0, 5, and 9.

| Service | Plan | Key Limits (Snapshot) | Re-verify Status | Last Verified Date | Notes |
|---|---|---|---|---|---|
| Vercel | Hobby (Free) | Non-commercial/personal use only; Python bundle 500 MB uncompressed; 300 s max duration; 2 GB memory; 4 CPU-hrs/mo, 360 GB-hrs/mo, 1M invocations/mo; 1 cron/day max | VERIFY (human H-5) | — | Pending Vercel project link & dashboard check |
| Supabase | Free | 500 MB DB per project; 2 active projects max; shared CPU; no backups/PITR; pauses after 7 days inactivity; `pgvector` included | VERIFY (Stage 4 / H-3) | — | Projects created in Stage 4/9. DB-size query: `select pg_size_pretty(pg_database_size(current_database()));` (current size: pending H-3) |
| Google Gemini API | Free Tier | Per-project RPM/TPM/RPD in AI Studio (unpublished fixed table; resets midnight Pacific); 18+ & under-18 restriction (terms 23 Mar 2026); unpaid inputs may be human-reviewed | VERIFY (Stage 5 / H-4, H-6) | — | Gate G1-A default keeps Gemini off in prod |
