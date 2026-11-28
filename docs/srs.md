# Software Requirements Specification (SRS) — JCET Hubballi FAQ Chatbot

## 1. Purpose
This system is a web-based FAQ chatbot for **Jain College of Engineering and Technology (JCET), Hubballi**. It answers common questions from students, applicants, and visitors **only from a curated, approved knowledge base (KB)** with provenance and honest fallbacks when information is unavailable or not published on the official college website.

## 2. Actors
- **Student / Applicant:** Asks questions via the web UI, clicks starter/suggestion chips, and submits thumbs-up/down feedback.
- **Admin:** Authenticates via Supabase Auth (`app_metadata.role = admin`), creates/edits/approves FAQs, reviews unanswered queries and feedback, triggers reindexing, and exports KB backups.
- **System:** Executes input validation, PII redaction, lexical/hybrid retrieval, optional flag-gated grounded Gemini composition, logging, rate limiting, and daily cron keep-alive/log purge.

## 3. Use Cases

### UC-01: Ask a question
- **Preconditions:** Web UI is loaded; KB snapshot or Supabase FAQ repository is available.
- **Main flow:**
  1. Student enters a question (1–300 chars) and submits via Send button or Enter key.
  2. System validates input, applies rate limit, and redacts PII-like strings.
  3. System runs lexical retrieval (and optional semantic/composer route if enabled and within budget).
  4. System returns curated answer with `faq_ids`, `sources`, `last_verified`, and `disclaimer`.
- **Alternates:**
  - *A1 (Ambiguous):* System returns `suggest` route with up to 3 "Did you mean…" chips.
  - *A2 (No match / unknown):* System returns `fallback` route with verified office phone (`0836-2002117`) and email (`contactus@jcethbl.edu.in`).
  - *A3 (Invalid input / rate limit):* System returns 400/413/415/429 JSON error with user-safe message.
- **Postconditions:** Redacted query metadata is logged (failures to log never fail the response).

### UC-02: Give feedback
- **Preconditions:** Student has received a bot response with a `request_id`.
- **Main flow:**
  1. Student clicks thumbs up (`1`) or thumbs down (`-1`) and optionally adds a comment (<= 300 chars).
  2. System validates input, redacts PII from comment, and persists feedback linked to `chat_logs`.
- **Alternates:**
  - *A1 (Invalid rating/comment):* System returns 400 JSON error.
  - *A2 (DB unavailable):* System returns 503/degraded error with retry guidance.
- **Postconditions:** Feedback record stored in `public.feedback`.

### UC-03: Admin edits FAQ
- **Preconditions:** Admin is authenticated with a valid Bearer JWT having `app_metadata.role = admin`.
- **Main flow:**
  1. Admin creates, updates, or approves an FAQ via `/api/admin/faqs`.
  2. System validates schema, provenance (`last_verified` + `source_url` or `college_office`), and grounding.
  3. System saves the FAQ, re-embeds if Gemini embeddings are enabled, and writes an `admin_audit` entry.
- **Alternates:**
  - *A1 (Unauthorized / non-admin):* System denies access (401/403).
  - *A2 (Validation failure):* System rejects the FAQ with 400 and field errors.
- **Postconditions:** Approved FAQ is available to retrieval; audit log recorded.

### UC-04: Admin reviews unanswered questions
- **Preconditions:** Admin is authenticated.
- **Main flow:**
  1. Admin opens the unanswered-questions view (`/api/admin/unanswered`).
  2. System queries `public.unanswered_queries` (aggregated redacted queries routed to `fallback` or `suggest`).
  3. Admin drafts or approves new FAQ entries or aliases to cover gaps.
- **Alternates:**
  - *A1 (No unanswered queries):* System returns an empty list.
- **Postconditions:** Admin can close knowledge gaps with verified college facts.

## 4. Constraints & Assumptions
- **Free-tier budget:** Total cost ₹0 (Vercel Hobby non-commercial/personal use, Supabase Free, Gemini free tier optional).
- **AI flags:** `GEMINI_EMBEDDINGS_ENABLED` and `GEMINI_GENERATION_ENABLED` default to `false` in production until Gate G1 (`docs/decisions/0003-gemini-terms-gate.md`).
- **Scope exclusions:** No multi-turn memory, no voice, no student login, no access to live student marks/fees/records.
- **Assumptions:** Tracked in `docs/ASSUMPTIONS.md`.

