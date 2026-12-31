#!/usr/bin/env python3
"""main-sites: one page that previews and links every service on this machine (tailnet only).

- status: every 60 s a real HTTPS request to each service's public URL (TLS verified), so a
  certificate or proxy problem shows up here just as it would in a browser
- previews: every 30 min a headless Chrome screenshot of each reachable service, resized with
  macOS `sips`; stored under data/previews
Binds to loopback; a reverse proxy can publish it to other devices.
Python standard library only.
"""
import html.parser
import http.server
import json
import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("MAIN_SITES_DATA", os.path.join(HERE, "data"))
PREVIEWS = os.path.join(DATA, "previews")
SERVICES = os.path.join(HERE, "services.json")  # your own list, ignored by Git
EXAMPLE = os.path.join(HERE, "services.example.json")
FAVORITES = os.path.join(DATA, "favorites.json")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHECK_EVERY = int(os.environ.get("CHECK_EVERY", 60))
PREVIEW_EVERY = int(os.environ.get("PREVIEW_EVERY", 1800))
BLANK_BYTES = 15000  # a 1280×800 PNG of an empty page is a few KB

STATE = {"status": {}, "previews": {}, "checked_at": None}
LOCK = threading.Lock()
FAV_LOCK = threading.Lock()


def load_config():
    with open(SERVICES if os.path.exists(SERVICES) else EXAMPLE) as f:
        return json.load(f)


def load_services():
    return load_config()["services"]


def load_favorites():
    try:
        with open(FAVORITES) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


