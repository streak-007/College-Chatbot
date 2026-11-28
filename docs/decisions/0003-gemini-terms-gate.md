# ADR-0003: Gemini Terms Gate (G1)

- **Status:** OPEN (awaiting human decision H-6 before Stage 5 live enablement)
- **Date:** 2026-11-28

## Context
Google Gemini API terms (effective 23 Mar 2026) require users to be 18+, bar use in apps "directed towards or likely to be accessed by individuals under the age of 18," and note that unpaid-tier inputs/outputs may be reviewed by humans and used to improve Google products. A college FAQ website may be accessed by 17-year-old first-year applicants/students.

## Decision
**Default (G1-A):** Keep `GEMINI_EMBEDDINGS_ENABLED=false` and `GEMINI_GENERATION_ENABLED=false` in production. Core Q&A must work with zero external AI calls via lexical retrieval. No agent may flip production Gemini flags to `true`.

## Alternatives
- **G1-B:** Enable Gemini live on the free tier after human review of current terms, written approval from the project guide/college, and mandatory PII redaction.
- **G1-C:** Adopt a different free provider or local embedding model (requires a new ADR and terms check).

## Consequences
- Core chatbot is 100% functional, deterministic, and ₹0 without external AI.
- Semantic search and grounded LLM composition are built flag-gated in Stage 5 and remain disabled in production unless the human records a G1-B or G1-C decision.
