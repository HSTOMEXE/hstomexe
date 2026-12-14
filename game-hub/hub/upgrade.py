"""Updating by double-click: a newer GameHub.exe takes over from an older one that's running.

It asks the old copy to quit (the same as Quit in its tray menu), waits until it has closed, and
then copies itself over the old GameHub.exe, so shortcuts, a taskbar pin and Start with Windows all
open the new version from then on. The library, settings and playtime live in the data folder,
which every version shares, so nothing else has to move.
"""
from __future__ import annotations

import http.client
import json
import os
import shutil
import sys
import time
from pathlib import Path

from . import VERSION, procs
from .common import IS_WIN, log, read_json

PYI_COOKIE = b"MEI\x0c\x0b\x0a\x0b\x0e"          # the end of every PyInstaller one-file program
MARKERS = (b"web\\app.js", b"assets\\icon.ico")   # files only Game Hub's exe carries


def version_tuple(v) -> tuple | None:
    """'3.0.1' -> (3, 0, 1); anything else -> None."""
    try:
        parts = tuple(int(p) for p in str(v).strip().split("."))
    except (TypeError, ValueError):
        return None
    if not parts or len(parts) > 4 or min(parts) < 0:
        return None
    return parts + (0,) * (4 - len(parts))


def is_older(theirs, mine: str = VERSION) -> bool:
    a, b = version_tuple(theirs), version_tuple(mine)
    return a is not None and b is not None and a < b


def _call(port: int, method: str, path: str, token: str = "", timeout: float = 3) -> dict:
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        headers = {"Host": f"127.0.0.1:{port}"}
        body = None
        if method == "POST":
            headers.update({"X-Hub-Token": token, "Content-Type": "application/json"})
            body = b"{}"
        c.request(method, path, body=body, headers=headers)
        r = c.getresponse()
        data = r.read()
        if r.status != 200:
            raise OSError(f"HTTP {r.status}")
        return json.loads(data or b"{}")
    finally:
        c.close()


def _answers(port: int) -> bool:
    try:
        _call(port, "GET", "/api/ping", timeout=1)
        return True
    except (OSError, ValueError):
        return False


def find_older(cache: Path) -> dict | None:
    """The Game Hub that's running now, if it's an older version than this one."""
    info = read_json(cache / "instance.json")
    try:
        port, token, pid = int(info["port"]), str(info["token"]), int(info.get("pid") or 0)
    except (TypeError, ValueError, KeyError, AttributeError):
        return None
    try:
        ping = _call(port, "GET", "/api/ping")
    except (OSError, ValueError):
        return None
    if not isinstance(ping, dict) or ping.get("app") != "gamehub" or not is_older(ping.get("version")):
        return None
    return {"port": port, "token": token, "pid": pid, "version": str(ping["version"]),
            "path": procs.exe_path(pid) if pid else None}


def ask_to_quit(old: dict, wait: float = 20.0) -> bool:
    """Ask the old copy to quit and wait until it has. False if it's still running."""
    try:
        _call(old["port"], "POST", "/api/quit", old["token"])
    except (OSError, ValueError) as e:
        log.warning("Couldn't ask Game Hub %s to quit: %s", old["version"], e)
        return False
    end = time.monotonic() + wait
    while time.monotonic() < end:
        if not procs.alive(old["pid"]) and not _answers(old["port"]):
            log.info("Game Hub %s has quit", old["version"])
            return True
        time.sleep(0.2)
    log.warning("Game Hub %s didn't quit within %s seconds", old["version"], wait)
    return False


def looks_like_gamehub(path) -> bool:
    """True only for a GameHub.exe made by our build (never python.exe or any other program)."""
    try:
        p = Path(path)
        if p.suffix.lower() != ".exe" or p.name.lower().startswith("python"):
            return False
        size = p.stat().st_size
        with open(p, "rb") as f:
            f.seek(max(0, size - 65536))
            tail = f.read()
    except (OSError, TypeError, ValueError):
        return False
    return PYI_COOKIE in tail and all(m in tail for m in MARKERS)


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def replace_old_copy(old_path, me=None, tries: int = 60, pause: float = 0.25) -> dict:
    """Copy this GameHub.exe over the old one. Windows keeps a program's file locked for a moment
    after it closes, so this waits for that, up to tries x pause seconds."""
    me = Path(me or sys.executable)
    if not old_path:
        return {"ok": False, "why": "unknown"}
    old = Path(old_path)
    if _same_file(old, me):
        return {"ok": False, "why": "same"}
    if not looks_like_gamehub(old) or not looks_like_gamehub(me):
        return {"ok": False, "why": "not-gamehub"}
    tmp = old.with_name(old.name + ".new")
    last = None
    try:
        shutil.copyfile(me, tmp)
    except OSError as e:
        last = e
        tries = 0
    for _ in range(tries):
        try:
            os.replace(tmp, old)        # in one step: the old file is never left half-written
            log.info("Replaced %s with Game Hub %s", old, VERSION)
            return {"ok": True, "path": str(old)}
        except PermissionError as e:    # still locked by the old copy, or by a virus scan
            last = e
            time.sleep(pause)
        except OSError as e:
            last = e
            break
    try:
        tmp.unlink()
    except OSError:
        pass
    log.warning("Couldn't replace %s: %s", old, last)
    return {"ok": False, "why": "error", "path": str(old), "error": str(last)}


def message(old: dict, result: dict) -> dict:
    """What the window says once the update is done."""
    if result.get("ok"):
        return {"ok": True, "message": f"Updated to Game Hub {VERSION}. The old copy was replaced, "
                                       "so your shortcuts open the new version."}
    if result.get("why") == "error":
        return {"ok": False, "message": f"Updated to Game Hub {VERSION}, but Windows didn't let it replace "
                                        f"the old copy ({result['path']}). Open Game Hub from this copy from now on."}
    return {"ok": True, "message": f"Closed Game Hub {old['version']} and opened {VERSION}."}


def finish(hub, old: dict):
    """After taking over: put this exe in the old one's place, then tell the window."""
    frozen = IS_WIN and getattr(sys, "frozen", False)
    result = replace_old_copy(old.get("path")) if frozen else {"ok": False, "why": "source"}
    if IS_WIN:
        from . import system
        try:
            if result.get("ok"):
                system.point_autostart_at(result["path"])   # Start with Windows keeps opening the old place
        except OSError:
            log.exception("Couldn't update the start-with-Windows entry")
    hub.upgrade = {**message(old, result), "at": time.time()}
