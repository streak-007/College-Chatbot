# Dependencies (`docs/dependencies.md`)

> Per rule **R-03.9**, every runtime and dev dependency is exact-pinned (`==`) and recorded here with its version, purpose, license, and justification over stdlib.

## Runtime Dependencies (`requirements.txt`)

| Name | Version | Purpose | License | Why not stdlib |
|---|---|---|---|---|
| `Flask` | `3.1.3` | WSGI web framework & Vercel zero-config runtime | `BSD-3-Clause` | Routing, JSON responses, error handling, and WSGI lifecycle are far cleaner and safer than `http.server` |
| `httpx` | `0.29.0` | Thin REST client for Supabase PostgREST/RPC/Auth (ADR-0002) | `BSD-3-Clause` | Clean timeouts, `MockTransport` for offline tests, and explicit `apikey` header control |
| `google-genai` | `3.6.1` | Flag-gated Gemini embeddings & grounded composer (ADR-0007) | `Apache-2.0` | Official Google GenAI SDK with `EmbedContentConfig` (`output_dimensionality`) & structured JSON `GenerateContentConfig` |
| `jsonschema` | `4.26.0` | Runtime FAQ schema validation in Admin API (`jcetbot/core/kb_validation.py`) | `MIT` | Draft-2020-12 schema validation is not in stdlib |

## Development Dependencies (`requirements-dev.txt`)

| Name | Version | Purpose | License | Why not stdlib |
|---|---|---|---|---|
| `Flask` | `3.1.3` | Runtime framework (included for single-command dev install) | `BSD-3-Clause` | See above |
| `httpx` | `0.29.0` | Runtime REST client (included for single-command dev install) | `BSD-3-Clause` | See above |
| `google-genai` | `3.6.1` | Runtime Gemini SDK (flag-gated; included for single-command dev install) | `Apache-2.0` | See above |
| `pytest` | `9.2.0` | Test runner and markers (`@pytest.mark.req`) | `MIT` | Parametrization, fixtures, marker filtering, and plugins exceed `unittest` |
| `pytest-cov` | `7.1.0` | Branch coverage reporting and 85% gate | `MIT` | Integrates `coverage.py` threshold enforcement into `pytest` |
| `ruff` | `0.17.6` | Fast linter (`C901`, `PLR0915`, `T20`, `S`) and formatter | `MIT` | Replaces flake8/isort/black in one fast binary |
| `mypy` | `2.4.1` | Static type checker (`--strict`) | `MIT` | Enforces type annotations across `jcetbot/` and `scripts/` |
| `bandit` | `1.9.4` | Static security analyzer for Python | `Apache-2.0` | Detects common Python security anti-patterns |
| `pip-audit` | `2.10.1` | Dependency vulnerability scanner | `Apache-2.0` | Checks pinned dependencies against PyPA/OSV advisories |
| `pre-commit` | `4.7.0` | Git hook manager for pre-commit and commit-msg | `MIT` | Standardizes local hook execution |
| `jsonschema` | `4.26.0` | JSON Schema validation (used for KB/data in Stage 1+) | `MIT` | Draft-2020-12 schema validation is not in stdlib |
| `types-jsonschema` | `4.26.0.20261006` | Mypy type stubs for `jsonschema` | `Apache-2.0` | Required by `mypy --strict` (`ignore_missing_imports = false`) |
| `pytest-playwright` | `0.10.0` | Browser E2E testing (`--e2e`) | `Apache-2.0` | Real browser DOM, keyboard, viewport, and screenshot tests |
| `axe-playwright-python` | `0.1.9` | Automated WCAG 2.2 AA accessibility audit | `MIT` | Runs `axe-core` inside Playwright against local pages |
