"""Validate Conventional Commit message format and required trailers."""

from __future__ import annotations

import re
import sys
from pathlib import Path

_MAX_SUBJECT_LEN = 72
_ALLOWED_TYPES = "feat|fix|docs|test|refactor|perf|build|ci|chore|data|revert"
_SUBJECT_RE = re.compile(rf"^(?:{_ALLOWED_TYPES})\([a-z][a-z0-9_-]*\): [a-z0-9].*$")
_STAGE_TRAILER_RE = re.compile(r"^Stage:\s*\d{2}\s*$", re.MULTILINE)
_AGENT_TRAILER_RE = re.compile(r"^Agent:\s*\S+\s*$", re.MULTILINE)


def validate_commit_message(message: str) -> list[str]:
    """Return a list of validation errors for a commit message."""
    errors: list[str] = []
    lines = [line.rstrip("\r") for line in message.splitlines()]
    non_comment = [line for line in lines if not line.startswith("#")]
    if not non_comment or not non_comment[0].strip():
        return ["Empty commit message"]

    subject = non_comment[0]
    if len(subject) > _MAX_SUBJECT_LEN:
        errors.append(f"Subject exceeds {_MAX_SUBJECT_LEN} characters ({len(subject)})")
    if subject.endswith("."):
        errors.append("Subject must not end with a trailing period")
    if not _SUBJECT_RE.match(subject):
        errors.append("Subject must match 'type(scope): imperative lower-case subject'")

    full_body = "\n".join(non_comment)
    if not _STAGE_TRAILER_RE.search(full_body):
        errors.append("Missing required trailer: 'Stage: NN' (e.g. 'Stage: 00')")
    if not _AGENT_TRAILER_RE.search(full_body):
        errors.append("Missing required trailer: 'Agent: <tool>/<model>'")
    return errors


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for commit-msg hook and CI validation."""
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: check_commit_msg.py <commit-msg-file>", file=sys.stderr)
        return 1
    msg_path = Path(args[0])
    if not msg_path.exists():
        print(f"Commit message file not found: {msg_path}", file=sys.stderr)
        return 1
    errors = validate_commit_message(msg_path.read_text(encoding="utf-8"))
    if errors:
        for err in errors:
            print(f"COMMIT MSG ERROR: {err}", file=sys.stderr)
        return 1
    print("check_commit_msg: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
