# Chapter 2 — Existing System & Literature Survey

## 2.1 Existing Manual & Static System
Currently, students rely on static HTML pages at `https://jcethbl.edu.in/` or direct phone/office visits. Verification during Stage 1 revealed several website gaps and inconsistencies (such as unpublished fee/hostel/attendance policies, mismatched book counts, and reused department text), while third-party aggregator websites frequently publish conflicting or inaccurate claims.

## 2.2 Reference Mini-Project Approach & Extensions
The initial mini-project proposal (`College_FAQ_AI_Chatbot_Mini_Project.pdf`) outlined a basic FAQ chatbot concept. This implementation extends that baseline in five key ways:
1. **Strict Fact Grounding (`R-04.2`):** Every approved FAQ cites verified fact IDs in `data/facts.json`, and `scripts/validate_kb.py` rejects any number, email, phone, or URL not present in cited facts.
2. **Pure-Python Lexical Core (ADR-0005):** Replaced heavy `scikit-learn` + `numpy` (`225.29 MB`) with a zero-dependency pure-Python word + character n-gram TF-IDF engine to stay well within Vercel's `350 MB` function bundle target.
3. **Flag-Gated Hybrid AI & Terms Compliance (ADR-0003):** Keeps Gemini API flags `false` by default in production due to under-18 terms restrictions, while providing a fail-closed `BudgetGuard`, `CircuitBreaker`, and `validate_composer_output` grounding check.
4. **Defense-in-Depth Security:** Supabase Row Level Security with zero public policies, server-side-only secret keys, salted IP hashing, and a deny-by-default `@admin_required` admin console.
5. **Reproducible SDLC Verification:** Automated `verify.py` gate covering linting, strict typing, `bandit`, `pip-audit`, coverage (`>= 85%` overall, `>= 95%` core & security), Playwright + `axe-core` E2E, and frozen golden-set evaluation.