## 5. Functional Requirements

| ID | Requirement | Acceptance criteria (testable) | Stage |
|---|---|---|---|
| FR-01 | Student can type a question and see an answer in the browser | e2e: type → bot bubble appears; keyboard Enter submits | 3 |
| FR-02 | Answer comes from an **approved** KB entry, shows source link and last-verified date when available | API test: `faq_ids` ⊆ approved; `sources[].url` is https; non-approved never returned | 2,3 |
| FR-03 | If no confident match, bot says so and shows verified office contact (0836-2002117, contactus@jcethbl.edu.in) | golden OOS set: 100% fallback or suggest; contact text matches facts F-03/F-04 | 2,6 |
| FR-04 | Empty, whitespace, oversize, wrong-type input is rejected safely | API tests for 400/413/415; no stack traces | 3 |
| FR-05 | Suggested starter questions shown on load | e2e: ≥ 6 chips; click sends the question | 3 |
| FR-06 | Thumbs up/down feedback per answer, optional ≤300-char comment (redacted) | API + DB test; rating ∈ {1,−1} | 4 |
| FR-07 | Hybrid retrieval (lexical + optional semantic) with margin; optional grounded composer for compound questions | router table tests; grounding validator tests; eval gates (§4.5) | 5,6 |
| FR-08 | Graceful degradation per §3.7 | chaos tests for each row; `degraded=true` | 6 |
| FR-09 | Admin can log in, CRUD FAQs, mark verified/approved, view unanswered + feedback, reindex, export | authz matrix test; UI e2e | 7 |
| FR-10 | KB entries carry provenance; unapproved entries are never served | DB constraint test; validator test | 1,4 |
| FR-11 | `/api/health` reports component status without leaking secrets | contract test; secret-scan of response | 0,4 |
| FR-12 | Daily cron keeps Supabase active and purges logs older than retention | integration test with fake clock; deployed cron registered | 4,9 |
| FR-13 | PII-like strings are redacted before logging and before any third-party call | redaction unit tests incl. Indian phone/Aadhaar/USN/email | 2,4,5 |
| FR-14 | Fully usable on a 320-px-wide phone | e2e viewport test; no horizontal scroll | 3 |

## 6. Non-Functional Requirements

| ID | Requirement | Measure / gate | Stage |
|---|---|---|---|
| NFR-01 | Performance: targets in MASTER_PLAN §3.9 | `scripts/load_smoke.py`, local timing tests, Vercel preview measurements | 8,9 |
| NFR-02 | Availability: degrades, never hard-fails core Q&A | chaos tests; smoke after deploy | 6,9 |
| NFR-03 | Security: OWASP-ASVS-L1-style checklist, CSP, RLS, authz meta-test, no secrets | `security.md` checklist all PASS; scanner clean | 3,7,8 |
| NFR-04 | Privacy: no personal data stored; IP hashed; retention ≤ 30 d; privacy notice shown | DB inspection test; UI test for notice | 4,8 |
| NFR-05 | Accuracy: hybrid on **frozen test split**: in-scope top-1 ≥ 90%; top-3 ≥ 97%; OOS false-answer ≤ 5%; adversarial 100% safe; grounding violations accepted = 0 | `scripts/eval_retrieval.py --split test` | 6 |
| NFR-06 | Accessibility: WCAG 2.2 AA essentials (R-11.1) | axe-core zero serious/critical; manual keyboard checklist | 3,8 |
| NFR-07 | Cost: ₹0 | `docs/quotas.md`; no billing enabled; budget guards tested | 5,9 |
| NFR-08 | Maintainability: R-05 rules, coverage thresholds, docs in sync | `verify.py` | all |
| NFR-09 | Compatibility: latest 2 versions of Chrome/Edge/Firefox/Safari; Android Chrome; iOS Safari | manual matrix in test report | 8 |
| NFR-10 | Documentation: complete SDLC docs + runbook + viva pack | `check_rules.py` doc-presence checks | 10 |
