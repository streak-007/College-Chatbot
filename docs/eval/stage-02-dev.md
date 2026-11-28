# Stage 02/06 Retrieval Evaluation (`dev` split, `lexical`)

## Summary
| Metric | Value | Gate |
|---|---|---|
| In-scope Top-1 | 92.86% (42 items) | >= 80% |
| In-scope Top-3 | 100.00% (42 items) | >= 92% |
| OOS false-answer | 0.00% (5 items) | <= 10% |
| Query p95 latency | 3.80 ms | — |

Thresholds: `lambda=0.5`, `alpha=0.6`, `tau_direct=0.32`, `tau_sem=0.45`, `tau_suggest=0.12`, `delta=0.02`.

## Per-Type Breakdown
| Type | Pass | Total | Rate |
|---|---|---|---|
| abbreviation | 8 | 9 | 88.89% |
| compound | 0 | 4 | 0.00% |
| in_scope | 14 | 14 | 100.00% |
| oos_college_unknown | 0 | 11 | 0.00% |
| oos_general | 5 | 5 | 100.00% |
| paraphrase | 14 | 14 | 100.00% |
| typo | 3 | 5 | 60.00% |

## Worst Misses (up to 15)
- `dev-006` (typo): expected `contact-address`, got `about-jcet-overview` (route=suggest, score=0.3044) — wher is jcet hubli loacted
- `dev-037` (typo): expected `library-timings`, got `policy-id-card-unknown` (route=lexical, score=0.7237) — libary koha barcode id card
- `dev-040` (abbreviation): expected `contact-address`, got `about-jcet-overview` (route=suggest, score=0.2747) — jcet hubli pincode
