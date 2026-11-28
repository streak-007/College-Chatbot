# Database Design (`docs/db.md`)

Schema defined in `supabase/migrations/0001_init.sql`.

## Tables & Views

| Object | Kind | Purpose | Key Columns |
|---|---|---|---|
| `public.faqs` | Table | Curated FAQ knowledge base + optional 768-dim `pgvector` embedding | `id`, `slug` (unique), `category`, `question`, `aliases[]`, `keywords[]`, `answer`, `facts[]`, `source_type`, `source_url`, `status`, `last_verified`, `embedding` |
| `public.chat_logs` | Table | Redacted query/route telemetry (retained <= 30 days) | `id`, `created_at`, `session_id`, `ip_hash` (64-char HMAC-SHA256), `question_redacted`, `route`, `faq_slug`, `score`, `latency_ms`, `llm_used`, `degraded` |
| `public.feedback` | Table | User thumbs up/down feedback per answer | `id`, `created_at`, `chat_log_id`, `rating` (`-1` or `1`), `comment_redacted` |
| `public.usage_counters` | Table | Daily/window quota counters for rate-limit & Gemini budget guards | `key`, `window_start`, `count` |
| `public.admin_audit` | Table | Audit trail for admin CRUD, approval, and reindex actions | `id`, `created_at`, `actor`, `action`, `target`, `detail` |
| `public.unanswered_queries` | View | Aggregated `fallback`/`suggest` queries (`security_invoker = true`) | `question_redacted`, `times_asked`, `last_asked` |

## Functions & Triggers
- `public.set_updated_at()`: Trigger updating `faqs.updated_at` on row update.
- `public.incr_counter(p_key, p_window, p_limit)`: Atomic limit-aware counter increment; returns `true` if allowed.
- `public.match_faqs(query_embedding, match_count)`: Cosine similarity search over `approved` FAQs with non-null embeddings.

## RLS & Security Stance (R-03.3)
- Row Level Security (`ENABLE ROW LEVEL SECURITY`) is enabled on **every** table (`faqs`, `chat_logs`, `feedback`, `usage_counters`, `admin_audit`).
- **No** policies are defined for `anon` or `authenticated` roles.
- All table, view, and function privileges are revoked from `public`, `anon`, and `authenticated`.
- Only the Flask backend using `SUPABASE_SECRET_KEY` (`service_role`, which bypasses RLS) accesses the database via PostgREST/RPC.
- Run Supabase Security Advisor after applying any migration.

## How to Apply
1. **Supabase SQL Editor (Dashboard):** Open your Supabase project → SQL Editor → paste the contents of `supabase/migrations/0001_init.sql` → Run.
2. **Supabase CLI (optional):**
   ```powershell
   supabase link --project-ref <project-ref>
   supabase db push
   ```
3. Run **Security Advisor** in the Supabase Dashboard and record findings.

## Applied Migration & Security Advisor Status
- `supabase/migrations/0001_init.sql`: Ready to apply (`NOT APPLIED` yet — pending human H-3 `jcet-faq-dev` project creation; project ref never stored here).
- Security Advisor: Pending first live apply (H-3).
