# Project Progress — JCET Hubballi FAQ Chatbot

## Current State
- **Current Stage:** `5` (Gemini adapter, embeddings, grounded composer — flag-gated)
- **Branch:** `stage/05-gemini`
- **Next Action:** Complete §9.1 cross-model review on `stage/05-gemini`; human decides Gate G1 (`docs/decisions/0003-gemini-terms-gate.md`), sets `GEMINI_API_KEY` in local `.env` (H-4), runs `list_gemini_models.py`, and runs `verify.py --stage 5 --live`.
- **Open Questions:**
  - Confirm MIT License copyright holder (`JCET Hubballi FAQ Chatbot Team`) in `LICENSE` (A-01).
  - Human tasks pending: H-1, H-2, H-3 (`jcet-faq-dev`), H-4 & H-6 (Gate G1 / `GEMINI_API_KEY`), H-5, H-8.

## Stage Status

| Stage | Title | Status | Branch / Tag | Notes |
|---|---|---|---|---|
| 0 | Governance, scaffold, walking-skeleton deploy | DONE | `stage/00-governance` | Passed §9.1 review; local Python 3.11.9 |
| 1 | Requirements, KB schema, seed knowledge base, golden sets | DONE | `stage/01-requirements-kb` | Passed §9.1 review; 53 facts, 47 approved FAQs |
| 2 | Core lexical retrieval + evaluation harness | DONE | `stage/02-lexical-core` | Passed §9.1 review; Pure-Python TF-IDF (ADR-0005); dev top1=92.86% |
| 3 | API + static UI + local e2e | DONE | `stage/03-api-ui` | Passed §9.1 review; Playwright+axe E2E |
| 4 | Supabase integration | DONE | `stage/04-supabase` | Passed §9.1 review; offline tests pass; `--live` pending H-3 |
| 5 | Gemini (embeddings + composer), flag-gated | DONE | `stage/05-gemini` | `google-genai==3.6.1` (39.75 MB, ADR-0007); flags `false` everywhere; `--live` pending H-4/H-6 |
| 6 | Hybrid router + calibration + chaos tests | TODO | — | — |
| 7 | Admin console | TODO | — | — |
| 8 | Hardening & QA | TODO | — | — |
| 9 | Deploy & release | TODO | — | — |
| 10 | Documentation & submission pack | TODO | — | — |
| E1 | (Optional) Kannada/Hinglish | TODO | — | — |
