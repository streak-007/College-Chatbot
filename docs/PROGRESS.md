# Project Progress — JCET Hubballi FAQ Chatbot

## Current State
- **Current Stage:** `10` (Documentation & submission pack — all Stages 0–10 implemented and verified offline; human H-1..H-9 pending)
- **Branch:** `stage/10-docs-report`
- **Next Action:** Complete §9.1 cross-model review on `stage/10-docs-report`; human fills `[PLACEHOLDER: ...]` items in `docs/report/00-frontmatter-abstract.md` (H-9) and completes live deployment/KB/Gemini tasks (H-2..H-8).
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
| 9 | Deploy & release | DONE | `stage/09-release` | Passed §9.1 review (`25374ca`); release docs, `smoke.py`, `S9-01`..`S9-04`; live deploy pending H-2/H-3/H-5/H-8 |
| 10 | Documentation & submission pack | DONE | `stage/10-docs-report` | Final `README.md`, `docs/report/*`, `viva.md`, `demo-script.md`, `presentation-outline.md`, `index.md`, `check_docs.py`, `S10-01`..`S10-04` |
| E1 | (Optional) Kannada/Hinglish | TODO | — | — |
