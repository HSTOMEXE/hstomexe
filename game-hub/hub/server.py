"""The local web server the app window talks to (127.0.0.1 only, with a secret token)."""
from __future__ import annotations

import json
import os
import secrets
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import VERSION, system
from .art import sniff
from .common import IS_WIN, WEB_DIR, HubError, log
from .friends import STEAMID, Friends
from .launch import open_path, open_uri
from .window import focus_existing, open_app_window

ALLOWED_URLS = ("https://www.steamgriddb.com/profile/preferences/api", "https://www.steamgriddb.com/",
                "https://steamcommunity.com/dev/apikey", "https://steamcommunity.com/my/edit/settings")


class Hub:
    """App state shared by the request handlers, plus window lifetime tracking."""

    def __init__(self, library, settings, cache: Path | None = None, auto_exit: bool = True):
        self.library = library
        self.settings = settings
        self.cache = cache
        self.friends = Friends(settings, library)
        self.token = secrets.token_urlsafe(24)
        self.auto_exit = auto_exit
        self.url = ""
        self.server = None
        self.tray = None
        self.clients: dict = {}
        self.had_client = False
        self.started = self.last_change = time.time()
        self.lock = threading.Lock()
        self.quitting = threading.Event()
        self._last_open = 0.0
        self.upgrade = None      # set when this copy replaced an older Game Hub (upgrade.finish)

    # ---- windows ----
    def heartbeat(self, cid) -> dict:
        with self.lock:
            self.clients[str(cid)] = time.time()
            self.had_client = True
        return {"ok": True}

    def bye(self, cid):
        with self.lock:
            self.clients.pop(str(cid), None)
            self.last_change = time.time()

    def windows_open(self) -> int:
        now = time.time()
        with self.lock:
            for cid, t in list(self.clients.items()):
                if now - t > 180:
                    del self.clients[cid]
                    self.last_change = now
            return len(self.clients)

    def in_tray(self) -> bool:
        return bool(self.tray and self.tray.ok and self.settings.get("close_to_tray"))

    def should_exit(self) -> bool:
        """Quit once every window is closed, unless Game Hub lives in the tray."""
        if self.quitting.is_set():
            return True
        if not self.auto_exit or self.in_tray():
            return False
        now = time.time()
        if self.windows_open():
            return False
        if self.had_client:
            return now - self.last_change > 6
        return now - self.started > 600

    def maybe_tray_hint(self):
        """The first time the window is closed, say where Game Hub went."""
        if (self.in_tray() and self.had_client and not self.windows_open()
                and time.time() - self.last_change > 4 and not self.settings.get("tray_hint_shown")):
            hotkey = " or press Ctrl+Alt+G" if self.tray.hotkey_ok else ""
            self.tray.notify("Game Hub is still running",
                             f"It keeps track of your playtime from here. Click the icon{hotkey} to open it.")
            self.settings.update({"tray_hint_shown": True})

    def open_window(self, new: bool = False) -> dict:
        now = time.time()
        if now - self._last_open < 2:
            return {"ok": True}
        self._last_open = now
        if not new and focus_existing():
            return {"ok": True, "focused": True}
        open_app_window(self.url, (self.cache or Path(".")) / "window")
        return {"ok": True}

    def quit(self) -> dict:
        self.quitting.set()
        if self.server:
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        return {"ok": True}

    # ---- status and settings ----
    def status(self) -> dict:
        lib = self.library
        out = {"running": lib.running(), "playing": lib.tracker.playing() if lib.tracker else {},
               "rev": lib.rev, "scanning": lib.scanning, "ready": lib._ready.is_set()}
        up = self.upgrade
        if up and time.time() - up["at"] < 600:       # "Updated to ..." for windows open now
            out["upgrade"] = {"ok": up["ok"], "message": up["message"]}
        return out

    def settings_info(self) -> dict:
        lib = self.library
        d = lib.diagnostics()
        return {
            "settings": self.settings.public(),
            "autostart": system.autostart_enabled(),
            "windows": IS_WIN,
            "tray": {"running": bool(self.tray and self.tray.ok), "hotkey": bool(self.tray and self.tray.hotkey_ok),
                     "error": (self.tray.error if self.tray else "")},
            "sgdb_status": d["artwork"]["steamgriddb_key"],
            "friends": self.friends_summary(),
            "diagnostics": d,
        }

    # ---- Steam friends ----
    def friends_info(self, force: bool = False) -> dict:
        if self.library.demo:
            from .demo import demo_friends
            return demo_friends(self.library)
        return self.friends.snapshot(force)

    def friends_summary(self) -> dict:
        """What Settings shows about friends (no network: whatever was last heard)."""
        if self.library.demo:
            info = self.friends_info()
        else:
            info = self.friends.public() if self.friends.status_at else {"status": self.friends.state}
        me = info.get("me") or {}
        return {"status": info.get("status") if self.settings.get("steam_key") or self.library.demo else "no_key",
                "count": len(info.get("friends") or []), "playing": info.get("playing", 0),
                "online": info.get("online", 0), "me": me.get("name", ""),
                "account": info.get("account") or {}, "accounts": self.friends.public_accounts()}

    def open_friend(self, steamid: str) -> dict:
        if not STEAMID.match(str(steamid or "")):
            raise HubError("Unknown Steam friend.")
        if not self.library.demo:
            open_uri(f"steam://url/SteamIDPage/{steamid}")
        return {"ok": True}

    def update_settings(self, body: dict) -> dict:
        changes = body.get("settings") or {}
        if not isinstance(changes, dict):
            raise HubError("Bad request.")
        clean = self.settings.update(changes)
        if "hotkey" in clean and self.tray:
            self.tray.set_hotkey(clean["hotkey"])
        if "sgdb_key" in clean:
            self.library.art.key_state = "unknown"
            self.library.refresh_art()          # look again for the pictures that were missing
        if {"steam_key", "steam_id", "friends"} & set(clean):
            self.friends.reset()
        if "autostart" in body:
            system.set_autostart(bool(body["autostart"]))
        return self.settings_info()

    def open_known_path(self, what: str) -> dict:
        d = self.library.diagnostics()
        target = {"data": d["data_dir"], "log": d["log_file"], "cache": d["cache_dir"]}.get(what)
        if not target or not os.path.exists(target):
            raise HubError("Couldn't find that.")
        open_path(target)
        return {"ok": True}

    def open_url(self, url: str) -> dict:
        if url not in ALLOWED_URLS:
            raise HubError("Game Hub only opens its own help links.")
        open_uri(url)
        return {"ok": True}


