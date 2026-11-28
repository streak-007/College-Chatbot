# JCET Hubballi FAQ Chatbot — User & Admin Manual

## 1. Public Chatbot Usage
- Open the web UI (`/`), click any starter question chip or type a question (1–300 chars), and press **Send**.
- Do **not** enter personal details (phone numbers, emails, Aadhaar, or USN); the system redacts PII automatically.
- If the bot cannot answer confidently, it shows up to 3 related questions or directs you to the JCET Hubballi office (`0836-2002117`, `contactus@jcethbl.edu.in`).

## 2. Admin Console (`/admin/`)

### Signing In & Out
- Navigate to `/admin/` (protected by `<meta name="robots" content="noindex, nofollow">` and `robots.txt`).
- Enter your admin email and password. The session token is held **in memory only** (never `localStorage`, `sessionStorage`, or cookies).
- Click **Sign out** when finished to clear the in-memory token.

### Adding or Updating an FAQ
1. Click **New FAQ** (or **Edit** on an existing row in the Knowledge Base table).
2. Fill in `slug` (kebab-case), `category`, `question`, `aliases`, `keywords`, `answer`, `facts` (one or more IDs from `data/facts.json`), `source_type`, `source_url` (required unless `source_type = college_office`), `status`, and `last_verified` (`YYYY-MM-DD`, required for `approved`).
3. **Grounding & provenance rules (`R-04.2`):** Every number, phone, email, and URL in `answer` must appear in the cited `facts` IDs; otherwise the server rejects the write with HTTP `422`.
4. Click **Save FAQ**. The server invalidates the KB cache immediately and records an `admin_audit` row.
5. Use **Archive FAQ** (instead of deleting) to transition an outdated entry to `archived`.

### Reviewing Unanswered Queries & Feedback
- Check **Unanswered Queries** for frequent fallback/suggest questions. Click **Create FAQ from this** to pre-fill the editor with that question.
- Check **Recent Feedback** for `-1` ratings and comments to spot stale or unclear answers.
- Use **How would the bot answer? (Preview)** to test routing (`GET /api/admin/preview?q=`) without logging to `chat_logs` or invoking the LLM.

### Reindexing & Exporting
- **Reindex Embeddings** calls `POST /api/admin/reindex` (returns `409` when `GEMINI_EMBEDDINGS_ENABLED=false` or daily budget is exhausted).
- **Export JSON** downloads all FAQs via `GET /api/admin/export`.

### Monthly KB Review Checklist
1. Export and inspect all `approved` FAQs whose `last_verified` date is > 90 days old.
2. Verify fees, intake, timings, and contact details against `jcethbl.edu.in` or the college office.
3. Update `data/facts.json` / FAQs, set `last_verified` to today's date, and run `scripts/validate_kb.py`.
4. Review **Unanswered Queries** and promote recurring valid college questions to `draft` → `needs_review` → `approved`.
5. Run `POST /api/admin/reindex` if embeddings are enabled, and confirm `/api/chat` preview matches expected answers.
