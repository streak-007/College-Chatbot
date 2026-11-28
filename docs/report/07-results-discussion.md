# Chapter 7 — Results & Discussion

All numbers below are copied directly from `docs/eval/stage-02-dev.md`, `docs/eval/final-test.md`, `docs/eval/grounding.md`, and `docs/test-report.md`.

## 7.1 Retrieval Evaluation (`docs/eval/stage-02-dev.md`, `docs/eval/final-test.md`)
| Split & Variant | In-Scope Top-1 | In-Scope Top-3 | OOS False-Answer | Source |
|---|---|---|---|---|
| `dev` (`lexical`) | `92.86%` | `100.00%` | `0.00%` | [docs/eval/stage-02-dev.md](../eval/stage-02-dev.md) |
| `test` (`lexical`, frozen) | `76.00%` | `88.00%` | `50.00%` | [docs/eval/final-test.md](../eval/final-test.md) |

> **Note:** Frozen `test` split hybrid evaluation (`>= 90%` Top-1, `>= 97%` Top-3, `<= 5%` OOS) is `NOT RUN` pending human H-4/H-6 (`GEMINI_API_KEY` + Gate G1) to record `tests/fixtures/embeddings.json`.

## 7.2 Grounding Validator (`docs/eval/grounding.md`)
- **Cases evaluated:** `32` (`data/golden/composer_cases.jsonl`)
- **Matched expected:** `32/32`
- **Grounding violations accepted:** `0`

## 7.3 Coverage, Security & Footprint (`docs/test-report.md`, `docs/quotas.md`)
- **Overall coverage:** `89.11%` (gate `>= 85%`)
- **Core coverage (`jcetbot/core`):** `95.45%` (gate `>= 95%`)
- **Security coverage (`jcetbot/security`):** `98.77%` (gate `>= 95%`)
- **Local `.venv` site-packages footprint:** `283.62 MB` (target `< 350 MB`; `vercel build` `NOT RUN` pending human H-2).

## 7.4 Limitations
- **Gemini Terms Gate (Gate G1):** Production Gemini flags remain `false` (`R-03.11`) due to under-18 terms restrictions (`docs/decisions/0003-gemini-terms-gate.md`).
- **Free-Tier Constraints:** Supabase Free pauses after 7 days of inactivity (mitigated by daily cron); Vercel Hobby limits Python bundles to `500 MB` and `1` cron/day.
- **Unverified Human-Gated Items:** Live Supabase/Gemini/Vercel checks (`H-2`, `H-3`, `H-4/H-6`, `H-5`, `H-8`) and manual screen-reader/real-phone checks remain `NOT RUN` until human setup.
