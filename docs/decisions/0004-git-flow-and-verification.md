# ADR-0004: GitHub Flow and Mechanical Verification

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
Multiple coding agents and models may work across stages. Relying on prose instructions or agent self-reporting risks skipped tests, weakened thresholds, secret leaks, or messy git history.

## Decision
Use **GitHub Flow** with stage branches (`stage/NN-slug`), Conventional Commits carrying `Stage: NN` and `Agent: <tool>/<model>` trailers, squash-merges by the human, and `v0.NN.0` / `v1.0.0` tags. Enforce rules mechanically via `scripts/verify.py`, `scripts/check_rules.py`, `scripts/scan_secrets.py`, `scripts/check_commit_msg.py`, pre-commit hooks, GitHub Actions CI, and cross-model stage reviews (§9.1).

## Alternatives
- **GitFlow:** Unnecessary branch overhead for a single-team, staged project.
- **Manual checklist only:** Prone to human/agent oversight.

## Consequences
- Every stage has an objective pass/fail gate (`python scripts/verify.py --stage N`).
- Agents never merge PRs, tag releases, or deploy to production.
- Independent cross-model review verifies every stage report against a fresh clone.
