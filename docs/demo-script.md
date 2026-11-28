# 8-Minute Demo Script — JCET Hubballi FAQ Chatbot

## Pre-Demo Checklist
- Terminal open in repo root with `.venv` activated and `APP_ENV=local`.
- Browser open to `http://127.0.0.1:5000/` (and a second tab for `http://127.0.0.1:5000/admin/`).

## Timeline (8 Minutes)
1. **0:00–1:00 | Problem & Architecture:** Show `README.md` mermaid diagram; explain why JCET needs a grounded FAQ bot (official site gaps/inconsistencies, zero hallucinations, ₹0 budget).
2. **1:00–2:30 | Live Student Q&A:**
   - Click a starter chip (e.g. Library timings) -> instant curated answer with `last_verified` and source link.
   - Type a typo query (`"library timmings"`) -> character n-gram TF-IDF still matches `library-timings`.
   - Type an out-of-scope query (`"hostel mess menu"`) -> honest fallback with verified office phone `0836-2002117` and `contactus@jcethbl.edu.in`.
   - Submit feedback (`+1` / `-1`).
3. **2:30–4:00 | Admin Console (`/admin/`):**
   - Sign in, search FAQs, open **Edit**, test **Preview** (`"How would the bot answer?"`), show **Unanswered Queries** ("Create FAQ from this"), and inspect `localStorage`/`sessionStorage` (empty — token in memory only).
4. **4:00–5:30 | Evaluation & Grounding Evidence:**
   - Show `docs/eval/stage-02-dev.md` (`92.86%` top-1, `100.00%` top-3, `0.00%` OOS false-answer) and `docs/eval/grounding.md` (`32/32` cases, `0` grounding violations accepted).
5. **5:30–6:45 | Resilience & Degradation Demo:**
   - Show `GEMINI_EMBEDDINGS_ENABLED=false` / `SUPABASE_URL=""` -> bot serves seamlessly from `data/faq_snapshot.json` (`degraded` / lexical-only); mention `S6-05` chaos matrix.
6. **6:45–8:00 | Verification Gate & Limitations:**
   - Run `.\.venv\Scripts\python.exe scripts/verify.py --fast --stage 10`; summarize limitations (single-turn, English-first, Gate G1 off by default).

## Offline / No-Wi-Fi Fallback
- Because `APP_ENV=local` serves static files from `public/` and FAQs from `data/faq_snapshot.json`, the entire demo runs 100% offline on `127.0.0.1:5000` without internet access.
