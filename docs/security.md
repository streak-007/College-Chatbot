# Security Architecture & Audit — JCET Hubballi FAQ Chatbot

## 1. Assets
- `SUPABASE_SECRET_KEY` and `GEMINI_API_KEY` (server-side secrets; never exposed to browser).
- `IP_HASH_SALT` and `CRON_SECRET` (HMAC salt for IP privacy and cron authorization).
- Approved Knowledge Base (`data/faq_seed.json`, `data/faq_snapshot.json`, Supabase `faqs` table).
- `admin_audit`, `chat_logs`, `feedback`, and `usage_counters` tables.

## 2. Entry Points & Trust Boundaries
- **Public Browser (`public/`):** Untrusted client. Communicates only with Flask `/api/{health,suggestions,chat,feedback}` over HTTPS.
- **Admin Browser (`public/admin/`):** Untrusted client until authenticated via `POST /api/admin/login` (server-side password grant). Holds Bearer JWT in memory only.
- **Flask API (`jcetbot/api/`):** Validates all inputs, enforces rate limits, redacts PII, verifies admin JWTs (`@admin_required`), and talks to Supabase/Gemini server-side.
- **Cron (`GET /api/cron/daily`):** Protected by constant-time `Bearer CRON_SECRET` comparison.

## 3. STRIDE-Lite Threat Table
| Threat | Where | Mitigation | Test ID | Residual Risk |
|---|---|---|---|---|
| Spoofing | `/api/admin/*` | Server-side Supabase Auth + `app_metadata.role == "admin"`, `@admin_required` meta-test | `S7-01`, `S7-02` | Low (requires compromised admin password + Supabase Auth) |
| Tampering | KB writes, `/api/chat` | `jsonschema` + `validate_faq_write` fact grounding, PostgREST parameterized filters | `S7-05`, `S8-02` | Low |
| Repudiation | Admin KB edits | `admin_audit` table logs actor, action, target, timestamp | `S7-08` | Low |
| Information Disclosure | Logs, headers, browser | `redact_pii`, secret redaction in `logging_setup.py`, CSP `default-src 'self'`, RLS on all tables | `S8-01`, `S8-03`, `S8-07` | Low |
| Denial of Service | `/api/chat`, `/api/admin/login`, Gemini | Sliding-window rate limit, 5/15m fail-closed login limit, `BudgetGuard`, `CircuitBreaker` | `S6-04`, `S7-03`, `S8-06` | Low (Vercel Hobby invocation cap monitored) |
| Elevation of Privilege | Non-admin user calling `/api/admin/*` | `app_metadata.role == "admin"` check returns HTTP 403 | `S7-01` | Low |

## 4. OWASP ASVS-Level-1-Style Checklist
| Area | Control | Status | Evidence |
|---|---|---|---|
| Authentication | Server-side password grant, 5/15m rate limit, generic `"invalid credentials"` | PASS | `tests/unit/test_auth.py` (`S7-03`) |
| Session/Token Handling | Bearer JWT verified via get-user, `<= 60 s` SHA-256 cache, memory-only in UI, no cookies | PASS | `tests/unit/test_auth.py`, `tests/e2e/test_admin_ui.py` (`A7-4`) |
| Access Control | `@admin_required` deny-by-default; `url_map` meta-test; RLS on all tables | PASS | `tests/unit/test_admin.py` (`S7-01`, `S7-02`), `0001_init.sql` |
| Validation | Strict JSON type/length/charset allow-lists; >=1,000 fuzz inputs never 5xx | PASS | `tests/unit/test_validation.py`, `tests/unit/test_hardening.py` (`S8-02`) |
| Output Encoding | `textContent` only in `public/` & `public/admin/`; no `innerHTML` or inline JS/CSS | PASS | `scripts/check_rules.py` (`S7-15`) |
| Error Handling & Logging | Typed `AppError`; no stack traces to clients; canary PII/secrets absent from logs | PASS | `jcetbot/errors.py`, `tests/unit/test_hardening.py` (`S8-03`) |
| Data Protection | Salted HMAC-SHA256 IP hashes; <=30d retention purge; no secrets in git history | PASS | `scripts/scan_secrets.py --history`, `tests/unit/test_logs_repo.py` |
| Communications | Strict CSP (`default-src 'self'`), `X-Content-Type-Options: nosniff`, no CORS | PASS | `tests/unit/test_hardening.py` (`S8-01`) |
| API | Approved route inventory snapshot verified against `app.url_map` | PASS | `tests/unit/test_hardening.py` (`S8-04`) |
| Configuration | Env vars read only in `jcetbot/config.py`; Gemini flags `false` by default | PASS | `scripts/check_rules.py` |
| Dependencies | Exact `==` pins in `requirements*.txt`; `pip-audit` & `bandit` clean | PASS | `scripts/verify.py` (`pip_audit`, `bandit`) |
| Live RLS Check | Re-verify RLS with publishable key against `jcet-faq-dev` | NOT RUN | Human H-3 (`jcet-faq-dev`) not configured yet |
