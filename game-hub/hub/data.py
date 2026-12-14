"""Your saved data: the library file (favorites, edits, playtime...) and settings.

Both are plain, readable JSON in the data folder, which you can move (for example
into OneDrive so several PCs share it). A copy of the library is kept every day.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import threading
from pathlib import Path

from .common import HubError, config_root, log, read_json, write_json_atomic
from .friends import parse_account
from .stores import ADAPTERS

LIBRARY_FILE = "library.json"
SETTINGS_FILE = "settings.json"
KEEP_BACKUPS = 14

THEMES = ("midnight", "oled", "slate")
SECRETS = ("sgdb_key", "steam_key")    # never sent to the app window


# --------------------------------------------------------------------------
# Where the data folder is
# --------------------------------------------------------------------------
def location_file() -> Path:
    return config_root() / "location.json"


def data_dir() -> Path:
    """The folder with library.json and settings.json (default: %APPDATA%\\GameHub)."""
    loc = read_json(location_file(), {}) or {}
    custom = loc.get("data_dir") if isinstance(loc, dict) else None
    if custom:
        p = Path(custom)
        try:
            p.mkdir(parents=True, exist_ok=True)
            return p
        except OSError:
            log.warning("Data folder %s isn't available (is the drive connected?), using the default", custom)
    return config_root()


def set_data_dir(path: Path | None):
    if path is None or Path(path) == config_root():
        try:
            location_file().unlink()
        except FileNotFoundError:
            pass
    else:
        write_json_atomic(location_file(), {"data_dir": str(path)})


# --------------------------------------------------------------------------
# A JSON file that is saved safely and noticed when it changes on disk
# --------------------------------------------------------------------------
class JsonFile:
    DEFAULTS: dict = {}

    def __init__(self, path: Path | None, initial: dict | None = None):
        self.path = path
        self.lock = threading.RLock()
        self._mtime = None
        self.data = self._fresh()
        self.load()
        if initial:
            self.data.update(json.loads(json.dumps(initial)))

    def _fresh(self) -> dict:
        return json.loads(json.dumps(self.DEFAULTS))

    def _accept(self, loaded: dict) -> dict:
        data = self._fresh()
        for k, default in self.DEFAULTS.items():
            if isinstance(loaded.get(k), type(default)) or (default is None and k in loaded):
                data[k] = loaded[k]
        return data

    def load(self):
        with self.lock:
            if not self.path or not self.path.is_file():
                return
            try:
                loaded = json.loads(self.path.read_text("utf-8-sig"))
                if not isinstance(loaded, dict):
                    raise ValueError("not an object")
                self.data = self._accept(loaded)
                self._mtime = self._disk_mtime()
            except (OSError, ValueError):
                log.exception("Couldn't read %s, starting fresh", self.path)
                try:
                    self.path.replace(self.path.with_suffix(".broken.json"))
                except OSError:
                    pass

    def _disk_mtime(self):
        try:
            return self.path.stat().st_mtime_ns if self.path else None
        except OSError:
            return None

    def save(self):
        if not self.path:
            return
        with self.lock:
            self.before_save()
            write_json_atomic(self.path, self.data)
            self._mtime = self._disk_mtime()

    def before_save(self):
        pass

    def changed_on_disk(self) -> bool:
        """True if another program (or OneDrive syncing another PC's changes) rewrote the file."""
        if not self.path:
            return False
        m = self._disk_mtime()
        return m is not None and self._mtime is not None and m != self._mtime

    def relocate(self, folder: Path, keep_mine: bool):
        """Use the same file in another folder. keep_mine: copy this data there (else use what's there)."""
        with self.lock:
            self.path = Path(folder) / self.path.name
            if keep_mine or not self.path.is_file():
                self.save()
            else:
                self.data = self._fresh()
                self.load()


class Store(JsonFile):
    """library.json: favorites, hidden games, games you added, edits, play stats."""
    DEFAULTS = {"favorites": [], "hidden": [], "custom": [], "stats": {}, "overrides": {}}

    def before_save(self):
        """Keep one copy per day of the file as it was, for the last two weeks."""
        if not self.path.is_file():
            return
        folder = self.path.parent / "backups"
        today = folder / f"library-{datetime.date.today().isoformat()}.json"
        if today.exists():
            return
        try:
            folder.mkdir(exist_ok=True)
            shutil.copy2(self.path, today)
            old = sorted(folder.glob("library-*.json"))[:-KEEP_BACKUPS]
            for f in old:
                f.unlink()
        except OSError:
            log.exception("Couldn't back up %s", self.path)


ALL_LAUNCHERS = [a.KEY for a in ADAPTERS]


class Settings(JsonFile):
    DEFAULTS = {
        "close_to_tray": True,        # closing the window keeps Game Hub in the tray (Windows)
        "hotkey": True,               # Ctrl+Alt+G opens Game Hub from anywhere (Windows)
        "track_playtime": True,
        "auto_close": False,          # close launchers Game Hub opened, after you finish playing
        "auto_close_delay": 60,       # seconds; gives launchers time to sync saves to the cloud
        "auto_close_launchers": list(ALL_LAUNCHERS),
        "sgdb_key": "",               # SteamGridDB API key, for artwork Steam doesn't have
        "game_info": True,            # descriptions, genres and screenshots from the Steam store
        "friends": True,              # show what your Steam friends are playing (needs steam_key)
        "steam_key": "",              # Steam Web API key, for your friends list
        "steam_id": "",               # your Steam profile, if not the one last signed in on this PC
        "theme": "midnight",
        "accent": "",
        "sounds": False,
        "script_before": "",
        "script_after": "",
        "tray_hint_shown": False,
    }

    def get(self, key):
        with self.lock:
            return self.data.get(key, self.DEFAULTS.get(key))

    def public(self) -> dict:
        """Settings for the app window. The API key itself never leaves this program."""
        with self.lock:
            out = {k: v for k, v in self.data.items() if k not in SECRETS}
            for k in SECRETS:
                key = self.data.get(k) or ""
                out[k + "_set"] = bool(key)
                out[k + "_hint"] = ("••••" + key[-4:]) if len(key) >= 8 else ""
            return out

    def update(self, changes: dict) -> dict:
        clean = {}
        for k, v in (changes or {}).items():
            if k not in self.DEFAULTS:
                continue
            default = self.DEFAULTS[k]
            if isinstance(default, bool):
                clean[k] = bool(v)
            elif k == "auto_close_delay":
                try:
                    clean[k] = max(0, min(3600, int(v)))
                except (TypeError, ValueError):
                    raise HubError("The delay must be a number of seconds.")
            elif k == "auto_close_launchers":
                if not isinstance(v, list):
                    raise HubError("Bad launcher list.")
                clean[k] = [x for x in ALL_LAUNCHERS if x in v]
            elif k == "sgdb_key":
                key = str(v or "").strip()
                if key and not re.fullmatch(r"[A-Za-z0-9_\-]{8,128}", key):
                    raise HubError("That doesn't look like a SteamGridDB API key. Copy it again from "
                                   "steamgriddb.com → Preferences → API.")
                clean[k] = key
            elif k == "steam_key":
                key = str(v or "").strip()
                if key and not re.fullmatch(r"[0-9A-Fa-f]{32}", key):
                    raise HubError("That doesn't look like a Steam Web API key (32 letters and numbers). "
                                   "Copy it again from steamcommunity.com/dev/apikey.")
                clean[k] = key
            elif k == "steam_id":
                text = str(v or "").strip()
                if text and not parse_account(text):
                    raise HubError("Paste your Steam profile link (steamcommunity.com/profiles/… or /id/…) "
                                   "or your SteamID.")
                clean[k] = text[:200]
            elif k == "theme":
                if v not in THEMES:
                    raise HubError("Unknown theme.")
                clean[k] = v
            elif k == "accent":
                v = str(v or "").strip()
                if v and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
                    raise HubError("Pick a color like #8b6cff.")
                clean[k] = v.lower()
            elif k in ("script_before", "script_after"):
                v = str(v or "").strip()
                if len(v) > 2000 or "\n" in v:
                    raise HubError("A script must be a single command line (put longer scripts in a .bat file).")
                clean[k] = v
        with self.lock:
            self.data.update(clean)
            self.save()
        return clean


def backups(folder: Path) -> list:
    return sorted((f.name for f in (folder / "backups").glob("library-*.json")), reverse=True) \
        if (folder / "backups").is_dir() else []


def has_library(folder: Path) -> bool:
    return (Path(folder) / LIBRARY_FILE).is_file()


def check_folder(path: str) -> Path:
    p = Path(str(path or "").strip().strip('"'))
    if not str(p) or not p.is_absolute():
        raise HubError("Choose a folder.")
    try:
        p.mkdir(parents=True, exist_ok=True)
        probe = p / ".gamehub-write-test"
        probe.write_text("ok", "utf-8")
        probe.unlink()
    except OSError as e:
        raise HubError(f"Game Hub can't save files in that folder: {e.strerror or e}")
    return p


def same_folder(a, b) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
