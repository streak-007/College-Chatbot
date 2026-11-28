"""Read the current stage number from docs/PROGRESS.md."""

from __future__ import annotations

import re
import sys
from pathlib import Path

_STAGE_RE = re.compile(r"\*\*Current Stage:\*\*\s*`?(\d+)`?")


def parse_current_stage(progress_text: str) -> int:
    """Extract the current stage integer from PROGRESS.md text."""
    match = _STAGE_RE.search(progress_text)
    if not match:
        raise ValueError("Could not find '**Current Stage:** <N>' in docs/PROGRESS.md")
    return int(match.group(1))


def main(progress_path: Path | None = None) -> int:
    """CLI entrypoint to print the current stage number."""
    target = progress_path or Path("docs/PROGRESS.md")
    if not target.exists():
        print(f"ERROR: {target} not found", file=sys.stderr)
        return 1
    try:
        stage = parse_current_stage(target.read_text(encoding="utf-8"))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(stage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
