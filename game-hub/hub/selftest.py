"""Self-test (used by the Windows build to check the exe really works): python gamehub.py --self-test"""
from __future__ import annotations

import http.client
import json
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import APP_NAME, VERSION, procs, system
from .art import Art
from .common import ASSETS_DIR, IS_WIN, WEB_DIR, log
from .data import Settings, Store
from .demo import demo_store, start_demo_session
from .library import Library
from .scan import ScanContext, fingerprints, scan_all
from .server import Hub, start_server
from .tracker import Tracker


def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def demo_hub(tmp: Path):
    settings = Settings(None)
    lib = Library(Store(None, initial=demo_store()), settings, cache=tmp, demo=True,
                  art=Art(tmp / "art", settings, fetch=_offline))
    lib.tracker = Tracker(lib, settings)
    start_demo_session(lib.tracker)
    hub = Hub(lib, settings, cache=tmp, auto_exit=False)
    return hub


def _offline(url, headers=None):
    raise OSError("offline in the self-test")


def server_roundtrip() -> dict:
    """Start a demo server on a free port and exercise the API, including the security checks."""
    with tempfile.TemporaryDirectory() as tmp:
        hub = demo_hub(Path(tmp))
        lib = hub.library
        srv = start_server(hub, 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        lib.scan()

        def req(method, path, body=None, token=None, host=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            headers = {"Host": host or f"127.0.0.1:{port}"}
            if token:
                headers["X-Hub-Token"] = token
            data = None
            if body is not None:
                data = json.dumps(body).encode()
                headers["Content-Type"] = "application/json"
            c.request(method, path, body=data, headers=headers)
            r = c.getresponse()
            return r.status, r.read()

        try:
            status, html = req("GET", "/")
            _check(status == 200, f"index returned {status}")
            m = re.search(rb'name="hub-token" content="([^"]+)"', html)
            _check(m, "token missing from page")
            _check(b'data-theme="midnight"' in html, "theme not applied to the page")
            tok = m.group(1).decode()
            _check(req("GET", "/api/library")[0] == 403, "API answered without a token")
            _check(req("GET", "/api/library", token=tok, host="evil.example")[0] == 403, "API answered a foreign Host")
            status, body = req("GET", "/api/library", token=tok)
            _check(status == 200, f"library returned {status}")
            data = json.loads(body)
            _check(len(data["games"]) > 5, "demo library is empty")
            gid = data["games"][0]["id"]
            _check(req("POST", "/api/favorite", {"id": gid, "value": True}, tok)[0] == 200, "favorite failed")
            _check(req("POST", "/api/launch", {"id": gid}, tok)[0] == 200, "launch failed")
            _check(req("POST", "/api/launch", {"id": "steam:730", "profile": "p1a2b3c"}, tok)[0] == 200,
                   "launch with a profile failed")
            status, body = req("GET", "/api/status", token=tok)
            _check(status == 200 and "playing" in json.loads(body), "status failed")
            _check(req("GET", "/api/inspect?id=" + gid, token=tok)[0] == 200, "inspect failed")
            status, body = req("POST", "/api/edit", {"id": gid, "name": "Renamed", "profiles": [
                {"name": "Windowed", "args": "-windowed"}]}, tok)
            _check(status == 200 and json.loads(body)["name"] == "Renamed", f"edit failed: {body[:200]!r}")
            for path, b in (("/api/hide", {"id": gid, "value": True}), ("/api/hide", {"id": gid, "value": False}),
                            ("/api/art/refresh", {"id": gid}), ("/api/launcher/open", {"key": "steam"}),
                            ("/api/launcher/close", {"key": "steam"}), ("/api/launchers/close-all", {}),
                            ("/api/heartbeat", {"cid": "selftest"}), ("/api/rescan", {})):
                status, body = req("POST", path, b, tok)
                _check(status == 200, f"{path} failed: {body[:200]!r}")
            status, body = req("POST", "/api/custom/add", {"target": "steam://rungameid/570", "name": "Test"}, tok)
            _check(status == 200, f"adding a game failed: {body[:200]!r}")
            status, body = req("POST", "/api/custom/remove", {"id": json.loads(body)["id"]}, tok)
            _check(status == 200, f"removing a game failed: {body[:200]!r}")
            status, body = req("GET", "/api/game?id=" + gid, token=tok)
            _check(status == 200 and "history" in json.loads(body), "game page data failed")
            _check(req("GET", "/api/settings", token=tok)[0] == 200, "settings failed")
            status, body = req("POST", "/api/settings", {"settings": {"theme": "oled", "sounds": True}}, tok)
            _check(status == 200 and json.loads(body)["settings"]["theme"] == "oled", "saving settings failed")
            _check(req("POST", "/api/settings", {"settings": {"theme": "<script>"}}, tok)[0] == 400,
                   "bad setting accepted")
            _check(req("POST", "/api/open-url", {"url": "https://evil.example/"}, tok)[0] == 400,
                   "unknown link was opened")
            _check(req("POST", "/api/launch", {"id": "nope:1"}, tok)[0] == 400, "unknown game not rejected")
            _check(req("GET", f"/img/cover?id={gid}&t=wrong")[0] == 403, "picture served without a token")
            _check(req("GET", f"/img/cover?id={gid}&t={tok}")[0] == 404, "offline picture should be missing")
            for f in ("app.js", "style.css", "icon.png"):
                _check(req("GET", "/static/" + f)[0] == 200, f"{f} missing")
            status, body = req("GET", "/api/meta?id=steam:1086940", token=tok)
            _check(status == 200 and json.loads(body).get("status") == "ok", "game info failed")
            status, body = req("GET", "/api/friends", token=tok)
            friends = json.loads(body).get("friends") if status == 200 else None
            _check(friends, "friends list failed")
            _check(req("POST", "/api/wallpaper", {"id": "steam:1086940", "shot": 1}, tok)[0] == 200, "wallpaper failed")
            _check(req("POST", "/api/wallpaper", {"id": "steam:1086940", "shot": 99}, tok)[0] == 400,
                   "bad wallpaper accepted")
            _check(req("POST", "/api/friends/open", {"steamid": "evil"}, tok)[0] == 400, "bad friend id opened")
            _check(req("GET", f"/img/avatar?u={friends[0]['id']}&t={tok}")[0] == 200, "friend picture failed")
            _check(req("GET", f"/img/avatar?u=123&t={tok}")[0] == 404, "bad friend id not rejected")
            _check(req("GET", f"/img/shot?id=steam:1086940&n=0&size=thumb&t={tok}")[0] == 200, "screenshot failed")
            _check(req("GET", "/static/../gamehub.py")[0] == 404, "path traversal not blocked")
            _check(req("GET", "/static/%2e%2e/gamehub.py")[0] == 404, "encoded path traversal not blocked")
            return {"port": port, "games": len(data["games"])}
        finally:
            srv.shutdown()
            srv.server_close()


def check_processes() -> dict:
    plist = procs.snapshot(max_age=0)
    me = [p for p in plist if p.pid == os.getpid()]
    _check(plist, "no processes listed")
    _check(me, "Game Hub doesn't see itself in the process list")
    with_path = sum(1 for p in plist if p.path)
    _check(me[0].path, "couldn't read Game Hub's own program path")
    return {"count": len(plist), "with_path": with_path, "self": me[0].path}


def check_tracker() -> dict:
    """A fake game folder with this very program in it must be detected as 'playing'."""
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(None)
        lib = Library(Store(None), settings, cache=Path(tmp), demo=True,
                      art=Art(Path(tmp) / "art", settings, fetch=_offline))
        lib.scan()
        me = next(p for p in procs.snapshot(max_age=0) if p.pid == os.getpid())
        exe_dir = os.path.dirname(me.path)
        lib.store.data["overrides"]["steam:570"] = {"track": exe_dir}
        t = Tracker(lib, settings)
        t.skip_self = False
        t.poll()
        _check("steam:570" in t.playing(), "the running program wasn't matched to its game")
        return {"matched_by": exe_dir}


def check_tray() -> dict:
    """Informational: CI machines may have no taskbar."""
    from .tray import Tray
    t = Tray("Game Hub self-test", ASSETS_DIR / "icon.ico", on_open=lambda: None, on_quit=lambda: None,
             hotkey=False)
    ok = t.start(timeout=5)
    info = {"icon": ok, "error": t.error}
    t.stop()
    time.sleep(0.3)
    return info


def check_autostart() -> dict:
    name = "GameHubSelfTest"
    system.set_autostart(True, name=name, command='"C:\\nothing.exe" --tray')
    try:
        _check(system.autostart_enabled(name), "the start-with-Windows entry wasn't written")
    finally:
        system.set_autostart(False, name=name)
    _check(not system.autostart_enabled(name), "the start-with-Windows entry wasn't removed")
    return {"command": system.start_command()}


def check_update() -> dict:
    """The built GameHub.exe must recognize itself, or updating by double-click can't replace old copies."""
    from .upgrade import is_older, looks_like_gamehub
    _check(is_older("2.0.0") and not is_older(VERSION), "version check")
    if getattr(sys, "frozen", False):
        _check(looks_like_gamehub(sys.executable), "this GameHub.exe isn't recognized as Game Hub")
        return {"recognized": True}
    return {"recognized": None}


def self_test(out: str | None = None) -> int:
    report = {"app": APP_NAME, "version": VERSION, "platform": sys.platform,
              "python": sys.version.split()[0], "frozen": bool(getattr(sys, "frozen", False)), "checks": {}}

    def check(name, fn, required=True):
        try:
            report["checks"][name] = {"ok": True, "result": fn()}
        except Exception as e:
            log.exception("self-test %s failed", name)
            report["checks"][name] = {"ok": False, "error": f"{type(e).__name__}: {e}", "required": required}

    def scan():
        t = time.time()
        ctx = ScanContext()
        res = scan_all(ctx)
        prints = fingerprints(ctx)
        return {"seconds": round(time.time() - t, 2), "games": len(res["games"]),
                "launchers_found": [k for k, v in res["launchers"].items() if v["installed"]],
                "errors": res["errors"], "timings": res["timings"], "fingerprints": len(prints),
                "sample": [g["name"] for g in res["games"][:15]]}

    check("scan", scan)
    check("processes", check_processes)
    check("tracker", check_tracker)
    check("web_files", lambda: sorted(p.name for p in WEB_DIR.iterdir()))
    check("assets", lambda: _check((ASSETS_DIR / "icon.ico").is_file(), "icon.ico missing") or "icon.ico")
    check("server", server_roundtrip)
    check("update", check_update)
    if IS_WIN:
        from .window import find_windows
        check("windows", lambda: {"open_game_hub_windows": len(find_windows())})
        check("autostart", check_autostart)
        check("tray", check_tray, required=False)
    report["ok"] = all(c["ok"] or not c.get("required", True) for c in report["checks"].values())
    text = json.dumps(report, indent=2)
    print(text)
    if out:
        Path(out).write_text(text, "utf-8")
    return 0 if report["ok"] else 1
