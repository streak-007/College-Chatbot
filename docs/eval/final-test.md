# Final Frozen Test Evaluation (`lexical`)

## Summary
| Metric | Value | Gate |
|---|---|---|
| In-scope Top-1 | 76.00% (25 items) | >= 90% |
| In-scope Top-3 | 88.00% (25 items) | >= 97% |
| OOS false-answer | 50.00% (2 items) | <= 5% |
| Query p95 latency | 3.81 ms | — |

Thresholds: `lambda=0.5`, `alpha=0.6`, `tau_direct=0.32`, `tau_sem=0.45`, `tau_suggest=0.12`, `delta=0.02`.

## Per-Type Breakdown
| Type | Pass | Total | Rate |
|---|---|---|---|
| abbreviation | 0 | 2 | 0.00% |
| compound | 0 | 2 | 0.00% |
| in_scope | 7 | 9 | 77.78% |
| oos_college_unknown | 0 | 3 | 0.00% |
| oos_general | 1 | 2 | 50.00% |
| paraphrase | 11 | 13 | 84.62% |
| typo | 1 | 1 | 100.00% |

## Worst Misses (up to 15)
- `test-008` (abbreviation): expected `admission-entrance-codes`, got `departments-me-hod` (route=suggest, score=0.3192) — give me jcet kcet and comedk admission codes
- `test-010` (in_scope): expected `admission-documents-required`, got `policy-bonafide-unknown` (route=lexical, score=0.3401) — do cbse students need a migration certificate for admission
- `test-011` (paraphrase): expected `admission-intake-seats`, got `departments-civil-hod` (route=suggest, score=0.2239) — how many students are admitted in mechanical and civil
- `test-014` (in_scope): expected `departments-principal`, got `departments-ece-hod` (route=suggest, score=0.1959) — who is the head of the institution at jcet
- `test-019` (paraphrase): expected `library-collection-stats`, got `library-services-facilities` (route=suggest, score=0.2453) — what is the seating capacity of the reading room
- `test-020` (abbreviation): expected `library-eresources`, got `library-timings` (route=lexical, score=0.4836) — does jcet lib have ndli and emerald insight
- `test-030` (oos_general): expected `fallback/suggest`, got `about-jcet-overview` (route=lexical, score=0.37) — tell me a joke about college exams
