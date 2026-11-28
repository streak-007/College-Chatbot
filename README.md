# JCET Hubballi AI College FAQ Chatbot

A curated, honest FAQ chatbot for **Jain College of Engineering and Technology (JCET), Hubballi**, built with Python + Flask on Vercel, Supabase Postgres + pgvector, and optional flag-gated Google Gemini support.

## Documentation

- [Master Build Plan](docs/MASTER_PLAN.md)
- [Project Rules (`AGENTS.md`)](AGENTS.md)
- [Software Requirements (SRS)](docs/srs.md)
- [API Contract](docs/api.md)
- [Database Design](docs/db.md)
- [Progress Tracker](docs/PROGRESS.md)
- [Architecture Decisions](docs/decisions/)
- [Dependencies](docs/dependencies.md)
- [Quotas & Limits](docs/quotas.md)

## Quick Start (Local)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python scripts/build_snapshot.py
$env:APP_ENV="local"
flask --app app run
```

Then visit `http://127.0.0.1:5000/` (chat UI) or `http://127.0.0.1:5000/api/health`.

## Verification

```powershell
python scripts/verify.py --stage 3 --e2e
```
