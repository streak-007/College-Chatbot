"""Unit tests for scripts.check_rules (S0-08)."""

from __future__ import annotations

from pathlib import Path

from scripts.check_rules import check_all


def _setup_minimal_repo(tmp_path: Path) -> None:
    (tmp_path / "jcetbot").mkdir()
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "public").mkdir()
    (tmp_path / "docs" / "decisions").mkdir(parents=True)
    (tmp_path / ".github").mkdir()
    (tmp_path / ".cursor" / "rules").mkdir(parents=True)

    pointer = (
        "Read and obey AGENTS.md in the repository root before doing anything. "
        "It is the canonical instruction file.\n"
    )
    for rel in (
        "CLAUDE.md",
        "GEMINI.md",
        ".github/copilot-instructions.md",
        ".cursor/rules/00-project.mdc",
    ):
        (tmp_path / rel).write_text(pointer, encoding="utf-8")

    (tmp_path / "docs" / "dependencies.md").write_text("Flask\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("Flask==3.1.3\n", encoding="utf-8")
    (tmp_path / "jcetbot" / "config.py").write_text(
        '"""Config."""\nimport os\nX = os.environ.get("A", "")\n', encoding="utf-8"
    )
    (tmp_path / "tests" / "unit" / "test_config.py").write_text("", encoding="utf-8")


def test_check_rules_catches_print_environ_and_gemini_literal(tmp_path: Path) -> None:
    """S0-08: Catches print(), os.environ outside config.py, and hard-coded gemini- literal."""
    _setup_minimal_repo(tmp_path)
    (tmp_path / "jcetbot" / "bad.py").write_text(
        '"""Bad module."""\nimport os\nprint("debug")\nVAL = os.environ["X"]\nMODEL = "gemini-3"\n',
        encoding="utf-8",
    )
    (tmp_path / "tests" / "unit" / "test_bad.py").write_text("", encoding="utf-8")

    errors = check_all(tmp_path)
    assert any("R-05.3" in err and "print" in err for err in errors)
    assert any("R-05.4" in err and "os.environ" in err for err in errors)
    assert any("R-05.4" in err and "provider literal" in err for err in errors)


def test_check_rules_passes_clean_fixture(tmp_path: Path) -> None:
    """Clean minimal fixture has zero rule violations."""
    _setup_minimal_repo(tmp_path)
    assert check_all(tmp_path) == []
