"""Role-based, audited, read-only access to the bank customer data.

Design (defence in depth):
  1. sql_guard.validate_select  - only one plain SELECT statement.
  2. Per-role data: each role gets its OWN in-memory database that contains only the
     columns that role may see (identifiers dropped or masked). The raw table is dropped
     before any user SQL runs, so there is nothing to "bypass" with clever SQL.
  3. External access is disabled and the configuration is locked.
  4. A row cap and a time limit stop runaway queries.
  5. Every attempt (allowed, blocked or failed) is written to an audit log.
"""
from __future__ import annotations

import glob
import json
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import duckdb

from sql_guard import UnsafeSQL, validate_select

MAX_ROWS = 1000
TIMEOUT_SECONDS = 5.0
AUDIT_PATH = "audit_log.jsonl"

IDENTIFIER_COLUMNS = ("RowNumber", "CustomerId", "Surname")


@dataclass(frozen=True)
class Role:
    name: str
    description: str
    # SELECT expression list that builds the "customers" table for this role.
    # "{cols}" is replaced by the non-identifier columns.
    identifier_select: str
    can_read_audit: bool = False


ROLES: dict[str, Role] = {
    "viewer": Role(
        name="viewer",
        description="Sees business columns only. Customer identifiers are removed.",
        identifier_select="",
    ),
    "analyst": Role(
        name="analyst",
        description="Identifiers are masked (hashed ID, surname initial only).",
        identifier_select=(
            "substr(md5(CAST(CustomerId AS VARCHAR)), 1, 8) AS CustomerRef, "
            "substr(Surname, 1, 1) || '***' AS SurnameMasked, "
        ),
    ),
    "admin": Role(
        name="admin",
        description="Full access to raw data and the audit log.",
        identifier_select="CustomerId, Surname, ",
        can_read_audit=True,
    ),
}


class AccessDenied(PermissionError):
    """Raised for an unknown role or a disallowed action."""


def _source_csv() -> str:
    files = sorted(glob.glob("data/*.csv"))
    if not files:
        raise FileNotFoundError("no CSV found in data/")
    return files[0]


def open_role_connection(role_name: str, csv_path: str | None = None) -> duckdb.DuckDBPyConnection:
    """Return a locked, in-memory connection whose `customers` table is shaped for the role."""
    if role_name not in ROLES:
        raise AccessDenied(f"unknown role: {role_name!r}")
    role = ROLES[role_name]
    csv_path = csv_path or _source_csv()

    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE _raw AS SELECT * FROM read_csv_auto(?)", [csv_path])
    raw_cols = [r[0] for r in con.execute("DESCRIBE _raw").fetchall()]
    business = ", ".join(f'"{c}"' for c in raw_cols if c not in IDENTIFIER_COLUMNS)
    con.execute(f"CREATE TABLE customers AS SELECT {role.identifier_select}{business} FROM _raw")
    con.execute("DROP TABLE _raw")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


# ---------------------------------------------------------------- audit log

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_audit(entry: dict, path: str = AUDIT_PATH) -> None:
    """Append one JSON line. Never stores result data, only metadata."""
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_audit(role_name: str, limit: int = 50, path: str = AUDIT_PATH) -> list[dict]:
    """Only roles with can_read_audit may read the log (newest first)."""
    role = ROLES.get(role_name)
    if role is None or not role.can_read_audit:
        raise AccessDenied("this role cannot read the audit log")
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return []
    return [json.loads(line) for line in reversed(lines[-limit:])]


# ---------------------------------------------------------------- execution

@dataclass
class QueryResult:
    status: str  # ALLOWED | BLOCKED | ERROR | TIMEOUT
    message: str
    columns: list[str]
    rows: list[tuple]
    truncated: bool
    elapsed_ms: int


def run_query(
    sql: str,
    role_name: str,
    user: str = "demo-user",
    question: str = "",
    con: duckdb.DuckDBPyConnection | None = None,
    audit_path: str = AUDIT_PATH,
) -> QueryResult:
    """Validate, run (with limits) and audit a query for the given role."""
    start = time.perf_counter()

    def finish(status: str, message: str, columns=(), rows=(), truncated=False) -> QueryResult:
        elapsed = int((time.perf_counter() - start) * 1000)
        write_audit(
            {
                "ts": _now(),
                "user": user,
                "role": role_name,
                "question": question,
                "sql": sql,
                "status": status,
                "message": message,
                "rows": len(rows),
                "elapsed_ms": elapsed,
            },
            audit_path,
        )
        return QueryResult(status, message, list(columns), list(rows), truncated, elapsed)

    if role_name not in ROLES:
        return finish("BLOCKED", f"unknown role: {role_name!r}")
    try:
        safe_sql = validate_select(sql)
    except UnsafeSQL as e:
        return finish("BLOCKED", str(e))

    own_connection = con is None
    try:
        con = con or open_role_connection(role_name)
        timer = threading.Timer(TIMEOUT_SECONDS, con.interrupt)
        timer.start()
        try:
            cur = con.execute(safe_sql)
            columns = [d[0] for d in cur.description]
            rows = cur.fetchmany(MAX_ROWS + 1)
        finally:
            timer.cancel()
    except duckdb.InterruptException:
        return finish("TIMEOUT", f"query stopped after {TIMEOUT_SECONDS:g}s")
    except duckdb.Error as e:
        return finish("ERROR", str(e).splitlines()[0])
    finally:
        if own_connection and con is not None:
            con.close()

    truncated = len(rows) > MAX_ROWS
    rows = rows[:MAX_ROWS]
    note = f"returned {len(rows)} rows" + (f" (capped at {MAX_ROWS})" if truncated else "")
    return finish("ALLOWED", note, columns, rows, truncated)
