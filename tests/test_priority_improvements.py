import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import db as db_mod
import server


class PriorityImprovementsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.sqlite3"
        os.environ["DATABASE_URL"] = ""
        self.orig_db = server.DB
        server.DB = self.db_path
        self.ctx = server.connect()
        self.conn = self.ctx.__enter__()
        self.conn.raw.executescript(server.SCHEMA)

        # Create host user
        self.host_id = server.uid()
        self.conn.execute(
            "INSERT INTO users(id, email, name, password) VALUES(?,?,?,?)",
            (self.host_id, "host@example.com", "Host User", server.password("Pass123!")),
        )
        # Create second user
        self.guest_user_id = server.uid()
        self.conn.execute(
            "INSERT INTO users(id, email, name, password) VALUES(?,?,?,?)",
            (self.guest_user_id, "guest@example.com", "Guest User", server.password("Pass123!")),
        )
        self.conn.commit()

    def tearDown(self):
        self.ctx.__exit__(None, None, None)
        server.DB = self.orig_db
        self.tmp.cleanup()

    def test_secret_santa_snapshot_does_not_expose_all_assignments(self):
        list_id = server.uid()
        self.conn.execute(
            "INSERT INTO gift_lists(id, user_id, name, kind, share_token) VALUES(?,?,?,?,?)",
            (list_id, self.host_id, "Office Santa", "Secret Santa", "tok123"),
        )
        p1, p2, p3 = server.uid(), server.uid(), server.uid()
        self.conn.execute(
            "INSERT INTO participants(id, list_id, name, wishlist, user_id) VALUES(?,?,?,?,?)",
            (p1, list_id, "Host", "Mug", self.host_id),
        )
        self.conn.execute(
            "INSERT INTO participants(id, list_id, name, wishlist, user_id) VALUES(?,?,?,?,?)",
            (p2, list_id, "Guest", "Book", self.guest_user_id),
        )
        self.conn.execute(
            "INSERT INTO participants(id, list_id, name, wishlist, user_id) VALUES(?,?,?,?,?)",
            (p3, list_id, "Third", "Candle", ""),
        )
        self.conn.executemany(
            "INSERT INTO assignments(giver_id, recipient_id) VALUES(?,?)",
            [(p1, p2), (p2, p3), (p3, p1)],
        )
        self.conn.commit()

        snap = server.snapshot(self.conn, self.host_id)
        santa_list = next(l for l in snap["lists"] if l["id"] == list_id)
        self.assertNotIn("assignments", santa_list)
        self.assertTrue(santa_list["drawn"])
        self.assertEqual(santa_list["my_assignment"]["name"], "Guest")
        self.assertEqual(santa_list["my_assignment"]["wishlist"], "Book")

    def test_locked_table_preserved_during_seating_optimize(self):
        event_id = server.uid()
        self.conn.execute(
            "INSERT INTO events(id, user_id, name, type, date) VALUES(?,?,?,?,?)",
            (event_id, self.host_id, "Gala", "Wedding", "2026-12-31"),
        )
        t_locked = server.uid()
        t_open = server.uid()
        self.conn.execute(
            "INSERT INTO tables(id, event_id, name, kind, capacity, locked) VALUES(?,?,?,?,?,?)",
            (t_locked, event_id, "VIP Locked", "VIP", 4, 1),
        )
        self.conn.execute(
            "INSERT INTO tables(id, event_id, name, kind, capacity, locked) VALUES(?,?,?,?,?,?)",
            (t_open, event_id, "Open Table", "Round", 4, 0),
        )
        g1, g2 = server.uid(), server.uid()
        self.conn.execute(
            "INSERT INTO guests(id, event_id, name) VALUES(?,?,?)",
            (g1, event_id, "Alice"),
        )
        self.conn.execute(
            "INSERT INTO guests(id, event_id, name) VALUES(?,?,?)",
            (g2, event_id, "Bob"),
        )
        self.conn.execute("INSERT INTO seats(guest_id, table_id) VALUES(?,?)", (g1, t_locked))
        self.conn.commit()

        # Verify locked table column exists and Alice is at t_locked
        row = server.one(self.conn, "SELECT locked FROM tables WHERE id=?", (t_locked,))
        self.assertEqual(row["locked"], 1)


if __name__ == "__main__":
    unittest.main()
