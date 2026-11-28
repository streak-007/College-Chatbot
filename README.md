# JCET Hubballi AI College FAQ Chatbot

An accurate, privacy-preserving, ₹0-budget web chatbot that answers Jain College of Engineering and Technology (JCET), Hubballi student and prospective applicant FAQs **strictly from an approved knowledge base**, with honest fallbacks when information is unavailable.

## Architecture

```mermaid
flowchart LR
  U["Student browser"] -->|"GET /"| CDN["Vercel CDN: public/ static UI"]
  U -->|"POST /api/chat"| F["Flask app on Vercel Function"]
  F --> N["Validate, normalize, redact"]
  N --> L["Lexical: word + char TF-IDF cosine"]
  L -->|"high confidence"| A["Curated answer"]
  L -->|"not high"| S{"Semantic allowed? flag + budget + quota"}
  S -->|"yes"| E["Gemini embedding of redacted query"]
  E --> V[("Supabase pgvector: match_faqs")]
  V --> R["Router: combine scores, margin, compound check"]
  R -->|"compound"| C["Gemini composer + grounding validator"]
  R -->|"single intent"| A
  C -->|"validator fails"| A
  S -->|"no"| G["Suggest top-3 or fallback with official contacts"]
  F <--> DB[("Supabase Postgres: faqs, chat_logs, feedback, usage_counters, admin_audit")]
  CRON["Vercel Cron daily"] -->|"Bearer CRON_SECRET"| F
  ADM["Admin UI public/admin/"] -->|"Bearer user JWT"| F
```

## Quick Start (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
$env:APP_ENV = "local"
.\.venv\Scripts\python.exe -m flask --app app run --debug
```

Open `http://127.0.0.1:5000/` for the student chat UI and `http://127.0.0.1:5000/admin/` for the admin console.

## Configuration

All environment variables are loaded exclusively in `jcetbot/config.py` (see [docs/deployment.md](docs/deployment.md) for the full 24-variable matrix):

| Variable | Default | Notes |
|---|---|---|
| `APP_ENV` | `local` | `local`, `preview`, `production`, or `test` |
| `SUPABASE_URL` / `SUPABASE_PUBLISHABLE_KEY` / `SUPABASE_SECRET_KEY` | `""` | Server-side only; falls back to `data/faq_snapshot.json` when unset |
| `GEMINI_EMBEDDINGS_ENABLED` / `GEMINI_GENERATION_ENABLED` | `false` | Flag-gated off by default (`R-03.11`, Gate G1) |
| `RATE_LIMIT_PER_MIN` / `LOG_RETENTION_DAYS` | `20` / `30` | Per-IP rate limit and `<= 30`-day log retention |

## Test & Verification Commands

```powershell
.\.venv\Scripts\python.exe scripts/verify.py --fast --stage 10
.\.venv\Scripts\python.exe scripts/verify.py --stage 10 --e2e
.\.venv\Scripts\python.exe scripts/check_rules.py
.\.venv\Scripts\python.exe scripts/check_docs.py
.\.venv\Scripts\python.exe scripts/trace_matrix.py --check --all
```

## Deployment Summary

Hosted on **Vercel Hobby** (`vercel.json` + `app.py`) with **Supabase Free** (`supabase/migrations/0001_init.sql`) and a daily cron (`30 2 * * *` -> `GET /api/cron/daily`). See [docs/deployment.md](docs/deployment.md), [docs/runbook.md](docs/runbook.md), and [docs/release-checklist.md](docs/release-checklist.md).

## Limitations
- Single-turn Q&A only; English-first (`E1` Kannada/Hinglish deferred).
- Gemini semantic/composer routes remain disabled (`false`) pending human Gate G1 (`docs/decisions/0003-gemini-terms-gate.md`) and `GEMINI_API_KEY`.
- Knowledge base freshness relies on periodic human review against `https://jcethbl.edu.in/`.

## Documentation & License
- Full documentation index: [docs/index.md](docs/index.md)
- License: [LICENSE](LICENSE) (MIT)
