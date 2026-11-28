"""Scan repository files for accidental secrets or private keys."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("supabase_secret_key", re.compile(r"sb_secret_[A-Za-z0-9_-]{10,}")),
    ("gemini_api_key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("jwt_token", re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |)PRIVATE KEY-----")),
    (
        "generic_secret_assignment",
        re.compile(r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"\s]{16,}['\"]"),
    ),
)

ALLOWLISTED_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "sb_secret_xxxxxxxx",
        "AIzaSy_placeholder_key_only",
        "change-me-in-local-dev",
        "change-me-in-production",
    }
)

_SKIP_DIRS = frozenset(
    {".git", ".venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
)


def scan_text(text: str, filename: str) -> list[str]:
    """Return a list of secret finding descriptions in text."""
    findings: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for name, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                token = match.group(0)
                if any(placeholder in token for placeholder in ALLOWLISTED_PLACEHOLDERS):
                    continue
                if filename == "scripts/scan_secrets.py" or filename.endswith(
                    "test_scan_secrets.py"
                ):
                    continue
                findings.append(f"{filename}:{line_no}: matched {name}")
    return findings


def _tracked_files(root: Path) -> list[Path]:
    try:
        res = subprocess.run(
            ["git", "ls-files", "-z"],  # noqa: S607
            cwd=root,
            capture_output=True,
            text=False,
            check=True,
        )
        raw_paths = [p.decode("utf-8") for p in res.stdout.split(b"\x00") if p]
        return [root / p for p in raw_paths if (root / p).is_file()]
    except (subprocess.SubprocessError, OSError):
        files: list[Path] = []
        for path in root.rglob("*"):
            if path.is_file() and not any(part in _SKIP_DIRS for part in path.parts):
                files.append(path)
        return files


def scan_repo(root: Path | None = None) -> list[str]:
    """Scan all tracked files in the repository for secret patterns."""
    repo_root = root or Path(".")
    all_findings: list[str] = []
    for path in _tracked_files(repo_root):
        rel = path.relative_to(repo_root).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        all_findings.extend(scan_text(content, rel))
    return all_findings


def scan_history(root: Path | None = None) -> list[str]:
    """Scan full git commit history patches for accidental secrets."""
    repo_root = root or Path(".")
    git_exe = shutil.which("git") or "git"
    try:
        res = subprocess.run(  # noqa: S603
            [git_exe, "log", "-p", "--all", "--no-color"],
            cwd=repo_root,
            capture_output=True,
            text=False,
            check=True,
        )
    except (subprocess.SubprocessError, OSError):
        return []
    text = res.stdout.decode("utf-8", errors="replace")
    findings: list[str] = []
    cur_file = "<git-history>"
    for line in text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            continue
        if line.startswith("+") and not line.startswith("+++"):
            findings.extend(scan_text(line[1:], cur_file))
    return findings


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for secret scanning."""
    parser = argparse.ArgumentParser(
        description="Scan repo (and optionally git history) for secrets."
    )
    parser.add_argument("--history", action="store_true", help="Also scan full git commit history")
    args = parser.parse_args(argv)

    findings = scan_repo()
    if args.history:
        findings.extend(scan_history())
    if findings:
        for item in findings:
            print(f"SECRET FINDING: {item}", file=sys.stderr)
        return 1
    print("scan_secrets: clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
