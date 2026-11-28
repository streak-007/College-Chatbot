# ADR-0001: Python 3.12 + Flask on Vercel with Static UI

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
The JCET Hubballi FAQ Chatbot needs a free-tier hosting platform, a backend capable of running lexical TF-IDF retrieval (`scikit-learn`), and a fast static frontend. The reference mini-project (`College_FAQ_AI_Chatbot_Mini_Project.pdf`) uses Python + Flask.

## Decision
Use **Python 3.12 + Flask** deployed as a single zero-config Vercel Function (`app.py` exporting `app` from `create_app()`), with all frontend static assets served from `public/` by Vercel's CDN.

## Alternatives
- **Next.js / TypeScript:** Better native Vercel DX, but diverges from the Python/Flask reference project and viva requirements, and lacks `scikit-learn` natively.
- **Render / Railway:** Free tiers sleep on cold requests or have tighter monthly hour caps.

## Consequences
- Fits within Vercel Hobby's 500 MB uncompressed Python function limit (target < 350 MB) by excluding tests, docs, scripts, and golden data via `vercel.json`.
- `app.static_folder` is ignored on Vercel; static UI must live in `public/`.
- Must remain non-commercial/personal use on Vercel Hobby.
