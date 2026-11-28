# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Stage 0 governance & scaffold (`AGENTS.md`, pointer files, hygiene files, ADRs 0001–0004, `docs/PROGRESS.md`, `docs/ASSUMPTIONS.md`, `docs/BLOCKERS.md`, `docs/rules-checklist.md`, `docs/quotas.md`, `docs/dependencies.md`).
- Verification and rule-enforcement scripts (`scripts/verify.py`, `scripts/check_rules.py`, `scripts/scan_secrets.py`, `scripts/check_commit_msg.py`, `scripts/current_stage.py`, `scripts/smoke.py`) with unit tests.
- Pre-commit configuration (`.pre-commit-config.yaml`) and GitHub Actions CI workflow (`.github/workflows/ci.yml`).
- Minimal Flask application (`app.py`, `jcetbot/config.py`, `jcetbot/logging_setup.py`, `jcetbot/errors.py`, `jcetbot/security/headers.py`, `jcetbot/api/health.py`) with `/api/health` endpoint and security headers.
- Vercel configuration (`vercel.json`) and accessible static placeholder (`public/index.html`, `public/robots.txt`, `public/favicon.svg`).
