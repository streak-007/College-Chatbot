# Project Progress — JCET Hubballi FAQ Chatbot

## Current State
- **Current Stage:** `1` (Requirements, KB schema, seed knowledge base, golden sets)
- **Branch:** `stage/01-requirements-kb`
- **Next Action:** Complete §9.1 cross-model review on `stage/01-requirements-kb`, then human reviews KB answers (H-8), spot-checks 20% of golden items, and merges PR.
- **Open Questions:**
  - Confirm MIT License copyright holder (`JCET Hubballi FAQ Chatbot Team`) in `LICENSE` (A-01).
  - Human tasks pending: H-1, H-2, H-5 (from Stage 0), H-8 (college approval of `data/faq_seed.json` & discrepancy list in `MASTER_PLAN.md` Appendix A.4).

## Stage Status

| Stage | Title | Status | Branch / Tag | Notes |
|---|---|---|---|---|
| 0 | Governance, scaffold, walking-skeleton deploy | DONE | `stage/00-governance` | Passed §9.1 review; local Python 3.11.9 |
| 1 | Requirements, KB schema, seed knowledge base, golden sets | DONE | `stage/01-requirements-kb` | 53 facts, 47 approved FAQs (12 categories), frozen test.sha256 |
| 2 | Core lexical retrieval + evaluation harness | TODO | — | — |
| 3 | API + static UI + local e2e | TODO | — | — |
| 4 | Supabase integration | TODO | — | — |
| 5 | Gemini (embeddings + composer), flag-gated | TODO | — | — |
| 6 | Hybrid router + calibration + chaos tests | TODO | — | — |
| 7 | Admin console | TODO | — | — |
| 8 | Hardening & QA | TODO | — | — |
| 9 | Deploy & release | TODO | — | — |
| 10 | Documentation & submission pack | TODO | — | — |
| E1 | (Optional) Kannada/Hinglish | TODO | — | — |
