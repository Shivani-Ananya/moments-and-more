"""Automated tests for Phase 1 database abstraction and PostgreSQL migration."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import db  # noqa: E402


class DatabaseAbstractionTests(unittest.TestCase):
    def test_placeholder_translation_preserves_literals(self):
        sql = "SELECT * FROM users WHERE email=? AND note='why?'"
        self.assertEqual(
            db.translate_placeholders(sql, "postgres"),
            "SELECT * FROM users WHERE email=%s AND note='why?'",
        )
        self.assertEqual(db.translate_placeholders(sql, "sqlite"), sql)

    def test_sqlite_transaction_commit_and_rollback(self):
        import os
        old = os.environ.pop("DATABASE_URL", None)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "test.sqlite3"
                with db.connect(p) as conn:
                    conn.execute("CREATE TABLE items(id TEXT PRIMARY KEY, val TEXT)")
                    conn.execute("INSERT INTO items VALUES(?,?)", ("1", "ok"))
                with self.assertRaises(RuntimeError):
                    with db.connect(p) as conn:
                        conn.execute("INSERT INTO items VALUES(?,?)", ("2", "fail"))
                        raise RuntimeError("boom")
                with db.connect(p) as conn:
                    rows = conn.execute("SELECT * FROM items").fetchall()
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(rows[0]["id"], "1")
        finally:
            if old is not None:
                os.environ["DATABASE_URL"] = old

    def test_postgresql_schema_has_all_tables(self):
        schema = (ROOT / "backend" / "migrations" / "001_initial_postgresql.sql").read_text(encoding="utf-8")
        for tbl in ("users", "sessions", "events", "guests", "guest_groups", "tables", "seats", "gift_lists", "gifts", "participants", "assignments"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {tbl}", schema)


if __name__ == "__main__":
    unittest.main()
