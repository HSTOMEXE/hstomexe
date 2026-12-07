"""Small helpers shared by every part of Game Hub."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from subprocess import DEVNULL

from . import VERSION

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
# A windowed exe has no console handles, so child processes get explicit ones.
NO_WINDOW = {"stdin": DEVNULL, **({"creationflags": CREATE_NO_WINDOW} if IS_WIN else {})}
USER_AGENT = f"GameHub/{VERSION}"

log = logging.getLogger("gamehub")


class HubError(Exception):
    """An error whose message is safe and useful to show in the app."""


# --------------------------------------------------------------------------
# Where things live
# --------------------------------------------------------------------------
def resource_path(*parts: str) -> Path:
    """A file shipped with the app (works from source and from a PyInstaller exe)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


WEB_DIR = resource_path("web")
ASSETS_DIR = resource_path("assets")


def config_root() -> Path:
    """The default home of your library and settings (%APPDATA%\\GameHub on Windows).

    The library itself can be moved (for example into OneDrive); location.json in
    this folder then says where it went.
    """
    if os.environ.get("GAMEHUB_HOME"):
        base = Path(os.environ["GAMEHUB_HOME"])
    elif IS_WIN:
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "GameHub"
    elif IS_MAC:
        base = Path.home() / "Library" / "Application Support" / "GameHub"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "GameHub"
    base.mkdir(parents=True, exist_ok=True)
    return base


def cache_dir() -> Path:
    """This PC's own files, never synced: artwork, scan cache, the window's profile, the log."""
    if os.environ.get("GAMEHUB_HOME"):
        base = Path(os.environ["GAMEHUB_HOME"]) / "cache"
    elif IS_WIN:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "GameHub"
    elif IS_MAC:
        base = Path.home() / "Library" / "Caches" / "GameHub"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "GameHub"
    base.mkdir(parents=True, exist_ok=True)
    return base


# --------------------------------------------------------------------------
# Files and text
# --------------------------------------------------------------------------
def first_file(*paths) -> str | None:
    for p in paths:
        if p and os.path.isfile(p):
            return os.path.normpath(str(p))
    return None


def join_if(base, *parts):
    """os.path.join, or None when there's no base folder."""
    return os.path.join(base, *parts) if base else None


def norm_path(p) -> str:
    return os.path.normcase(os.path.normpath(str(p))).rstrip("\\/") if p else ""


def read_text(path) -> str:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text("utf-8-sig"))
    except (OSError, ValueError):
        return default


def write_json_atomic(path, obj, indent: int | None = 1):
    """Write JSON so that a crash or power cut never leaves half a file behind."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=indent, ensure_ascii=False), "utf-8")
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:   # OneDrive or a virus scanner has the file open for a moment
            if attempt == 5:
                raise
            time.sleep(0.15 * (attempt + 1))


def pick(d: dict, *names: str, default=None):
    """Case-insensitive lookup of the first non-empty value among `names`."""
    low = {str(k).lower(): v for k, v in d.items()}
    for n in names:
        v = low.get(n.lower())
        if v not in (None, ""):
            return v
    return default


def clean_name(name) -> str:
    name = re.sub(r"[\u2122\u00ae\u00a9]", "", str(name or ""))
    return re.sub(r"\s+", " ", name).strip()


def norm_title(s) -> str:
    s = clean_name(s).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def make_game(launcher: str, gid, name, launch: dict, install_dir="", steam_appid=None, source="") -> dict:
    """One installed game, as every launcher adapter reports it."""
    return {
        "id": f"{launcher}:{gid}",
        "launcher": launcher,
        "name": clean_name(name) or str(gid),
        "launch": launch,
        "install_dir": os.path.normpath(install_dir) if install_dir else "",
        "steam_appid": steam_appid,
        "source": source,
    }


# --------------------------------------------------------------------------
# PowerShell (Xbox games, file pickers)
# --------------------------------------------------------------------------
def powershell_exe() -> str:
    p = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                     "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    return p if os.path.isfile(p) else "powershell"


def ps_quote(s: str) -> str:
    """A PowerShell single-quoted string literal."""
    return "'" + str(s).replace("'", "''") + "'"


def run_powershell(script: str, timeout: float) -> str:
    r = subprocess.run(
        [powershell_exe(), "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass",
         "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + script],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, **NO_WINDOW)
    return r.stdout or ""