class MetaParser(html.parser.HTMLParser):
    """Collects <title> and og:/twitter:/description <meta> tags."""

    def __init__(self):
        super().__init__()
        self.meta, self.title, self._in_title = {}, "", False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and a.get("content"):
            key = (a.get("property") or a.get("name") or "").lower()
            self.meta.setdefault(key, a["content"].strip())

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def page_meta(url, timeout=8):
    """{'title', 'desc', 'image'} from a page's OG tags or <title>; a file (or an unreachable
    page) gets its file name. Never raises."""
    parts = urllib.parse.urlparse(url)
    name = urllib.parse.unquote(os.path.basename(parts.path.rstrip("/"))) or parts.netloc
    meta = {"title": name, "desc": "", "image": ""}
    if parts.scheme not in ("http", "https"):
        return meta  # file:// lives on the viewer's machine, not here
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 main-sites-preview"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if "html" not in r.headers.get("Content-Type", ""):
                return meta
            body = r.read(512_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception:  # any fetch failure just means no preview
        return meta
    p = MetaParser()
    try:
        p.feed(body)
    except Exception:
        pass
    m = p.meta
    image = m.get("og:image") or m.get("twitter:image") or ""
    return {
        "title": (m.get("og:title") or m.get("twitter:title") or " ".join(p.title.split()) or name)[:200],
        "desc": (m.get("og:description") or m.get("description") or "")[:300],
        "image": urllib.parse.urljoin(url, image) if image.startswith(("http", "/")) else "",
    }


def save_favorites(items):
    """Validate a client-sent list of {title, url} and replace the stored one; returns it.
    Page previews (meta) are fetched here once per new URL; client-sent meta is ignored."""
    if not isinstance(items, list) or len(items) > 500:
        raise ValueError("bad list")
    known = {f["url"]: f.get("meta") for f in load_favorites()}
    clean = []
    for it in items:
        url = str(it.get("url", "")).strip() if isinstance(it, dict) else ""
        if urllib.parse.urlparse(url).scheme not in ("http", "https", "file") or len(url) > 2000:
            raise ValueError(f"bad url: {url[:80]}")
        clean.append({"title": str(it.get("title") or "").strip()[:200], "url": url,
                      "meta": known.get(url) or page_meta(url)})
    os.makedirs(DATA, exist_ok=True)
    tmp = FAVORITES + ".tmp"
    with open(tmp, "w") as f:
        json.dump(clean, f, ensure_ascii=False, indent=1)
    os.replace(tmp, FAVORITES)
    return clean


def check(service, timeout=10):
    """{'ok', 'code', 'ms', 'error'} for one service; any HTTP answer below 500 counts as up."""
    url = service["url"]
    started = time.time()
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "main-sites-check"})
    ctx = ssl.create_default_context()
    try:
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), NoRedirect)
        with opener.open(req, timeout=timeout) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except ssl.SSLCertVerificationError as e:
        return {"ok": False, "code": None, "ms": None, "error": f"인증서 오류: {e.verify_message}"}
    except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
        reason = getattr(e, "reason", e)
        if isinstance(reason, ssl.SSLCertVerificationError):
            return {"ok": False, "code": None, "ms": None, "error": f"인증서 오류: {reason.verify_message}"}
        return {"ok": False, "code": None, "ms": None, "error": f"접속 불가 ({reason})"[:120]}
    ms = int((time.time() - started) * 1000)
    return {"ok": code < 500, "code": code, "ms": ms, "error": None if code < 500 else f"서버 오류 {code}"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect (e.g. to a login page) already proves the service answers."""

    def redirect_request(self, *args, **kwargs):
        return None


def check_all():
    results = {s["id"]: check(s) for s in load_services()}
    with LOCK:
        STATE["status"] = results
        STATE["checked_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")


def screenshot(service, out_path, width=1280, height=800, chrome=CHROME):
    """Headless Chrome screenshot resized to 640 px wide; True on success."""
    url = service.get("preview_url") or service["url"]
    profile = tempfile.mkdtemp(prefix="main-sites-chrome-")
    raw = out_path + ".raw.png"
    try:
        base = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions", "--mute-audio",
                f"--user-data-dir={profile}", f"--window-size={width},{height}", f"--screenshot={raw}"]
        # Wait for the page to go idle, then longer; apps that never go idle (polling, live
        # updates) get a hard stop instead. A nearly blank capture (an app that had not rendered
        # yet) is tiny, so retry and keep the largest image.
        best = 0
        for wait in ("--virtual-time-budget=8000", "--virtual-time-budget=15000", "--timeout=15000"):
            attempt = raw + ".try.png"
            try:
                subprocess.run(base[:-1] + [f"--screenshot={attempt}", wait, url],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            except subprocess.TimeoutExpired:
                pass
            size = os.path.getsize(attempt) if os.path.exists(attempt) else 0
            if size > best:
                os.replace(attempt, raw)
                best = size
            elif os.path.exists(attempt):
                os.remove(attempt)
            if best >= BLANK_BYTES:
                break
        if best < 1000:
            return False
        subprocess.run(["sips", "-Z", "640", "-s", "format", "jpeg", "-s", "formatOptions", "75", raw, "--out", out_path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=True)
        return os.path.exists(out_path)
    except (subprocess.SubprocessError, OSError):
        return False
    finally:
        shutil.rmtree(profile, ignore_errors=True)
        if os.path.exists(raw):
            os.remove(raw)


def preview_all():
    os.makedirs(PREVIEWS, exist_ok=True)
    for s in load_services():
        status = STATE["status"].get(s["id"]) or check(s)
        if not status["ok"]:
            continue
        target = os.path.join(PREVIEWS, f"{s['id']}.jpg")
        tmp = target + ".new.jpg"
        if screenshot(s, tmp):
            os.replace(tmp, target)
            with LOCK:
                STATE["previews"][s["id"]] = time.strftime("%Y-%m-%dT%H:%M:%S%z")


def loop(fn, every):
    def run():
        while True:
            try:
                fn()
            except Exception as e:  # keep the loop alive
                print("background error:", e, flush=True)
            time.sleep(every)
    threading.Thread(target=run, daemon=True).start()


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "main-sites"

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8", cache="no-store"):
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data: https: http:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            with open(os.path.join(HERE, "static", "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/services":
            with LOCK:
                state = json.loads(json.dumps(STATE))
            config = load_config()
            return self.send(200, {"title": config.get("title", "main-sites"), "services": config["services"], **state})
        if path == "/api/favorites":
            return self.send(200, load_favorites())
        if path.startswith("/preview/"):
            sid = os.path.basename(path[len("/preview/"):]).replace(".jpg", "")
            f = os.path.join(PREVIEWS, f"{sid}.jpg")
            if os.path.isfile(f) and sid in {s["id"] for s in load_services()}:
                with open(f, "rb") as fh:
                    return self.send(200, fh.read(), "image/jpeg", cache="max-age=300")
            return self.send(404, {"error": "no preview"})
        if path == "/favicon.ico":
            return self.send(204, b"", "image/x-icon")
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        # refresh previews now; custom header blocks cross-site form posts
        if self.headers.get("X-Main-Sites") != "1":
            return self.send(403, {"error": "forbidden"})
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/refresh":
            threading.Thread(target=lambda: (check_all(), preview_all()), daemon=True).start()
            return self.send(202, {"started": True})
        if path == "/api/favorites":  # replaces the whole list
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 1_000_000:
                    raise ValueError("too large")
                with FAV_LOCK:  # not LOCK: preview fetches here can take seconds
                    return self.send(200, save_favorites(json.loads(self.rfile.read(n))))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
        return self.send(404, {"error": "not found"})


def main():
    listen = os.environ.get("LISTEN", "127.0.0.1:58400")
    host, port = listen.rsplit(":", 1)
    os.makedirs(PREVIEWS, exist_ok=True)
    loop(check_all, CHECK_EVERY)
    loop(preview_all, PREVIEW_EVERY)
    httpd = http.server.ThreadingHTTPServer((host, int(port)), Handler)
    print(f"main-sites on http://{listen}/", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
