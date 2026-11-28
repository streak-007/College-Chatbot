"""Machine-checkable project rules enforced across the repository."""

from __future__ import annotations

import ast
import hashlib
import re
import subprocess
import sys
from pathlib import Path

_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+$")
_POINTER_SENTENCE = (
    "Read and obey AGENTS.md in the repository root before doing anything. "
    "It is the canonical instruction file."
)
_POINTER_FILES = (
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".cursor/rules/00-project.mdc",
)
_FORBIDDEN_PUBLIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("innerHTML", re.compile(r"\binnerHTML\b")),
    ("outerHTML", re.compile(r"\bouterHTML\b")),
    ("eval(", re.compile(r"\beval\s*\(")),
    ("document.write", re.compile(r"\bdocument\.write\b")),
    ("inline_script", re.compile(r"<script(?![^>]*\bsrc\s*=)[^>]*>", re.IGNORECASE)),
    ("inline_style", re.compile(r"\bstyle\s*=", re.IGNORECASE)),
    ("insecure_http", re.compile(r"http://")),
    ("supabase_ref", re.compile(r"SUPABASE", re.IGNORECASE)),
    ("gemini_ref", re.compile(r"GEMINI", re.IGNORECASE)),
)
_ADR_HEADINGS = ("## Context", "## Decision", "## Alternatives", "## Consequences")
_MAX_FILE_LINES = 400


def _check_ast_node(node: ast.AST, rel: str, errors: list[str]) -> None:
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in {"print", "breakpoint"}
    ):
        errors.append(f"R-05.3: {rel}:{node.lineno} calls {node.func.id}()")
    if isinstance(node, ast.Import) and any(a.name == "pdb" for a in node.names):
        errors.append(f"R-05.3: {rel}:{node.lineno} imports pdb")
    if rel == "jcetbot/config.py":
        return
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "os"
        and node.attr in {"environ", "getenv"}
    ):
        errors.append(f"R-05.4: {rel}:{node.lineno} accesses os.{node.attr}")
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        lower = node.value.lower()
        if any(tok in lower for tok in ("gemini-", "https://generativelanguage", ".supabase.co")):
            errors.append(f"R-05.4: {rel}:{node.lineno} contains hard-coded provider literal")


def _check_python_ast(py_file: Path, rel: str, errors: list[str]) -> None:
    text = py_file.read_text(encoding="utf-8")
    if len(text.splitlines()) > _MAX_FILE_LINES:
        errors.append(f"R-05.2: {rel} exceeds {_MAX_FILE_LINES} lines")
    if not rel.startswith("jcetbot/"):
        return

    tree = ast.parse(text, filename=rel)
    for node in ast.walk(tree):
        _check_ast_node(node, rel, errors)


def _check_requirements(root: Path, errors: list[str]) -> None:
    deps_doc = root / "docs" / "dependencies.md"
    deps_text = deps_doc.read_text(encoding="utf-8").lower() if deps_doc.exists() else ""
    for req_file in sorted(root.glob("requirements*.txt")):
        rel = req_file.relative_to(root).as_posix()
        for idx, raw in enumerate(req_file.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if not _PIN_RE.match(line):
                errors.append(f"R-03.9: {rel}:{idx} must be pinned as name==x.y.z (got {line!r})")
                continue
            if req_file.name == "requirements.txt":
                pkg = line.split("==", 1)[0].lower()
                if pkg not in deps_text:
                    errors.append(f"R-03.9: runtime dep {pkg!r} missing from docs/dependencies.md")


def _check_public(root: Path, errors: list[str]) -> None:
    public_dir = root / "public"
    if not public_dir.exists():
        return
    for path in sorted(public_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".html", ".js", ".mjs", ".css"}:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for label, pattern in _FORBIDDEN_PUBLIC_PATTERNS:
            if pattern.search(text):
                errors.append(f"R-03.5: {rel} contains forbidden pattern {label}")


def _check_docs_and_pointers(root: Path, errors: list[str]) -> None:
    for rel in _POINTER_FILES:
        path = root / rel
        if not path.exists():
            errors.append(f"R-10.2: missing pointer file {rel}")
            continue
        if path.read_text(encoding="utf-8").strip() != _POINTER_SENTENCE:
            errors.append(f"R-10.2: {rel} must contain only the canonical pointer sentence")

    decisions_dir = root / "docs" / "decisions"
    if decisions_dir.exists():
        for adr in sorted(decisions_dir.glob("*.md")):
            text = adr.read_text(encoding="utf-8")
            for heading in _ADR_HEADINGS:
                if heading not in text:
                    errors.append(f"R-08.1: {adr.name} missing heading {heading!r}")


def _check_unit_test_presence(root: Path, errors: list[str]) -> None:
    jcetbot_dir = root / "jcetbot"
    if not jcetbot_dir.exists():
        return
    for py_file in sorted(jcetbot_dir.rglob("*.py")):
        if py_file.name == "__init__.py":
            continue
        expected = root / "tests" / "unit" / f"test_{py_file.stem}.py"
        if not expected.exists():
            rel = py_file.relative_to(root).as_posix()
            errors.append(f"R-06.1: {rel} lacks unit test {expected.relative_to(root).as_posix()}")


def _check_tracked_env(root: Path, errors: list[str]) -> None:
    try:
        res = subprocess.run(
            ["git", "ls-files", ".env"],  # noqa: S607
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        if res.stdout.strip():
            errors.append("R-03.1: .env is tracked in git")
    except (subprocess.SubprocessError, OSError):
        pass


def _check_golden_checksum(root: Path, errors: list[str]) -> None:
    test_jsonl = root / "data" / "golden" / "test.jsonl"
    test_sha = root / "data" / "golden" / "test.sha256"
    if not test_jsonl.exists() and not test_sha.exists():
        return
    if not test_jsonl.exists() or not test_sha.exists():
        errors.append("R-06.5: both data/golden/test.jsonl and test.sha256 must exist")
        return
    actual = hashlib.sha256(test_jsonl.read_bytes()).hexdigest()
    expected = test_sha.read_text(encoding="utf-8").strip()
    if actual != expected:
        errors.append(f"R-06.5: test.jsonl sha256 {actual} != {expected}")


def check_all(root: Path | None = None) -> list[str]:
    """Run all automated rule checks under root and return error strings."""
    repo_root = root or Path(".")
    errors: list[str] = []
    _check_tracked_env(repo_root, errors)
    _check_requirements(repo_root, errors)
    _check_public(repo_root, errors)
    _check_docs_and_pointers(repo_root, errors)
    _check_unit_test_presence(repo_root, errors)
    _check_golden_checksum(repo_root, errors)

    for folder in ("jcetbot", "scripts"):
        target = repo_root / folder
        if not target.exists():
            continue
        for py_file in sorted(target.rglob("*.py")):
            rel = py_file.relative_to(repo_root).as_posix()
            _check_python_ast(py_file, rel, errors)
    return errors


def main() -> int:
    """CLI entrypoint for rule checking."""
    errors = check_all()
    if errors:
        for err in errors:
            print(f"RULE VIOLATION: {err}", file=sys.stderr)
        return 1
    print("check_rules: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
