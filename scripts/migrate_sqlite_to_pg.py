"""Migrate data from local SQLite (moments.sqlite3) to PostgreSQL (DATABASE_URL)."""
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from db import psycopg  # noqa: E402

TABLES_IN_ORDER = [
    "users",
    "sessions",
    "events",
    "boards",
    "saved_ideas",
    "guests",
    "guest_groups",
    "tables",
    "seats",
    "tasks",
    "invitations",
    "gift_lists",
    "gifts",
    "contributions",
    "participants",
    "assignments",
    "event_categories",
    "event_themes",
    "invitation_templates",
    "notifications",
]


def migrate(sqlite_path: Path, pg_dsn: str) -> dict[str, int]:
    if psycopg is None:
        raise RuntimeError("psycopg is required. Install backend/requirements.txt.")
    sq = sqlite3.connect(sqlite_path)
    sq.row_factory = sqlite3.Row
    counts: dict[str, int] = {}
    with psycopg.connect(pg_dsn) as pg:
        schema_sql = (ROOT / "backend" / "migrations" / "001_initial_postgresql.sql").read_text(encoding="utf-8")
        pg.execute(schema_sql)
        for table in TABLES_IN_ORDER:
            try:
                rows = sq.execute(f"SELECT * FROM {table}").fetchall()
            except sqlite3.OperationalError:
                counts[table] = 0
                continue
            if not rows:
                counts[table] = 0
                continue
            cols = list(rows[0].keys())
            placeholders = ", ".join(["%s"] * len(cols))
            col_list = ", ".join(cols)
            sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
            with pg.cursor() as cur:
                cur.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
            counts[table] = len(rows)
        pg.commit()
    sq.close()
    return counts


if __name__ == "__main__":
    db_path = Path(os.environ.get("MOMENTS_SQLITE_PATH", ROOT / "backend" / "data" / "moments.sqlite3"))
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("Set DATABASE_URL before running migration.")
    result = migrate(db_path, dsn)
    for k, v in result.items():
        print(f"{k}: {v} rows")
