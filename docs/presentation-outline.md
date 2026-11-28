# Presentation Outline (12 Slides)

1. **Title Slide:** JCET Hubballi AI College FAQ Chatbot (`[PLACEHOLDER: Team Names, USNs, Guide, Department, Academic Year]`)
2. **Problem Statement & Objectives:** Repetitive student/applicant queries, official site inconsistencies, zero-hallucination requirement, ₹0 budget.
3. **Existing System & Limitations:** Manual office calls, static web pages, generic LLM chatbots that hallucinate fees/contacts.
4. **Proposed Architecture:** Flask + static ES-module UI on Vercel Hobby, Supabase Postgres + pgvector, flag-gated Gemini (`README.md` mermaid diagram).
5. **Knowledge Base & Provenance:** `data/facts.json` (53 items: 42 facts + 11 known-unknowns), `data/faq_seed.json` (47 approved FAQs across 12 categories), strict `validate_kb.py` grounding.
6. **Hybrid Retrieval & Router:** Pure-Python word + char n-gram TF-IDF (`0 MB` deps, ADR-0005), `decide_hybrid` 5-route decision table, `is_compound` detection.
7. **LLM Safety & Grounding (Flag-Gated):** Gate G1 (`ADR-0003`), `BudgetGuard` (fail closed), `CircuitBreaker`, `validate_composer_output` (`32/32` cases, `0` violations).
8. **Security & Privacy:** RLS on all tables, `@admin_required` + `url_map` meta-test, PII redaction (`redact_pii`), salted HMAC-SHA256 IPs, 30-day retention, strict CSP.
9. **Admin Console & Accessibility:** Memory-only JWT, live preview, unanswered-to-FAQ workflow, mobile-first `320px` + `axe-core` clean.
10. **Testing & Evaluation Results:** `dev` (`92.86%` top-1, `100.00%` top-3, `0.00%` OOS), `89.11%` overall / `95.45%` core / `98.77%` security coverage, `1,000`-input fuzzing.
11. **Deployment & Operations:** Vercel Hobby + daily cron, `scripts/smoke.py`, `docs/runbook.md` rollback & incident response.
12. **Conclusion & Future Scope:** Summary of deliverables; future `E1` Kannada/Hinglish, document RAG, voice, analytics.
