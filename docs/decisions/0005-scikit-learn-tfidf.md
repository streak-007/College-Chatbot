# ADR-0005: Pure-Python TF-IDF Lexical Retrieval (instead of `scikit-learn`)

- **Status:** Accepted (Pure-Python TF-IDF)
- **Date:** 2026-11-28

## Context
Stage 2 requires dual TF-IDF lexical retrieval (word 1–2-grams + `char_wb` 3–5-grams) with cosine similarity. Installing `scikit-learn==1.9.1` and `numpy==2.4.6` in `.venv` (`win_amd64`) pulled in `scipy==1.17.1`, `joblib==1.6.0`, `narwhals==2.29.0`, `cloudpickle==3.1.3`, and `threadpoolctl==3.8.0` for a measured combined install size of **225.29 MB**, exceeding the Stage 2 `150 MB` threshold (`STOP IF`).

## Decision
Implement `jcetbot/core/lexical.py` in **pure Python** (`math` + `collections.Counter` from stdlib) using the exact §3.5 formulas (`idf(t) = ln((1+N)/(1+df(t))) + 1`, L2-normalized cosine similarity for word 1–2-grams and `char_wb` 3–5-grams). Do not add `scikit-learn` or `numpy` to `requirements.txt`.

## Alternatives
- **Keep `scikit-learn==1.9.1` + `numpy==2.4.6` (225.29 MB):** Matches the PDF reference stack, but adds 225.29 MB (mainly `scipy`) and slower serverless cold starts.

## Consequences
- **0 MB** extra runtime dependencies; keeps the Vercel serverless bundle minimal and cold starts fast.
- Zero external ML dependency CVEs or ABI/wheel issues across platforms.
- `LexicalIndex` API (`build`, `query`, `Candidate`) remains identical for downstream stages.
