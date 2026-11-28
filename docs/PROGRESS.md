# Project Progress — JCET Hubballi FAQ Chatbot

## Current State
- **Current Stage:** `9` (Release preparation — offline/fake-server smoke & release docs verified; live deploy/smoke pending H-2/H-3/H-5/H-8)
- **Branch:** `stage/09-release`
- **Next Action:** Complete §9.1 cross-model review on `stage/09-release`; human completes H-2/H-3/H-5/H-8, runs `scripts/seed_faqs.py` & `scripts/smoke.py` on preview/prod, verifies 1 cron in Vercel, rehearses rollback on preview, and merges/tags `v1.0.0`.
- **Open Questions:**
  - Confirm MIT License copyright holder (`JCET Hubballi FAQ Chatbot Team`) in `LICENSE` (A-01).
  - Human tasks pending: H-1, H-2, H-3 (`jcet-faq-dev`), H-4 & H-6 (Gate G1 / `GEMINI_API_KEY`), H-5, H-8.
  - Frozen `test` split lexical-only gate (`top1=76.00%`, `top3=88.00%`, `oos_false=50.00%` vs `90%/97%/5%`) requires live Gemini embeddings fixture (`tests/fixtures/embeddings.json`) once H-4/H-6 is complete.

## Stage Status

| Stage | Title | Status | Branch / Tag | Notes |
|---|---|---|---|---|
| 0 | Governance, scaffold, walking-skeleton deploy | DONE | `stage/00-governance` | Passed §9.1 review; local Python 3.11.9 |
| 1 | Requirements, KB schema, seed knowledge base, golden sets | DONE | `stage/01-requirements-kb` | Passed §9.1 review; 53 facts, 47 approved FAQs |
| 2 | Core lexical retrieval + evaluation harness | DONE | `stage/02-lexical-core` | Passed §9.1 review; Pure-Python TF-IDF (ADR-0005); dev top1=92.86% |
| 3 | API + static UI + local e2e | DONE | `stage/03-api-ui` | Passed §9.1 review; Playwright+axe E2E |
| 4 | Supabase integration | DONE | `stage/04-supabase` | Passed §9.1 review; offline tests pass; `--live` pending H-3 |
| 5 | Gemini (embeddings + composer), flag-gated | DONE | `stage/05-gemini` | `google-genai==3.6.1` (39.75 MB, ADR-0007); flags `false` everywhere; `--live` pending H-4/H-6 |
| 6 | Hybrid router + calibration + chaos tests | DONE | `stage/06-hybrid-router` | Passed §9.1 review (`05423da`); lexical-only verified; hybrid test gate pending H-4/H-6 |
| 7 | Admin console | DONE | `stage/07-admin` | Passed §9.1 review (`f941d55`); offline + Playwright/axe E2E verified; `--live` pending H-3 |
| 8 | Hardening & QA | DONE | `stage/08-hardening` | Passed §9.1 review (`cbeae4b`); offline + E2E + `trace_matrix --all` verified |
| 9 | Deploy & release | IN REVIEW | `stage/09-release` | `deployment.md`, `runbook.md`, `release-checklist.md`, `smoke.py`, `S9-01`..`S9-04`, `CHANGELOG 1.0.0`; live deploy/smoke pending H-2/H-3/H-5/H-8 |
| 10 | Documentation & submission pack | TODO | — | — |
| E1 | (Optional) Kannada/Hinglish | TODO | — | — |
