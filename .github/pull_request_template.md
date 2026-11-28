## Stage & Linked Requirements
- Stage: `NN`
- Linked Requirements: `FR-xx`, `NFR-xx`

## Summary (<= 10 lines)
-

*(Attach screenshots for any UI changes.)*

## Verification Evidence
Paste the last ~30 lines of `python scripts/verify.py --stage NN`:

```text
```

## Rules Self-Audit & ADRs
- Rules checklist updated: `docs/rules-checklist.md`
- ADRs added/updated: `docs/decisions/`

## Risk & Rollback
- How to revert: `git revert -m 1 <merge-commit-sha>` (or Vercel Instant Rollback if deployed).

## Checklist
- [ ] Tests added/updated for all changed behavior
- [ ] Docs updated (`docs/PROGRESS.md`, `CHANGELOG.md`, `docs/stage-reports/stage-NN.md`, etc.)
- [ ] No secrets committed (`.env` ignored, scanner clean)
- [ ] No new dependencies added without an ADR and `docs/dependencies.md` row
- [ ] Production AI flags (`GEMINI_*_ENABLED`) remain `false`

## Reviewer-Pass Summary
- Reviewer model:
- Findings:
- Resolution:
