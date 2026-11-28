# Privacy & Data Protection — JCET Hubballi FAQ Chatbot

## 1. Data Inventory
| Data Item | Where Stored | Purpose | Retention |
|---|---|---|---|
| Redacted question (`question_redacted`) | Supabase `chat_logs` (max 300 chars) | Unanswered query analytics & quality monitoring | `<= 30 days` (purged daily by `/api/cron/daily`) |
| Salted IP digest (`ip_hash`) | Supabase `chat_logs`, `usage_counters` | Per-IP rate limiting & daily Gemini budget enforcement | `<= 30 days` in `chat_logs` |
| Feedback (`rating`, `comment_redacted`) | Supabase `feedback` | Answer quality feedback | Retained with anonymized `chat_log_id` (`ON DELETE SET NULL`) |
| Admin audit (`actor`, `action`, `target`) | Supabase `admin_audit` | Accountability for KB edits | Operational lifetime |
| Admin JWT (`access_token`) | Browser JS memory only | Admin console API auth | Cleared on sign-out or tab close |

## 2. Third-Party Disclosure (Gemini)
- Gemini is **disabled by default** (`GEMINI_EMBEDDINGS_ENABLED=false`, `GEMINI_GENERATION_ENABLED=false`).
- Only when enabled by human Gate G1 (`ADR-0003`) are **PII-redacted** user questions and selected approved KB text sent to the Gemini API. Raw IPs, phone numbers, emails, Aadhaar-like numbers, and USNs are redacted before any external call.

## 3. User-Facing Notice Wording (Verified in `public/index.html`)
- *"This assistant answers common questions using information published by JCET Hubballi. It may be incomplete or out of date. Please confirm important details with the college office. Please do not type personal details such as phone numbers, USN or Aadhaar numbers."*

## 4. Deletion, Retention & Incident Procedure
- **Daily Purge:** `GET /api/cron/daily` deletes `chat_logs` older than `LOG_RETENTION_DAYS` (default `30`).
- **Incident Steps:** (1) Disable Gemini flags (`false`) in Vercel env; (2) Rotate `SUPABASE_SECRET_KEY`, `GEMINI_API_KEY`, `IP_HASH_SALT`, `CRON_SECRET`; (3) Purge affected `chat_logs` rows in Supabase; (4) Record incident in `docs/PROGRESS.md`.

## 5. India DPDP Act Note (Under-18 Users)
- India's Digital Personal Data Protection (DPDP) Act treats individuals under 18 years of age as children, requiring verifiable parental consent and prohibiting tracking/behavioral monitoring of children where personal data is processed. Because prospective college applicants may be under 18, the system minimizes data collection (no accounts for students, PII redaction before storage, salted IP hashes). **The college administration / legal counsel must confirm institutional DPDP Act obligations before production launch (this note is engineering documentation, not legal advice).**
