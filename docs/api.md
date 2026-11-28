# API Contract (`docs/api.md`)

All responses include security headers (`Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `X-Frame-Options`).

## `GET /api/health`
Returns service status without secrets or config values (`db`: `ok` | `degraded` | `off`, cached 30 s).

**Response `200`:**
```json
{"status": "ok", "version": "dev", "db": "ok", "llm": "off"}
```

## `GET /api/suggestions`
Returns category chips, `>= 6` starter questions, UI notices, and verified office contacts from `data/facts.json`.

**Response `200`:**
```json
{
  "categories": ["about", "admission", "..."],
  "questions": ["What are the college visiting hours?", "..."],
  "disclaimer": "...",
  "privacy_notice": "...",
  "contacts": {"phone": "0836-2002117", "email": "contactus@jcethbl.edu.in", "hours": "..."}
}
```

## `POST /api/chat`
Answers a question from the approved KB. Requires `Content-Type: application/json` (else `415`), body `<= 2048` bytes (else `413`), `question` string 1–300 chars after NFKC/control-char cleanup (else `400`). Rate-limited per salted HMAC-SHA256 IP hash (`429` + `Retry-After`).

**Request:**
```json
{"question": "When is the library open?", "session_id": "optional-uuid"}
```

**Response `200`:**
```json
{
  "request_id": "uuid",
  "answer": "The Library and Information Center is open Monday to Friday, 8:30 am to 6:00 pm...",
  "route": "lexical",
  "confidence": 0.91,
  "faq_ids": ["library-timings"],
  "sources": [{"title": "When is the library open?", "url": "https://jcethbl.edu.in/library.php"}],
  "suggestions": [],
  "last_verified": "2026-11-27",
  "degraded": false,
  "disclaimer": "..."
}
```

## `POST /api/feedback`
Validates thumbs-up/down feedback (`rating` in `{-1, 1}`, optional `comment` `<= 300` chars, PII-redacted) and persists to Supabase `public.feedback` when configured. Returns `202 Accepted`.

## `GET /api/cron/daily`
Requires `Authorization: Bearer <CRON_SECRET>` (constant-time compare; `401` otherwise). Runs a Supabase keep-alive query and purges `chat_logs` older than `LOG_RETENTION_DAYS`.

**Response `200`:**
```json
{"purged": 0, "kb_count": 47}
```

**Request:**
```json
{"request_id": "550e8400-e29b-41d4-a716-446655440000", "rating": 1, "comment": "Helpful"}
```

**Response `202`:**
```json
{"status": "accepted", "request_id": "550e8400-e29b-41d4-a716-446655440000"}
```

## Error Contract (`4xx` / `5xx`)
```json
{
  "error": {"code": "invalid_input|payload_too_large|unsupported_media_type|rate_limited|unauthorized|forbidden|not_found|validation_error|conflict|server_error|unavailable", "message": "human-readable"},
  "request_id": "uuid"
}
```

## Admin Console Endpoints (`/api/admin/*`)

All `/api/admin/*` endpoints except `POST /api/admin/login` require `Authorization: Bearer <jwt>` verified against Supabase Auth with `app_metadata.role == "admin"` (`@admin_required`, deny-by-default: `401` if missing/invalid/expired, `403` if non-admin).

| Endpoint | Method | Notes |
|---|---|---|
| `/api/admin/login` | POST | `{email, password}` -> `{access_token, token_type, expires_in, email}`; rate-limited 5 / 15 min per IP hash (fail closed); generic `"invalid credentials"` on failure |
| `/api/admin/faqs` | GET | Optional `?status=` and `?q=` filters |
| `/api/admin/faqs` | POST | Validates `data/schema/faq.schema.json`, provenance, and fact grounding (`422` on error); invalidates KB cache; writes `admin_audit` |
| `/api/admin/faqs/<slug>` | GET | Fetch single FAQ (`404` if missing) |
| `/api/admin/faqs/<slug>` | PUT | Validates schema, status transition (`draft -> needs_review -> approved -> archived`), provenance, and grounding (`422` on error); invalidates cache; writes `admin_audit` |
| `/api/admin/faqs/<slug>` | DELETE | Archives FAQ (`status="archived"`), never hard-deletes; invalidates cache; writes `admin_audit` |
| `/api/admin/unanswered` | GET | Lists top rows from `unanswered_queries` |
| `/api/admin/feedback` | GET | Lists recent `feedback` rows |
| `/api/admin/reindex` | POST | Re-embeds approved FAQs when `GEMINI_EMBEDDINGS_ENABLED=true` and budget allows; otherwise `409` |
| `/api/admin/export` | GET | Exports all FAQs as JSON |
| `/api/admin/preview?q=` | GET | Runs lexical/hybrid router without logging to `chat_logs` or calling LLM |
