"""Verify documentation completeness, relative links, report metric tracing, and placeholders."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED_DOCS: tuple[str, ...] = (
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "docs/index.md",
    "docs/srs.md",
    "docs/sdd.md",
    "docs/db.md",
    "docs/api.md",
    "docs/security.md",
    "docs/privacy.md",
    "docs/deployment.md",
    "docs/runbook.md",
    "docs/release-checklist.md",
    "docs/test-plan.md",
    "docs/test-report.md",
    "docs/traceability.md",
    "docs/user-manual.md",
    "docs/viva.md",
    "docs/demo-script.md",
    "docs/presentation-outline.md",
    "docs/report/00-frontmatter-abstract.md",
    "docs/report/01-introduction.md",
    "docs/report/02-existing-system-literature.md",
    "docs/report/03-requirement-analysis.md",
    "docs/report/04-system-design.md",
    "docs/report/05-implementation.md",
    "docs/report/06-testing.md",
    "docs/report/07-results-discussion.md",
    "docs/report/08-conclusion-future-scope.md",
    "docs/report/09-references.md",
    "docs/report/10-appendices.md",
)

_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
_PCT_RE = re.compile(r"\b\d+(?:\.\d+)?%")
_PLACEHOLDER_RE = re.compile(r"\[PLACEHOLDER:[^\]]+\]")


def find_missing_docs(root: Path) -> list[str]:
    """Return list of required documentation files missing under root."""
    return [rel for rel in REQUIRED_DOCS if not (root / rel).is_file()]


def find_broken_links(root: Path) -> list[str]:
    """Return list of broken relative markdown links in README.md and docs/**/*.md."""
    broken: list[str] = []
    md_files = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
    for md in md_files:
        if not md.is_file():
            continue
        rel_md = md.relative_to(root).as_posix()
        text = md.read_text(encoding="utf-8")
        for match in _LINK_RE.finditer(text):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target_path = raw_target.split("#", 1)[0]
            if not target_path:
                continue
            resolved = (md.parent / target_path).resolve()
            if not resolved.exists():
                broken.append(f"{rel_md}: broken link -> {raw_target}")
    return broken


def find_untraced_report_metrics(root: Path) -> list[str]:
    """Verify every percentage in 07-results-discussion.md appears in eval/test-report."""
    results_md = root / "docs" / "report" / "07-results-discussion.md"
    if not results_md.is_file():
        return ["docs/report/07-results-discussion.md missing"]

    evidence_corpus = ""
    for p in sorted((root / "docs" / "eval").glob("*.md")):
        evidence_corpus += "\n" + p.read_text(encoding="utf-8")
    test_rep = root / "docs" / "test-report.md"
    if test_rep.is_file():
        evidence_corpus += "\n" + test_rep.read_text(encoding="utf-8")

    untraced: list[str] = []
    for pct in _PCT_RE.findall(results_md.read_text(encoding="utf-8")):
        if pct not in evidence_corpus:
            untraced.append(f"docs/report/07-results-discussion.md: untraced metric {pct}")
    return untraced


def list_placeholders(root: Path) -> list[str]:
    """Return all [PLACEHOLDER: ...] markers found in docs/."""
    found: list[str] = []
    for md in sorted((root / "docs").rglob("*.md")):
        rel = md.relative_to(root).as_posix()
        for match in _PLACEHOLDER_RE.finditer(md.read_text(encoding="utf-8")):
            found.append(f"{rel}: {match.group(0)}")
    return found


def main() -> int:
    """CLI entrypoint for Stage 10 documentation checks."""
    root = Path(".")
    errors: list[str] = []
    errors.extend(f"Missing required doc: {m}" for m in find_missing_docs(root))
    errors.extend(find_broken_links(root))
    errors.extend(find_untraced_report_metrics(root))

    placeholders = list_placeholders(root)
    if placeholders:
        print(f"check_docs: {len(placeholders)} human placeholder(s) remaining (H-9):")
        for item in placeholders:
            print(f"  - {item}")

    if errors:
        for err in errors:
            print(f"DOCS ERROR: {err}", file=sys.stderr)
        return 1
    print("check_docs: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
