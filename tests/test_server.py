"""Tests: status checks (up / redirect / server error / down / bad cert), API, preview access, refresh guard."""
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["MAIN_SITES_DATA"] = tempfile.mkdtemp()
import server  # noqa: E402

server.SERVICES = server.EXAMPLE  # not the list of whoever runs the tests


class Backend(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in ("/page", "/doc.pdf"):
            html = self.path == "/page"
            body = (b'<html><head><title> Plain </title><meta property="og:title" content="OG Title">'
                    b'<meta property="og:image" content="/img.png"><meta name="description" content="Desc"></head></html>'
                    if html else b"%PDF")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if html else "application/pdf")
            self.end_headers()
            return self.wfile.write(body)
        codes = {"/ok": 200, "/redirect": 303, "/broken": 502}
        self.send_response(codes.get(self.path, 404))
        if self.path == "/redirect":
            self.send_header("Location", "/login")
        self.end_headers()


def start(handler):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_port}"


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend, cls.b = start(Backend)
        cls.app, cls.a = start(server.Handler)

    @classmethod
    def tearDownClass(cls):
        for h in (cls.backend, cls.app):
            h.shutdown()
            h.server_close()

    def test_check_classifies_answers(self):
        self.assertTrue(server.check({"url": self.b + "/ok"})["ok"])
        r = server.check({"url": self.b + "/redirect"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["code"], 303)  # a redirect to a login page counts as up
        self.assertFalse(server.check({"url": self.b + "/broken"})["ok"])
        down = server.check({"url": "http://127.0.0.1:9/"}, timeout=2)
        self.assertFalse(down["ok"])
        self.assertIn("접속 불가", down["error"])

    def test_bad_certificate_is_reported(self):
        # no public certificate covers 127.0.0.1; without a server on 443 the connection fails instead
        r = server.check({"url": "https://127.0.0.1:443/"}, timeout=5)
        self.assertFalse(r["ok"])
        self.assertTrue("인증서" in r["error"] or "접속 불가" in r["error"], r["error"])

    def test_api_and_page(self):
        page = urllib.request.urlopen(self.a + "/").read().decode()
        self.assertIn("main-sites", page)
        data = json.load(urllib.request.urlopen(self.a + "/api/services"))
        self.assertEqual(data["title"], "home-server")
        ids = [s["id"] for s in data["services"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("notes", ids)

    def test_preview_only_for_known_ids(self):
        os.makedirs(server.PREVIEWS, exist_ok=True)
        with open(os.path.join(server.PREVIEWS, "notes.jpg"), "wb") as f:
            f.write(b"\xff\xd8jpeg")
        self.assertEqual(urllib.request.urlopen(self.a + "/preview/notes").status, 200)
        for bad in ("/preview/../services.json", "/preview/nope"):
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(self.a + bad)
            self.assertEqual(e.exception.code, 404)

    def test_refresh_needs_header(self):
        req = urllib.request.Request(self.a + "/api/refresh", method="POST", data=b"")
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        self.assertEqual(e.exception.code, 403)

    def test_page_meta_fallbacks(self):
        self.assertEqual(server.page_meta(self.b + "/doc.pdf")["title"], "doc.pdf")  # a file: its name
        self.assertEqual(server.page_meta("http://127.0.0.1:9/x/report.html", timeout=2)["title"], "report.html")

    def test_favorites_roundtrip_and_validation(self):
        def post(body, header=True):
            req = urllib.request.Request(self.a + "/api/favorites", method="POST", data=json.dumps(body).encode(),
                                         headers={"X-Main-Sites": "1"} if header else {})
            return json.load(urllib.request.urlopen(req))
        saved = post([{"url": self.b + "/page", "title": ""}, {"url": "file:///tmp/a%20b.html", "title": "mine"}])
        self.assertEqual(saved[0]["meta"], {"title": "OG Title", "desc": "Desc", "image": self.b + "/img.png"})
        self.assertEqual(saved[1], {"title": "mine", "url": "file:///tmp/a%20b.html", "meta": {"title": "a b.html", "desc": "", "image": ""}})
        self.assertEqual(json.load(urllib.request.urlopen(self.a + "/api/favorites")), saved)
        for bad, header in (([{"url": "javascript:alert(1)"}], True), ({"url": "x"}, True), ([], False)):
            with self.assertRaises(urllib.error.HTTPError) as e:
                post(bad, header)
            self.assertIn(e.exception.code, (400, 403))


if __name__ == "__main__":
    unittest.main()
