"""Unit tests for Supabase SQL migration security invariants (S1-09)."""

from __future__ import annotations

import re
from pathlib import Path

_CREATE_TABLE_RE = re.compile(r"create\s+table\s+([a-z0-9_.]+)", re.IGNORECASE)
_RLS_ENABLE_RE = re.compile(
    r"alter\s+table\s+([a-z0-9_.]+)\s+enable\s+row\s+level\s+security", re.IGNORECASE
)


def test_sql_migration_enables_rls_on_every_table() -> None:
    """S1-09: Every CREATE TABLE in 0001_init.sql has ENABLE ROW LEVEL SECURITY."""
    sql = Path("supabase/migrations/0001_init.sql").read_text(encoding="utf-8")
    tables = {m.group(1).lower() for m in _CREATE_TABLE_RE.finditer(sql)}
    rls_tables = {m.group(1).lower() for m in _RLS_ENABLE_RE.finditer(sql)}

    assert len(tables) >= 5
    assert tables.issubset(rls_tables)
    assert "revoke all on" in sql.lower()
