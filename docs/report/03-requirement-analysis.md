# Chapter 3 — Requirement Analysis

All functional (`FR-01`–`FR-14`) and non-functional (`NFR-01`–`NFR-10`) requirements are specified in [docs/srs.md](../srs.md) and traced to automated tests in [docs/traceability.md](../traceability.md).

## 3.1 Functional Requirements Summary
- **FR-01–FR-04 (Core Q&A & Honesty):** Mobile-first chat UI with starter chips, query normalization/typo tolerance, 5-route hybrid router (`lexical`, `semantic`, `llm`, `suggest`, `fallback`), and honest fallback with verified office contacts.
- **FR-05–FR-08 (Optional AI & Safety):** Flag-gated Gemini embeddings (`pgvector` `match_faqs`), grounded multi-FAQ composer, prompt-injection defense, and daily budget/circuit-breaker guards.
- **FR-09–FR-14 (Admin, Ops & Privacy):** Authenticated admin console (`/admin/`), provenance-validated KB, `/api/health` & `/api/feedback`, daily retention cron (`30 2 * * *`), PII redaction, and `320 px` mobile usability.

## 3.2 Non-Functional Requirements Summary
- **NFR-01 Performance:** Warm lexical `p95 < 800 ms`; bundle `< 350 MB`; DB `< 400 MB`.
- **NFR-02 Availability:** Graceful degradation to TTL cache and bundled `data/faq_snapshot.json` (`degraded: true`); `503` only if snapshot is missing.
- **NFR-03 Security & NFR-04 Privacy:** Strict CSP (`default-src 'self'`), RLS on all tables, `@admin_required` meta-test, PII redaction, HMAC-SHA256 IP hashing, `<= 30`-day log retention.
- **NFR-05–NFR-10 Quality:** Frozen `test` split accuracy gates, `axe-core` AA accessibility, ₹0 cost, `mypy --strict` + coverage gates, and complete SDLC documentation.
