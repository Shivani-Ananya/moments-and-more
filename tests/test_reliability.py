"""Automated Phase 4 reliability tests: health, readiness, rate limiting, and concurrent reservations."""
from concurrent.futures import ThreadPoolExecutor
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
import server as server_mod  # noqa: E402


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["RATE_LIMIT_MAX"] = "60"
        cls.srv = server_mod.ThreadingHTTPServer(("127.0.0.1", 0), server_mod.Handler)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}/api"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def call(self, opener, path, method="GET", body=None):
        hdrs = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=hdrs)
        try:
            with opener.open(req) as resp:
                return resp.status, json.loads(resp.read() or b"{}"), resp.headers
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"{}"), exc.headers

    def test_health_and_ready(self):
        op = urllib.request.build_opener()
        st, body, hdrs = self.call(op, "/health")
        self.assertEqual(st, 200)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(hdrs.get("X-Request-ID"))

        st2, body2, _ = self.call(op, "/ready")
        self.assertEqual(st2, 200)
        self.assertEqual(body2["status"], "ready")

    def test_concurrent_gift_reservations(self):
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.call(op, "/auth/register", "POST", {"name": "RelHost", "email": "rel_host@example.com", "password": "StrongPassword!1"})
        _, lst, _ = self.call(op, "/lists", "POST", {"name": "Rel Gifts", "kind": "Gift list"})
        _, gift, _ = self.call(op, f"/lists/{lst['id']}/gifts", "POST", {"name": "Toaster", "price": 1500})
        _, sh, _ = self.call(op, f"/lists/{lst['id']}/share", "POST", {})
        token = sh["token"]

        def reserve(guest_name):
            st, _, _ = self.call(urllib.request.build_opener(), f"/share/{token}/gifts/{gift['id']}/reserve", "POST", {"name": guest_name})
            return st

        with ThreadPoolExecutor(max_workers=5) as ex:
            results = list(ex.map(reserve, ["G1", "G2", "G3", "G4", "G5"]))
        self.assertEqual(results.count(200), 1)
        self.assertEqual(results.count(409), 4)

    def test_rate_limiting(self):
        old_max = os.environ.get("RATE_LIMIT_MAX")
        os.environ["RATE_LIMIT_MAX"] = "3"
        server_mod.RATE_BUCKETS.clear()
        try:
            op = urllib.request.build_opener()
            statuses = [self.call(op, "/auth/login", "POST", {"email": "nobody@example.com", "password": "bad"})[0] for _ in range(4)]
            self.assertEqual(statuses[:3], [401, 401, 401])
            self.assertEqual(statuses[3], 429)
        finally:
            if old_max is None:
                os.environ.pop("RATE_LIMIT_MAX", None)
            else:
                os.environ["RATE_LIMIT_MAX"] = old_max
            server_mod.RATE_BUCKETS.clear()


if __name__ == "__main__":
    unittest.main()