def _id(b):
    return str(b.get("id") or "")


def _edit(hub, b, q=None):
    from .library import EDIT_FIELDS
    return hub.library.edit(_id(b), **{k: b[k] for k in EDIT_FIELDS if k in b})


API = {
    ("GET", "/api/library"): lambda hub, b, q: {**hub.library.snapshot(wait=False), **hub.status()},
    ("GET", "/api/status"): lambda hub, b, q: hub.status(),
    ("GET", "/api/settings"): lambda hub, b, q: hub.settings_info(),
    ("GET", "/api/inspect"): lambda hub, b, q: hub.library.inspect(q("id")),
    ("GET", "/api/game"): lambda hub, b, q: hub.library.game_detail(q("id")),
    ("GET", "/api/meta"): lambda hub, b, q: hub.library.game_meta(q("id")),
    ("GET", "/api/friends"): lambda hub, b, q: hub.friends_info(q("force") == "1"),
    ("POST", "/api/settings"): lambda hub, b, q: hub.update_settings(b),
    ("POST", "/api/rescan"): lambda hub, b, q: (hub.library.scan(), {**hub.library.snapshot(), **hub.status()})[1],
    ("POST", "/api/launch"): lambda hub, b, q: hub.library.launch(_id(b), b.get("profile") or None),
    ("POST", "/api/favorite"): lambda hub, b, q: hub.library.set_flag("favorites", _id(b), bool(b.get("value"))),
    ("POST", "/api/hide"): lambda hub, b, q: hub.library.set_flag("hidden", _id(b), bool(b.get("value"))),
    ("POST", "/api/edit"): _edit,
    ("POST", "/api/wallpaper"): lambda hub, b, q: hub.library.set_wallpaper(_id(b), b.get("shot")),
    ("POST", "/api/store-page"): lambda hub, b, q: hub.library.store_page(_id(b)),
    ("POST", "/api/friends/open"): lambda hub, b, q: hub.open_friend(str(b.get("steamid") or "")),
    ("POST", "/api/custom/add"): lambda hub, b, q: hub.library.add_custom(b.get("name"), b.get("target"),
                                                                          b.get("args", "")),
    ("POST", "/api/custom/remove"): lambda hub, b, q: hub.library.remove_custom(_id(b)),
    ("POST", "/api/open-folder"): lambda hub, b, q: hub.library.open_folder(_id(b)),
    ("POST", "/api/art/refresh"): lambda hub, b, q: hub.library.refresh_art(_id(b) or None),
    ("POST", "/api/launcher/open"): lambda hub, b, q: hub.library.open_launcher(str(b.get("key"))),
    ("POST", "/api/launcher/close"): lambda hub, b, q: hub.library.close_launcher(str(b.get("key"))),
    ("POST", "/api/launchers/close-all"): lambda hub, b, q: hub.library.close_all(),
    ("POST", "/api/browse"): lambda hub, b, q: system.browse_file(str(b.get("kind") or "game")),
    ("POST", "/api/browse-folder"): lambda hub, b, q: system.browse_folder(
        "Choose where Game Hub keeps your library (for example a folder in OneDrive)"),
    ("POST", "/api/data-dir"): lambda hub, b, q: hub.library.change_data_dir(b.get("path"), str(b.get("mode") or "")),
    ("POST", "/api/open-path"): lambda hub, b, q: hub.open_known_path(str(b.get("what") or "")),
    ("POST", "/api/open-url"): lambda hub, b, q: hub.open_url(str(b.get("url") or "")),
    ("POST", "/api/heartbeat"): lambda hub, b, q: hub.heartbeat(b.get("cid")),
    ("POST", "/api/show"): lambda hub, b, q: hub.open_window(),
    ("POST", "/api/quit"): lambda hub, b, q: hub.quit(),
}

CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                 ".css": "text/css; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml",
                 ".ico": "image/x-icon", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                 ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp", ".woff2": "font/woff2"}

CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self'; connect-src 'self'; font-src 'self'; media-src 'self'; object-src 'none'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class HubServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not IS_WIN   # on Windows this would let two programs share the port
    hub: Hub


class Handler(BaseHTTPRequestHandler):
    server_version = f"GameHub/{VERSION}"
    server: HubServer

    def log_message(self, fmt, *args):
        log.debug("%s " + fmt, self.address_string(), *args)

    # ---- responses ----
    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        extra = dict(extra or {})
        self.send_header("Cache-Control", extra.pop("Cache-Control", "no-store"))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    def _file(self, path: str):
        ctype = CONTENT_TYPES.get(Path(path).suffix.lower())
        if not ctype or not os.path.isfile(path):
            return self._json({"error": "Not found"}, 404)
        with open(path, "rb") as f:
            self._send(200, f.read(), ctype)

    def _svg(self, text: str | None):
        """Drawn pictures (demo library only), locked down so they can only ever be pictures."""
        if not text:
            return self._json({"error": "No picture"}, 404)
        self._send(200, text.encode("utf-8"), CONTENT_TYPES[".svg"],
                   {"Cache-Control": "private, max-age=604800",
                    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})

    def _image(self, path: str | None):
        if not path:
            return self._json({"error": "No picture"}, 404)
        try:
            with open(path, "rb") as f:
                data = f.read(16 * 1024 * 1024)
        except OSError:
            return self._json({"error": "No picture"}, 404)
        ext = sniff(data)
        if not ext:
            return self._json({"error": "Not a picture"}, 404)
        self._send(200, data, CONTENT_TYPES[ext], {"Cache-Control": "private, max-age=604800"})

    # ---- checks ----
    def _host_ok(self) -> bool:
        """Only answer requests addressed to 127.0.0.1/localhost (blocks DNS-rebinding tricks)."""
        port = self.server.server_address[1]
        return (self.headers.get("Host") or "").lower() in (f"127.0.0.1:{port}", f"localhost:{port}")

    def _token_ok(self, token=None) -> bool:
        token = self.headers.get("X-Hub-Token", "") if token is None else str(token)
        return secrets.compare_digest(token.encode(), self.server.hub.token.encode())

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise HubError("Request too large.")
        raw = self.rfile.read(n) if n else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise HubError("Bad request.")
        return data if isinstance(data, dict) else {}

    # ---- routing ----
    def do_GET(self):
        self._handle("GET")

    def do_HEAD(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def _handle(self, method: str):
        try:
            self._route(method)
        except HubError as e:
            self._json({"error": str(e)}, 400)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass   # the window was closed mid-request
        except Exception as e:
            log.exception("Request %s %s failed", method, self.path)
            try:
                self._json({"error": f"Something went wrong: {e}"}, 500)
            except OSError:
                pass

    def _index(self):
        hub = self.server.hub
        s = hub.settings
        html = (WEB_DIR / "index.html").read_text("utf-8")
        accent = s.get("accent") or ""
        html = (html.replace("{{TOKEN}}", hub.token).replace("{{VERSION}}", VERSION)
                .replace("{{THEME}}", s.get("theme") or "midnight")
                .replace("{{ACCENT_STYLE}}", f"--accent:{accent}" if accent else "")
                .replace("{{PLATFORM}}", "win" if IS_WIN else "other"))
        self._send(200, html.encode("utf-8"), CONTENT_TYPES[".html"], {"Content-Security-Policy": CSP})

    def _picture(self, kind: str, q):
        lib = self.server.hub.library
        if kind == "shot":
            if lib.demo:
                from .demo import demo_shot_svg
                n = q("n")
                return self._svg(demo_shot_svg(q("id"), int(n)) if n.isdigit() and int(n) < 8 else None)
            return self._image(lib.shot_file(q("id"), q("n"), q("size") or "thumb"))
        if kind == "avatar":
            sid = q("u")
            if not STEAMID.match(sid):
                return self._json({"error": "No picture"}, 404)
            if lib.demo:
                from .demo import demo_avatar
                return self._svg(demo_avatar(sid))
            url = self.server.hub.friends.avatar_url(sid)
            return self._image(lib.art.remote(f"avatar|{sid}", url)[0] if url else None)
        auto = q("auto") == "1"
        svg = None if auto else lib.demo_svg(q("id"), kind)
        if svg:
            return self._svg(svg)
        found = lib.art_file(q("id"), kind, auto)
        if not found and lib.demo and kind == "hero":
            from .demo import demo_shot_svg
            return self._svg(demo_shot_svg(q("id"), 0))
        return self._image(found)

    def _route(self, method: str):
        if not self._host_ok():
            return self._json({"error": "Forbidden"}, 403)
        hub = self.server.hub
        url = urllib.parse.urlsplit(self.path)
        path, query = url.path, urllib.parse.parse_qs(url.query)

        def q(k):
            return (query.get(k) or [""])[0]

        if method == "GET":
            if path in ("/", "/index.html"):
                return self._index()
            if path.startswith("/static/"):
                base = WEB_DIR.resolve()
                target = (base / urllib.parse.unquote(path[len("/static/"):])).resolve()
                if base not in target.parents:
                    return self._json({"error": "Not found"}, 404)
                return self._file(str(target))
            if path == "/api/ping":
                return self._json({"app": "gamehub", "version": VERSION})
            if path.startswith("/img/"):
                if not self._token_ok(q("t")):
                    return self._json({"error": "Forbidden"}, 403)
                return self._picture(path[len("/img/"):], q)

        if path.startswith("/api/"):
            body = self._body() if method == "POST" else {}
            if path == "/api/bye":   # sent by navigator.sendBeacon, which can't set headers
                if self._token_ok(body.get("token", "")):
                    hub.bye(body.get("cid"))
                return self._json({"ok": True})
            if not self._token_ok():
                return self._json({"error": "Forbidden"}, 403)
            fn = API.get((method, path))
            if not fn:
                return self._json({"error": "Not found"}, 404)
            return self._json(fn(hub, body, q))
        return self._json({"error": "Not found"}, 404)


def start_server(hub: Hub, port: int) -> HubServer:
    last = None
    for p in dict.fromkeys((port, 0)):
        try:
            srv = HubServer(("127.0.0.1", p), Handler)
            srv.hub = hub
            hub.server = srv
            hub.url = f"http://127.0.0.1:{srv.server_address[1]}/"
            return srv
        except OSError as e:
            last = e
            log.warning("Port %s is busy (%s), trying another", p, e)
    raise SystemExit(f"Couldn't start Game Hub's local server: {last}")
