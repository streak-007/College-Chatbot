# Chapter 6 — Testing

## 6.1 Test Strategy & Levels
As defined in [docs/test-plan.md](../test-plan.md) and [docs/test-report.md](../test-report.md), testing spans:
- **Static & Rule Gates:** `ruff format`, `ruff check`, `mypy --strict`, `bandit`, `pip-audit`, `scripts/check_rules.py`, `scripts/scan_secrets.py --history`, `scripts/validate_kb.py`, and `scripts/check_docs.py`.
- **Unit & Integration Tests (`tests/unit/`):** Offline, deterministic tests covering retrieval, PII redaction, grounding, admin authz matrix (`S7-01`), `url_map` meta-test (`S7-02`), Part 3.7 chaos matrix (`S6-05`), `1,000`-input seeded fuzzing (`S8-02`), canary PII/secret checks (`S8-03`), and `smoke.py` (`S9-01`).
- **End-to-End & Accessibility (`tests/e2e/`):** Playwright Chromium + `axe-core` on `/` (`320px` & `1280px`), `/admin/` (login & dashboard), and `640px` (`200%` zoom reflow) with `prefers-reduced-motion: reduce`.
- **Performance (`@pytest.mark.slow`, `scripts/load_smoke.py`):** Local p95 latency (`< 800 ms`) and async flood rate-limit verification (`429` under flood, `0` 5xx).

## 6.2 Traceability
`scripts/trace_matrix.py --check --all` verifies that every requirement (`FR-01`–`FR-14` and `NFR-01`–`NFR-10`) has at least one tagged `@pytest.mark.req(...)` test in [docs/traceability.md](../traceability.md) (`0` requirements missing).
