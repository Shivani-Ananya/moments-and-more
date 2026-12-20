"""Automated Phase 3 security, auth, CSRF, CORS, and data-isolation tests."""
import http.cookiejar
import json
import os
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import db as db_mod  # noqa: E402
import server as server_mod  # noqa: E402


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["FRONTEND_ORIGIN"] = "https://app.moments.example"
        cls.srv = server_mod.ThreadingHTTPServer(("127.0.0.1", 0), server_mod.Handler)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}/api"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def client(self):
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, opener, path, method="GET", body=None, expected=200, headers=None):
        hdrs = dict(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            hdrs.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=hdrs)
        try:
            with opener.open(req) as resp:
                self.assertEqual(resp.status, expected)
                return json.loads(resp.read() or b"{}"), resp.headers
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, expected, (path, exc.read().decode()))
            return {}, exc.headers

    def test_auth_csrf_cors_and_isolation(self):
        alice = self.client()
        bob = self.client()

        # 1. Register Alice & Bob
        self.call(alice, "/auth/register", "POST", {"name": "Alice", "email": "sec_alice@example.com", "password": "StrongPassword!1"})
        self.call(bob, "/auth/register", "POST", {"name": "Bob", "email": "sec_bob@example.com", "password": "StrongPassword!2"})

        # 2. Invalid password rejected
        self.call(self.client(), "/auth/login", "POST", {"email": "sec_alice@example.com", "password": "WrongPassword"}, expected=401)

        # 3. Unauthorized access rejected
        self.call(self.client(), "/state", "GET", expected=401)

        # 4. CSRF / Cross-origin rejection for untrusted Origin
        self.call(alice, "/events", "POST", {"name": "Hack", "type": "Wedding", "date": "2026-12-20"}, expected=403, headers={"Origin": "https://evil.example"})

        # 5. Allowed FRONTEND_ORIGIN CORS headers
        _, cors_hdrs = self.call(alice, "/state", "GET", headers={"Origin": "https://app.moments.example"})
        self.assertEqual(cors_hdrs.get("Access-Control-Allow-Origin"), "https://app.moments.example")
        self.assertEqual(cors_hdrs.get("Access-Control-Allow-Credentials"), "true")

        # 6. Cross-user event & gift isolation
        ev_id = self.call(alice, "/events", "POST", {"name": "Alice Gala", "type": "Wedding", "date": "2026-12-25"}, expected=201)[0]["id"]
        self.call(bob, f"/events/{ev_id}", "DELETE", expected=404)

        lst_id = self.call(alice, "/lists", "POST", {"name": "Alice Gifts", "kind": "Gift list"}, expected=201)[0]["id"]
        self.call(bob, f"/lists/{lst_id}/gifts", "POST", {"name": "Hijack"}, expected=404)

        # 7. Invalid shared-link token
        self.call(self.client(), "/share/nonexistent-token-xyz", "GET", expected=404)

        # 8. Logout invalidates session
        self.call(alice, "/auth/logout", "POST", {})
        self.call(alice, "/state", "GET", expected=401)

        # 9. Expired session rejected
        with db_mod.connect(ROOT / "backend" / "data" / "moments.sqlite3") as c:
            c.execute("UPDATE sessions SET expires=1 WHERE user_id=(SELECT id FROM users WHERE lower(email)=lower(?))", ("sec_bob@example.com",))
        self.call(bob, "/state", "GET", expected=401)


if __name__ == "__main__":
    unittest.main()
