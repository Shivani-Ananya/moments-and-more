"""Database connection abstraction supporting PostgreSQL (psycopg 3) and SQLite."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - optional when running SQLite-only locally
    psycopg = None
    dict_row = None


def translate_placeholders(sql: str, backend: str) -> str:
    """Convert SQLite '?' placeholders to PostgreSQL '%s' outside string literals."""
    if backend != "postgres":
        return sql
    out = []
    in_single = False
    i = 0
    while i < len(sql):
        ch = sql[i]
        if ch == "'":
            in_single = not in_single
            out.append(ch)
        elif ch == "?" and not in_single:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class DBConnection:
    """Unified cursor/transaction wrapper for SQLite and PostgreSQL."""

    def __init__(self, raw, backend: str):
        self.raw = raw
        self.backend = backend

    def execute(self, sql: str, params=()):
        q = translate_placeholders(sql, self.backend)
        if self.backend == "postgres":
            cur = self.raw.cursor()
            cur.execute(q, params)
            return cur
        return self.raw.execute(q, params)

    def executemany(self, sql: str, seq):
        q = translate_placeholders(sql, self.backend)
        if self.backend == "postgres":
            cur = self.raw.cursor()
            cur.executemany(q, seq)
            return cur
        return self.raw.executemany(q, seq)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()


def get_backend() -> str:
    return "postgres" if os.environ.get("DATABASE_URL") else "sqlite"


@contextmanager
def connect(sqlite_path: Path | None = None):
    """Yield a transactional DBConnection for PostgreSQL or SQLite."""
    dsn = os.environ.get("DATABASE_URL")
    if dsn:
        if psycopg is None:
            raise RuntimeError("psycopg is required when DATABASE_URL is set. Install backend/requirements.txt.")
        raw = psycopg.connect(dsn, row_factory=dict_row)
        conn = DBConnection(raw, "postgres")
    else:
        if sqlite_path is None:
            raise ValueError("sqlite_path is required when DATABASE_URL is not set.")
        raw = sqlite3.connect(sqlite_path, timeout=15)
        raw.row_factory = lambda cur, row: {col[0]: row[idx] for idx, col in enumerate(cur.description)}
        raw.execute("PRAGMA foreign_keys=ON")
        conn = DBConnection(raw, "sqlite")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
