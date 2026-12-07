#!/usr/bin/env python3
"""
Game Hub - one app for every game launcher on your PC.

Finds the games you have installed in Steam, Epic Games, GOG Galaxy, EA app,
Ubisoft Connect, Battle.net, Riot Client, Rockstar Games Launcher, Amazon Games
and the Xbox app, shows them in one library, and starts them through the right
launcher. You can also open and close the launchers themselves, and add any
other game by hand.

    python gamehub.py              open the app
    python gamehub.py --demo       sample library (nothing is launched)
    python gamehub.py --list       print the games found and exit
    python gamehub.py --self-test  check everything works, print a JSON report

Only the Python standard library is used. The window is a small local web page
served on 127.0.0.1 and shown in an Edge/Chrome "app" window.
"""
from __future__ import annotations

import argparse
import difflib
import glob
import http.client
import json
import logging
import os
import re
import secrets
import shlex
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import webbrowser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import DEVNULL

APP_NAME = "Game Hub"
VERSION = "1.0.0"
DEFAULT_PORT = 47820
IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

if IS_WIN:
    import winreg

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
# A windowed exe has no console handles, so child processes get explicit ones.
NO_WINDOW = {"stdin": DEVNULL, **({"creationflags": CREATE_NO_WINDOW} if IS_WIN else {})}

log = logging.getLogger("gamehub")


class HubError(Exception):
    """An error whose message is safe and useful to show in the app."""


# --------------------------------------------------------------------------
# Launchers
# --------------------------------------------------------------------------
# procs: process names used to tell whether the launcher is running and to close it.
LAUNCHERS = {
    "steam": {"name": "Steam", "short": "S", "color": "#66c0f4",
              "procs": ["steam.exe"], "uri": "steam://open/games"},
    "epic": {"name": "Epic Games", "short": "E", "color": "#d6d6d6",
             "procs": ["EpicGamesLauncher.exe"], "uri": "com.epicgames.launcher://store"},
    "gog": {"name": "GOG Galaxy", "short": "G", "color": "#b26bff",
            "procs": ["GalaxyClient.exe"]},
    "ea": {"name": "EA app", "short": "EA", "color": "#ff6b4a",
           "procs": ["EADesktop.exe", "Origin.exe"]},
    "ubisoft": {"name": "Ubisoft Connect", "short": "U", "color": "#3d7bff",
                "procs": ["UbisoftConnect.exe", "upc.exe"], "uri": "uplay://"},
    "battlenet": {"name": "Battle.net", "short": "B", "color": "#00b3ff",
                  "procs": ["Battle.net.exe"]},
    "riot": {"name": "Riot Client", "short": "R", "color": "#ff3d57",
             "procs": ["RiotClientServices.exe", "Riot Client.exe", "RiotClientUx.exe"]},
    "rockstar": {"name": "Rockstar Games", "short": "R\u2605", "color": "#fcaf17",
                 "procs": ["RockstarService.exe", "SocialClubHelper.exe", "LauncherPatcher.exe"],
                 # Rockstar's window is a generic "Launcher.exe": only close the one with this title.
                 "window_title": ("Launcher.exe", "Rockstar Games Launcher")},
    "amazon": {"name": "Amazon Games", "short": "a", "color": "#ff9900",
               "procs": ["Amazon Games.exe", "Amazon Games UI.exe"], "uri": "amazon-games://"},
    "xbox": {"name": "Xbox", "short": "X", "color": "#2fbf4a",
             "procs": ["XboxPcApp.exe"],
             "appx": "Microsoft.GamingApp_8wekyb3d8bbwe!Microsoft.Xbox.App"},
    "custom": {"name": "My Games", "short": "\u2605", "color": "#a0a7b4", "procs": []},
}

# Battle.net: the uninstaller's --uid  ->  the product code for `Battle.net.exe --exec="launch CODE"`.
BNET_CODES = {
    "prometheus": "Pro",    # Overwatch 2
    "wow": "WoW",           # World of Warcraft
    "diablo3": "D3",
    "fenris": "Fen",        # Diablo IV
    "osi": "OSI",           # Diablo II: Resurrected
    "anbs": "ANBS",         # Diablo Immortal
    "hs_beta": "WTCG",      # Hearthstone
    "heroes": "Hero",       # Heroes of the Storm
    "s2": "S2",             # StarCraft II
    "s1": "S1",             # StarCraft Remastered
    "w3": "W3",             # Warcraft III: Reforged
    "gryphon": "GRY",       # Warcraft Rumble
    "odin": "ODIN",         # Call of Duty: Modern Warfare (2019) / Warzone
    "viper": "VIPR",        # Call of Duty: Black Ops 4
    "zeus": "ZEUS",         # Call of Duty: Black Ops Cold War
    "fore": "FORE",         # Call of Duty: Vanguard
    "auks": "AUKS",         # Call of Duty (MWII / MWIII / HQ)
    "lazarus": "LAZR",      # Call of Duty: MW2 Campaign Remastered
    "wlby": "WLBY",         # Crash Bandicoot 4
    "rtro": "RTRO",         # Blizzard Arcade Collection
}

# Steam "apps" that are tools, not games.
STEAM_TOOL_IDS = {228980, 1070560, 1391110, 1628350, 1493710, 1420170, 1580130,
                  1887720, 2180100, 2348590, 2805730, 3658110, 1826330, 1161040}
STEAM_TOOL_NAME = re.compile(
    r"^(proton\b|steam linux runtime|steamworks (common|shared)|.*\bredistributables?\b)", re.I)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def resource_path(*parts: str) -> Path:
    """A file shipped with the app (works from source and from a PyInstaller exe)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base.joinpath(*parts)


WEB_DIR = resource_path("web")


def data_dir() -> Path:
    """Where Game Hub keeps your favorites, custom games and settings."""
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


def first_file(*paths) -> str | None:
    for p in paths:
        if p and os.path.isfile(p):
            return os.path.normpath(str(p))
    return None


def norm_path(p) -> str:
    return os.path.normcase(os.path.normpath(str(p))).rstrip("\\/") if p else ""


def read_text(path) -> str:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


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


def make_game(launcher: str, gid, name, launch: dict, install_dir="", steam_appid=None) -> dict:
    return {
        "id": f"{launcher}:{gid}",
        "launcher": launcher,
        "name": clean_name(name) or str(gid),
        "launch": launch,
        "install_dir": os.path.normpath(install_dir) if install_dir else "",
        "steam_appid": steam_appid,
    }


def powershell_exe() -> str:
    p = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                     "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    return p if os.path.isfile(p) else "powershell"


def run_powershell(script: str, timeout: float) -> str:
    r = subprocess.run(
        [powershell_exe(), "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass",
         "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + script],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, **NO_WINDOW)
    return r.stdout or ""


# --------------------------------------------------------------------------
# Windows registry (read only). Tests swap in a fake with the same methods.
# --------------------------------------------------------------------------
class Registry:
    """No registry (macOS/Linux). Roots are 'HKLM', 'HKCU' or 'HKCR'."""

    def value(self, root, path, name="", default=None):
        return default

    def values(self, root, path) -> dict:
        return {}

    def subkeys(self, root, path) -> list:
        return []


class WinRegistry(Registry):
    ROOTS = {"HKLM": "HKEY_LOCAL_MACHINE", "HKCU": "HKEY_CURRENT_USER", "HKCR": "HKEY_CLASSES_ROOT"}

    def _open(self, root, path):
        return winreg.OpenKey(getattr(winreg, self.ROOTS[root]), path, 0,
                              winreg.KEY_READ | winreg.KEY_WOW64_64KEY)

    def value(self, root, path, name="", default=None):
        try:
            with self._open(root, path) as k:
                return winreg.QueryValueEx(k, name)[0]
        except OSError:
            return default

    def values(self, root, path):
        out = {}
        try:
            with self._open(root, path) as k:
                i = 0
                while True:
                    try:
                        name, data, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    out[name] = data
                    i += 1
        except OSError:
            pass
        return out

    def subkeys(self, root, path):
        out = []
        try:
            with self._open(root, path) as k:
                i = 0
                while True:
                    try:
                        out.append(winreg.EnumKey(k, i))
                    except OSError:
                        break
                    i += 1
        except OSError:
            pass
        return out


UNINSTALL_KEYS = [
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
]


def read_uninstall_entries(reg: Registry) -> list:
    """Every 'Apps & features' entry. Many launchers register their games here."""
    out = []
    for root, base in UNINSTALL_KEYS:
        for sub in reg.subkeys(root, base):
            vals = reg.values(root, base + "\\" + sub)
            if vals:
                vals = dict(vals)
                vals["_key"] = sub
                out.append(vals)
    return out


# --------------------------------------------------------------------------
# Scan context: what every scanner needs
# --------------------------------------------------------------------------
class ScanContext:
    def __init__(self, reg: Registry | None = None, env: dict | None = None,
                 uninstall: list | None = None, steam_root: str | None = None):
        env = env or {}
        e = os.environ
        self.reg = reg or (WinRegistry() if IS_WIN else Registry())
        win = IS_WIN or bool(env)
        self.programdata = env.get("programdata") or e.get("ProgramData") or (r"C:\ProgramData" if win else "")
        self.localappdata = env.get("localappdata") or e.get("LOCALAPPDATA") or ""
        self.pf = env.get("pf") or e.get("ProgramFiles") or (r"C:\Program Files" if win else "")
        self.pf86 = env.get("pf86") or e.get("ProgramFiles(x86)") or (r"C:\Program Files (x86)" if win else "")
        self.uninstall = uninstall if uninstall is not None else read_uninstall_entries(self.reg)
        self._by_key = {str(u.get("_key", "")).lower(): u for u in self.uninstall}
        self.steam_root = steam_root if steam_root is not None else find_steam_root(self)
        self.launchers = detect_launchers(self)

    def uninstall_entry(self, key: str) -> dict:
        return self._by_key.get(key.lower()) or {}

    def launcher_exe(self, key: str) -> str | None:
        return (self.launchers.get(key) or {}).get("exe")


def _join(base, *parts):
    return os.path.join(base, *parts) if base else None


def find_steam_root(ctx: ScanContext) -> str | None:
    cands = []
    if IS_WIN:
        cands += [ctx.reg.value("HKCU", r"Software\Valve\Steam", "SteamPath"),
                  ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                  _join(ctx.pf86, "Steam")]
    elif IS_MAC:
        cands.append(str(Path.home() / "Library" / "Application Support" / "Steam"))
    else:
        home = Path.home()
        cands += [str(home / ".steam" / "steam"), str(home / ".local" / "share" / "Steam"),
                  str(home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam")]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "steamapps")):
            return os.path.normpath(c)
    return None


def find_riot_client(ctx: ScanContext) -> str | None:
    cands = []
    try:
        j = json.loads(read_text(os.path.join(ctx.programdata, "Riot Games", "RiotClientInstalls.json")))
        cands += [j.get(k) for k in ("rc_default", "rc_live", "rc_beta") if isinstance(j.get(k), str)]
    except (OSError, ValueError):
        pass
    if IS_WIN:
        cands.append(r"C:\Riot Games\Riot Client\RiotClientServices.exe")
    return first_file(*cands)


def detect_launchers(ctx: ScanContext) -> dict:
    """Find each launcher's program file. {key: {"exe": path|None, "installed": bool}}"""
    r, pf, pf86 = ctx.reg, ctx.pf, ctx.pf86
    sr = ctx.steam_root
    exe = {}
    exe["steam"] = first_file(r.value("HKCU", r"Software\Valve\Steam", "SteamExe"),
                              _join(sr, "steam.exe"), (not IS_WIN and sr and shutil.which("steam")))
    exe["epic"] = first_file(
        _join(pf86, "Epic Games", "Launcher", "Portal", "Binaries", "Win64", "EpicGamesLauncher.exe"),
        _join(pf86, "Epic Games", "Launcher", "Portal", "Binaries", "Win32", "EpicGamesLauncher.exe"),
        _join(pf, "Epic Games", "Launcher", "Portal", "Binaries", "Win64", "EpicGamesLauncher.exe"))
    gog = r.value("HKLM", r"SOFTWARE\WOW6432Node\GOG.com\GalaxyClient\paths", "client")
    exe["gog"] = first_file(_join(gog, "GalaxyClient.exe"), _join(pf86, "GOG Galaxy", "GalaxyClient.exe"))
    ea_key = r"SOFTWARE\Electronic Arts\EA Desktop"
    ea_dir = r.value("HKLM", ea_key, "InstallLocation")
    exe["ea"] = first_file(r.value("HKLM", ea_key, "DesktopAppPath"),
                           r.value("HKLM", ea_key, "LauncherAppPath"),
                           _join(ea_dir, "EA Desktop", "EADesktop.exe"), _join(ea_dir, "EADesktop.exe"),
                           _join(pf, "Electronic Arts", "EA Desktop", "EA Desktop", "EADesktop.exe"),
                           _join(pf86, "Origin", "Origin.exe"))
    ubi = r.value("HKLM", r"SOFTWARE\WOW6432Node\Ubisoft\Launcher", "InstallDir")
    exe["ubisoft"] = first_file(_join(ubi, "UbisoftConnect.exe"), _join(ubi, "upc.exe"),
                                _join(pf86, "Ubisoft", "Ubisoft Game Launcher", "UbisoftConnect.exe"),
                                _join(pf86, "Ubisoft", "Ubisoft Game Launcher", "upc.exe"))
    bnet = pick(ctx.uninstall_entry("Battle.net"), "InstallLocation")
    exe["battlenet"] = first_file(_join(bnet, "Battle.net.exe"), _join(pf86, "Battle.net", "Battle.net.exe"),
                                  _join(pf, "Battle.net", "Battle.net.exe"),
                                  _join(pf86, "Battle.net", "Battle.net Launcher.exe"))
    exe["riot"] = find_riot_client(ctx)
    rs = r.value("HKLM", r"SOFTWARE\WOW6432Node\Rockstar Games\Launcher", "InstallFolder")
    exe["rockstar"] = first_file(_join(rs, "Launcher.exe"), _join(pf, "Rockstar Games", "Launcher", "Launcher.exe"))
    exe["amazon"] = first_file(_join(ctx.localappdata, "Amazon Games", "App", "Amazon Games.exe"))

    out = {k: {"exe": exe.get(k), "installed": bool(exe.get(k))} for k in LAUNCHERS if k != "custom"}
    out["steam"]["installed"] = bool(sr or exe["steam"])
    xbox_pkg = _join(ctx.localappdata, "Packages", "Microsoft.GamingApp_8wekyb3d8bbwe")
    out["xbox"]["installed"] = bool(xbox_pkg and os.path.isdir(xbox_pkg))
    return out


# --------------------------------------------------------------------------
# Steam
# --------------------------------------------------------------------------
_VDF_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])|(//[^\n]*)')


def parse_vdf(text: str) -> dict:
    """Parse Valve's text KeyValues format. Keys are lower-cased."""
    root: dict = {}
    stack = [root]
    key = None
    for m in _VDF_TOKEN.finditer(text):
        s, brace, comment = m.groups()
        if comment is not None:
            continue
        if brace == "{":
            child: dict = {}
            stack[-1][(key or "").lower()] = child
            stack.append(child)
            key = None
        elif brace == "}":
            if len(stack) > 1:
                stack.pop()
            key = None
        else:
            s = re.sub(r"\\(.)", lambda mm: {"n": "\n", "t": "\t"}.get(mm.group(1), mm.group(1)), s)
            if key is None:
                key = s
            else:
                stack[-1][key.lower()] = s
                key = None
    return root


def steam_libraries(root: str) -> list:
    libs = [root]
    vdf = os.path.join(root, "steamapps", "libraryfolders.vdf")
    if os.path.isfile(vdf):
        folders = parse_vdf(read_text(vdf)).get("libraryfolders") or {}
        for k, v in folders.items():
            if k.isdigit():
                p = v.get("path") if isinstance(v, dict) else v
                if p:
                    libs.append(p)
    out, seen = [], set()
    for p in libs:
        n = norm_path(p)
        if n not in seen and os.path.isdir(os.path.join(p, "steamapps")):
            seen.add(n)
            out.append(p)
    return out


def scan_steam(ctx: ScanContext) -> list:
    if not ctx.steam_root:
        return []
    games = []
    for lib in steam_libraries(ctx.steam_root):
        apps = os.path.join(lib, "steamapps")
        for acf in sorted(glob.glob(os.path.join(apps, "appmanifest_*.acf"))):
            try:
                st = parse_vdf(read_text(acf)).get("appstate") or {}
            except OSError:
                continue
            appid, name = str(st.get("appid", "")).strip(), st.get("name") or ""
            if not appid.isdigit() or not name:
                continue
            if int(appid) in STEAM_TOOL_IDS or STEAM_TOOL_NAME.match(name):
                continue
            try:
                flags = int(st.get("stateflags") or 4)
            except ValueError:
                flags = 4
            if not flags & 4:  # still downloading for the first time
                continue
            install_dir = os.path.join(apps, "common", st.get("installdir") or "")
            games.append(make_game("steam", appid, name,
                                   {"type": "uri", "target": f"steam://rungameid/{appid}"},
                                   install_dir, steam_appid=int(appid)))
    return games


# --------------------------------------------------------------------------
# Epic Games
# --------------------------------------------------------------------------
def epic_manifest_dir(ctx: ScanContext) -> str | None:
    cands = []
    p = ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Epic Games\EpicGamesLauncher", "AppDataPath")
    if p:
        cands.append(os.path.join(p, "Manifests"))
    if ctx.programdata:
        cands.append(os.path.join(ctx.programdata, "Epic", "EpicGamesLauncher", "Data", "Manifests"))
    if IS_MAC:
        cands.append(str(Path.home() / "Library" / "Application Support" / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"))
    return next((c for c in cands if os.path.isdir(c)), None)


def scan_epic(ctx: ScanContext) -> list:
    d = epic_manifest_dir(ctx)
    if not d:
        return []
    q = urllib.parse.quote
    games = []
    for f in sorted(glob.glob(os.path.join(d, "*.item"))):
        try:
            j = json.loads(read_text(f))
        except (OSError, ValueError):
            continue
        if j.get("bIsIncompleteInstall"):
            continue
        cats = [str(c).lower() for c in j.get("AppCategories") or []]
        if cats and "games" not in cats:   # engines, plugins, etc.
            continue
        app = j.get("AppName")
        if not app or (j.get("MainGameAppName") or app) != app:   # DLC
            continue
        loc = j.get("InstallLocation") or ""
        if loc and not os.path.isdir(loc):
            continue
        ns, cid = j.get("CatalogNamespace"), j.get("CatalogItemId")
        target = (f"com.epicgames.launcher://apps/{q(ns, safe='')}%3A{q(cid, safe='')}%3A{q(app, safe='')}"
                  if ns and cid else f"com.epicgames.launcher://apps/{q(app, safe='')}")
        games.append(make_game("epic", app, j.get("DisplayName") or app,
                               {"type": "uri", "target": target + "?action=launch&silent=true"}, loc))
    return games


# --------------------------------------------------------------------------
# GOG Galaxy
# --------------------------------------------------------------------------
def scan_gog(ctx: ScanContext) -> list:
    base = r"SOFTWARE\WOW6432Node\GOG.com\Games"
    galaxy = ctx.launcher_exe("gog")
    games = []
    for key in ctx.reg.subkeys("HKLM", base):
        v = ctx.reg.values("HKLM", base + "\\" + key)
        if pick(v, "dependsOn"):          # DLC
            continue
        name = pick(v, "gameName", "startMenu")
        path = pick(v, "path")
        if not name or not path or not os.path.isdir(path):
            continue
        gid = str(pick(v, "gameID", default=key))
        exe = pick(v, "exe")
        if galaxy:
            launch = {"type": "exe", "target": galaxy,
                      "args": f'/command=runGame /gameId={gid} /path="{path}"'}
        elif exe and os.path.isfile(exe):
            launch = {"type": "exe", "target": exe, "args": pick(v, "launchParam", default=""),
                      "cwd": pick(v, "workingDir", default=path)}
        else:
            continue
        games.append(make_game("gog", gid, name, launch, path))
    return games


# --------------------------------------------------------------------------
# Ubisoft Connect
# --------------------------------------------------------------------------
def scan_ubisoft(ctx: ScanContext) -> list:
    base = r"SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"
    games = []
    for uid in ctx.reg.subkeys("HKLM", base):
        d = ctx.reg.value("HKLM", base + "\\" + uid, "InstallDir")
        if not d or not os.path.isdir(d):
            continue
        name = (pick(ctx.uninstall_entry(f"Uplay Install {uid}"), "DisplayName")
                or os.path.basename(os.path.normpath(d)))
        games.append(make_game("ubisoft", uid, name, {"type": "uri", "target": f"uplay://launch/{uid}/0"}, d))
    return games


# --------------------------------------------------------------------------
# EA app (and old Origin installs)
# --------------------------------------------------------------------------
def resolve_ea_path(file_path: str, install_dir: str, reg: Registry) -> str:
    """installerdata.xml paths look like '[HKEY_LOCAL_MACHINE\\SOFTWARE\\Respawn\\Apex\\Install Dir]r5apex.exe'."""
    m = re.match(r"\[(HKEY_[A-Z_]+)\\(.+)\\([^\\\]]*)\](.*)$", file_path.strip())
    if not m:
        return os.path.join(install_dir, file_path.strip().lstrip("\\/"))
    root = {"HKEY_LOCAL_MACHINE": "HKLM", "HKEY_CURRENT_USER": "HKCU"}.get(m.group(1), "HKLM")
    key, name, rest = m.group(2), m.group(3), m.group(4)
    base = reg.value(root, key, name)
    if not base and key.upper().startswith("SOFTWARE\\"):
        base = reg.value(root, "SOFTWARE\\WOW6432Node\\" + key[9:], name)
    return os.path.join(base or install_dir, rest.lstrip("\\/"))


def ea_exe_from_installerdata(xml_path: str, install_dir: str, reg: Registry) -> str | None:
    try:
        text = read_text(xml_path)
    except OSError:
        return None
    for block in re.findall(r"<launcher\b.*?</launcher>", text, re.S | re.I):
        if re.search(r"<trial>\s*1\s*</trial>", block, re.I):
            continue
        fp = re.search(r"<filePath>\s*(.*?)\s*</filePath>", block, re.S | re.I)
        if fp:
            exe = resolve_ea_path(fp.group(1), install_dir, reg)
            if os.path.isfile(exe):
                return os.path.normpath(exe)
    return None


def ea_offers(ctx: ScanContext) -> dict:
    """{install dir: offer id} from the LocalContent manifests EA keeps for installed games."""
    offers = {}
    lc = os.path.join(ctx.programdata, "Origin", "LocalContent") if ctx.programdata else None
    if not lc or not os.path.isdir(lc):
        return offers
    for f in glob.glob(os.path.join(lc, "**", "*.mfst"), recursive=True):
        try:
            q = urllib.parse.parse_qs(read_text(f).strip().lstrip("?"))
        except OSError:
            continue
        oid = (q.get("id") or [Path(f).stem])[0].split("@")[0]
        inst = (q.get("dipinstallpath") or [""])[0]
        if oid and inst:
            offers[norm_path(inst)] = oid
    return offers


def scan_ea(ctx: ScanContext) -> list:
    offers = ea_offers(ctx)
    games = []
    for e in ctx.uninstall:
        loc = pick(e, "InstallLocation", default="")
        us = str(pick(e, "UninstallString", default="")).lower()
        if not loc or not os.path.isdir(loc):
            continue
        xml = os.path.join(loc, "__Installer", "installerdata.xml")
        if not (os.path.isfile(xml) or ("eainstaller" in us and "cleanup" in us)):
            continue
        oid = offers.get(norm_path(loc))
        exe = None if oid else ea_exe_from_installerdata(xml, loc, ctx.reg)
        if oid:
            launch = {"type": "uri", "target": f"origin2://game/launch?offerIds={urllib.parse.quote(oid)}"}
        elif exe:
            launch = {"type": "exe", "target": exe, "args": ""}
        else:
            launch = {"type": "launcher", "target": "ea"}
        gid = oid or re.sub(r"[^\w.]+", "-", e["_key"]).strip("-").lower()
        games.append(make_game("ea", gid, pick(e, "DisplayName") or os.path.basename(loc), launch, loc))
    return games


# --------------------------------------------------------------------------
# Battle.net
# --------------------------------------------------------------------------
def scan_battlenet(ctx: ScanContext) -> list:
    client = ctx.launcher_exe("battlenet")
    games = []
    for e in ctx.uninstall:
        us = str(pick(e, "UninstallString", default=""))
        if "battle.net" not in us.lower() and "blizzard" not in us.lower():
            continue
        m = re.search(r"--uid=([\w.-]+)", us)
        if not m:
            continue
        uid = m.group(1).lower()
        if uid in ("battle.net", "bna", "agent"):
            continue
        code = BNET_CODES.get(uid)
        if client and code:
            launch = {"type": "exe", "target": client, "args": f'--exec="launch {code}"'}
        else:
            launch = {"type": "launcher", "target": "battlenet"}
        games.append(make_game("battlenet", uid, pick(e, "DisplayName") or uid, launch,
                               pick(e, "InstallLocation", default="")))
    return games


# --------------------------------------------------------------------------
# Riot Client (VALORANT, League of Legends, ...)
# --------------------------------------------------------------------------
def scan_riot(ctx: ScanContext) -> list:
    client = ctx.launcher_exe("riot")
    games = []
    for e in ctx.uninstall:
        us = str(pick(e, "UninstallString", default=""))
        m = re.search(r"--uninstall-product=([\w.-]+)", us)
        if m:
            product = m.group(1)
            pm = re.search(r"--uninstall-patchline=([\w.-]+)", us)
            patch = pm.group(1) if pm else "live"
        else:
            km = re.match(r"Riot Game ([\w-]+)\.([\w-]+)$", str(e.get("_key", "")))
            if not km:
                continue
            product, patch = km.groups()
        if product.lower() in ("riot_client", "riotclient"):
            continue
        if client:
            launch = {"type": "exe", "target": client,
                      "args": f"--launch-product={product} --launch-patchline={patch}"}
        else:
            launch = {"type": "launcher", "target": "riot"}
        name = pick(e, "DisplayName") or product.replace("_", " ").title()
        games.append(make_game("riot", f"{product}.{patch}", name, launch,
                               pick(e, "InstallLocation", default="")))
    return games


# --------------------------------------------------------------------------
# Rockstar Games Launcher
# --------------------------------------------------------------------------
def scan_rockstar(ctx: ScanContext) -> list:
    launcher = ctx.launcher_exe("rockstar")
    games = []
    for e in ctx.uninstall:
        us = str(pick(e, "UninstallString", default=""))
        if "rockstar games" not in us.lower():
            continue
        m = re.search(r"-uninstall=([\w.-]+)", us, re.I)
        if not m or m.group(1).lower() in ("launcher", "socialclub", "rockstargameslauncher"):
            continue
        loc = pick(e, "InstallLocation", default="")
        if not loc or not os.path.isdir(loc):
            continue
        if launcher:
            launch = {"type": "exe", "target": launcher, "args": f'-launchTitleInFolder "{loc}"'}
        else:
            launch = {"type": "launcher", "target": "rockstar"}
        games.append(make_game("rockstar", m.group(1).lower(), pick(e, "DisplayName") or m.group(1), launch, loc))
    return games


# --------------------------------------------------------------------------
# Amazon Games
# --------------------------------------------------------------------------
def scan_amazon(ctx: ScanContext) -> list:
    db = _join(ctx.localappdata, "Amazon Games", "Data", "Games", "Sql", "GameInstallInfo.sqlite")
    if not db or not os.path.isfile(db):
        return []
    con = sqlite3.connect(f"file:{urllib.request.pathname2url(db)}?mode=ro", uri=True, timeout=3)
    try:
        rows = con.execute("SELECT Id, ProductTitle, InstallDirectory FROM DbSet WHERE Installed = 1").fetchall()
    finally:
        con.close()
    return [make_game("amazon", gid, title, {"type": "uri", "target": f"amazon-games://play/{gid}"}, inst or "")
            for gid, title, inst in rows if gid and title]


# --------------------------------------------------------------------------
# Xbox app / PC Game Pass
# --------------------------------------------------------------------------
XBOX_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$out = @()
foreach ($p in Get-AppxPackage) {
  if ($p.IsFramework -or $p.IsResourcePackage -or -not $p.InstallLocation) { continue }
  $loc = $p.InstallLocation
  if (-not (($loc -match '\\XboxGames\\') -or (Test-Path -LiteralPath (Join-Path $loc 'MicrosoftGame.config')))) { continue }
  $m = Get-AppxPackageManifest $p
  $app = @($m.Package.Applications.Application)[0]
  $out += [pscustomobject]@{ Name = [string]$m.Package.Properties.DisplayName; Pkg = $p.Name;
                             Family = $p.PackageFamilyName; AppId = [string]$app.Id; Path = $loc }
}
ConvertTo-Json -InputObject @($out) -Compress
"""


def xbox_name(item: dict) -> str:
    name = str(item.get("Name") or "").strip()
    if name and not name.lower().startswith("ms-resource:"):
        return name
    m = re.search(r"[\\/]XboxGames[\\/]([^\\/]+)", str(item.get("Path") or ""), re.I)
    if m:
        return m.group(1)
    pkg = str(item.get("Pkg") or "").split(".")[-1]
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", pkg) or "Xbox game"


def scan_xbox(ctx: ScanContext) -> list:
    if not IS_WIN:
        return []
    raw = run_powershell(XBOX_SCRIPT, timeout=60).strip()
    if not raw:
        return []
    items = json.loads(raw)
    if isinstance(items, dict):
        items = [items]
    games = []
    for it in items:
        fam, app = it.get("Family"), it.get("AppId")
        if fam and app:
            games.append(make_game("xbox", fam, xbox_name(it), {"type": "appx", "target": f"{fam}!{app}"},
                                   it.get("Path") or ""))
    return games


# --------------------------------------------------------------------------
# Scan everything
# --------------------------------------------------------------------------
# Order matters for duplicates: a game installed through Steam or Epic that also
# registers with Ubisoft/EA keeps its Steam/Epic entry.
SCANNERS = [
    ("steam", scan_steam), ("epic", scan_epic), ("gog", scan_gog), ("ubisoft", scan_ubisoft),
    ("ea", scan_ea), ("battlenet", scan_battlenet), ("riot", scan_riot),
    ("rockstar", scan_rockstar), ("amazon", scan_amazon), ("xbox", scan_xbox),
]


def scan_all(ctx: ScanContext | None = None) -> dict:
    ctx = ctx or ScanContext()
    results, errors = {}, []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {key: pool.submit(fn, ctx) for key, fn in SCANNERS}
        for key, fut in futures.items():
            try:
                results[key] = fut.result(timeout=90) or []
            except Exception as e:  # one broken launcher must not hide the others
                log.exception("Scanning %s failed", key)
                errors.append(f"{LAUNCHERS[key]['name']}: {type(e).__name__}: {e}")
                results[key] = []
    games, seen_ids, seen_dirs = [], set(), set()
    for key, _ in SCANNERS:
        for g in results[key]:
            d = norm_path(g["install_dir"])
            if g["id"] in seen_ids or (d and d in seen_dirs):
                continue
            seen_ids.add(g["id"])
            if d:
                seen_dirs.add(d)
            games.append(g)
    launchers = {k: dict(v) for k, v in ctx.launchers.items()}
    for g in games:
        if g["launcher"] in launchers:
            launchers[g["launcher"]]["installed"] = True
    return {"games": games, "launchers": launchers, "errors": errors, "steam_root": ctx.steam_root}


# --------------------------------------------------------------------------
# Starting things
# --------------------------------------------------------------------------
def command_line(exe: str, args: str = ""):
    if IS_WIN:
        return f'"{exe}" {args}'.strip()
    return [exe] + shlex.split(args or "")


def popen_detached(cmd, cwd=None):
    kw = {"stdin": DEVNULL, "stdout": DEVNULL, "stderr": DEVNULL, "close_fds": True}
    if IS_WIN:
        kw["creationflags"] = CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS
    else:
        kw["start_new_session"] = True
    subprocess.Popen(cmd, cwd=cwd if cwd and os.path.isdir(cwd) else None, **kw)


def start_exe(exe: str, args: str = "", cwd: str | None = None):
    if not os.path.isfile(exe):
        raise HubError(f"Couldn't find {os.path.basename(exe)}. Was it moved or uninstalled? Try Rescan.")
    cwd = cwd if cwd and os.path.isdir(cwd) else os.path.dirname(exe)
    try:
        if IS_WIN and sys.version_info >= (3, 10):
            os.startfile(exe, "open", args or "", cwd)   # like a double-click: handles admin prompts
        else:
            popen_detached(command_line(exe, args), cwd)
    except OSError as e:
        raise HubError(f"Couldn't start {os.path.basename(exe)}: {e.strerror or e}") from e


def open_uri(uri: str):
    try:
        if IS_WIN:
            os.startfile(uri)
        elif IS_MAC:
            subprocess.Popen(["open", uri], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
        else:
            subprocess.Popen(["xdg-open", uri], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
    except OSError as e:
        scheme = uri.split(":", 1)[0]
        raise HubError(f"Your PC couldn't open a \u201c{scheme}:\u201d link. Is that launcher still installed?") from e


def open_path(path: str):
    try:
        if IS_WIN:
            os.startfile(path)
        else:
            subprocess.Popen(["open" if IS_MAC else "xdg-open", path], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
    except OSError as e:
        raise HubError(f"Couldn't open {path}: {e.strerror or e}") from e


def open_appx(aumid: str):
    if not IS_WIN:
        raise HubError("Xbox games can only be started on Windows.")
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + aumid], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)


def launch_from_target(target: str, args: str = "") -> dict:
    """Turn what a person typed (a path, shortcut, URL or command) into a launch spec."""
    t = (target or "").strip()
    m = re.match(r'^"([^"]+)"\s*(.*)$', t)
    if m:
        t, args = m.group(1), (args or m.group(2))
    elif re.search(r"\.exe\s+\S", t, re.I) and not os.path.exists(t):
        exe, rest = re.split(r"(?<=\.exe)\s+", t, maxsplit=1, flags=re.I)
        t, args = exe, (args or rest)
    low = t.lower()
    if re.match(r"^[a-z]:[\\/]", t, re.I) or t.startswith(("\\\\", "/")):
        return {"type": "exe", "target": t, "args": args or ""} if low.endswith(".exe") else {"type": "open", "target": t}
    if low.startswith("shell:appsfolder\\"):
        return {"type": "appx", "target": t.split("\\", 1)[1]}
    if low.startswith("shell:"):
        return {"type": "open", "target": t}
    if re.match(r"^[a-z][a-z0-9+.\-]*:", t, re.I):
        return {"type": "uri", "target": t}
    return {"type": "exe", "target": t, "args": args or ""} if low.endswith(".exe") else {"type": "open", "target": t}


def describe_launch(spec: dict) -> str:
    kind, target = spec.get("type"), spec.get("target", "")
    if kind == "exe":
        return f'"{target}" {spec.get("args", "")}'.strip()
    if kind == "appx":
        return "shell:AppsFolder\\" + target
    if kind == "launcher":
        return f"Opens {LAUNCHERS.get(target, {}).get('name', target)} (pick the game there)"
    return target


def run_launch(spec: dict, launchers: dict):
    kind, target = spec.get("type"), spec.get("target", "")
    if kind == "uri":
        open_uri(target)
    elif kind == "exe":
        start_exe(target, spec.get("args", ""), spec.get("cwd"))
    elif kind == "open":
        if not (target.lower().startswith("shell:") or os.path.exists(target)):
            raise HubError(f"Couldn't find {target}. Was it moved or deleted?")
        open_path(target)
    elif kind == "appx":
        open_appx(target)
    elif kind == "launcher":
        open_launcher(target, launchers)
    else:
        raise HubError("Game Hub doesn't know how to start this one.")


def open_launcher(key: str, launchers: dict):
    d = LAUNCHERS.get(key)
    if not d or key == "custom":
        raise HubError("Unknown launcher.")
    exe = (launchers.get(key) or {}).get("exe")
    if exe and os.path.isfile(exe):
        start_exe(exe)
    elif d.get("appx") and IS_WIN:
        open_appx(d["appx"])
    elif d.get("uri"):
        open_uri(d["uri"])
    else:
        raise HubError(f"Couldn't find {d['name']} on this PC.")


def close_launcher(key: str, launchers: dict):
    d = LAUNCHERS.get(key)
    if not d or key == "custom":
        raise HubError("Unknown launcher.")
    exe = (launchers.get(key) or {}).get("exe")
    if key == "steam" and exe:
        popen_detached(command_line(exe, "-shutdown"))   # lets Steam sync and exit cleanly
        return
    if not IS_WIN:
        raise HubError("Closing launchers is only supported on Windows.")
    for proc in d["procs"]:
        subprocess.run(["taskkill", "/F", "/IM", proc], stdout=DEVNULL, stderr=DEVNULL, timeout=15, **NO_WINDOW)
    if d.get("window_title"):
        image, title = d["window_title"]
        subprocess.run(["taskkill", "/F", "/FI", f"IMAGENAME eq {image}", "/FI", f"WINDOWTITLE eq {title}"],
                       stdout=DEVNULL, stderr=DEVNULL, timeout=15, **NO_WINDOW)
    _proc_cache["t"] = 0


_proc_cache = {"t": 0.0, "names": set()}
_proc_lock = threading.Lock()


def running_processes(max_age: float = 2.0) -> set:
    with _proc_lock:
        now = time.time()
        if now - _proc_cache["t"] < max_age:
            return _proc_cache["names"]
        names = set()
        try:
            if IS_WIN:
                out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                                     errors="replace", timeout=15, **NO_WINDOW).stdout
                for line in out.splitlines():
                    if line.startswith('"'):
                        names.add(line[1:].split('"', 1)[0].lower())
            else:
                out = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True,
                                     errors="replace", timeout=15, stdin=DEVNULL).stdout
                names = {os.path.basename(x.strip()).lower() for x in out.splitlines() if x.strip()}
        except (OSError, subprocess.SubprocessError) as e:
            log.warning("Couldn't list processes: %s", e)
        _proc_cache.update(t=now, names=names)
        return names


def launcher_is_running(key: str, procs: set) -> bool:
    for p in LAUNCHERS[key]["procs"]:
        p = p.lower()
        if p in procs or (not IS_WIN and p.endswith(".exe") and p[:-4] in procs):
            return True
    return False


def browse_file(kind: str) -> dict:
    """Show the Windows file picker and return the chosen path."""
    if not IS_WIN:
        raise HubError("The file picker only works on Windows. Paste the path instead.")
    if kind == "image":
        title, filt = "Choose a cover image", "Images|*.jpg;*.jpeg;*.png;*.webp;*.gif;*.bmp|All files|*.*"
    else:
        title, filt = "Choose a game", "Games and shortcuts|*.exe;*.lnk;*.url;*.bat;*.cmd|All files|*.*"
    script = ("Add-Type -AssemblyName System.Windows.Forms;"
              "$d=New-Object System.Windows.Forms.OpenFileDialog;"
              f"$d.Title='{title}';$d.Filter='{filt}';$d.DereferenceLinks=$false;"
              "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
              "if($d.ShowDialog($o) -eq [System.Windows.Forms.DialogResult]::OK){$d.FileName}")
    lines = [x.strip() for x in run_powershell(script, timeout=900).splitlines() if x.strip()]
    return {"path": lines[-1] if lines else None}


# --------------------------------------------------------------------------
# Cover art: Steam has art for most PC games, even ones you got elsewhere.
# --------------------------------------------------------------------------
def best_steam_match(name: str, items: list) -> int | None:
    target = norm_title(name)
    best, best_score = None, 0.0
    for it in items:
        if it.get("type", "app") != "app":
            continue
        score = difflib.SequenceMatcher(None, target, norm_title(it.get("name", ""))).ratio()
        if score > best_score:
            best, best_score = it, score
    return int(best["id"]) if best and best_score >= 0.82 else None


def steam_search_appid(name: str) -> int | None:
    q = urllib.parse.urlencode({"term": clean_name(name), "l": "english", "cc": "US"})
    req = urllib.request.Request(f"https://store.steampowered.com/api/storesearch/?{q}",
                                 headers={"User-Agent": f"GameHub/{VERSION}"})
    with urllib.request.urlopen(req, timeout=8) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return best_steam_match(name, data.get("items") or [])


# --------------------------------------------------------------------------
# Saved data: favorites, hidden games, your own games, play history, edits
# --------------------------------------------------------------------------
class Store:
    DEFAULTS = {"favorites": [], "hidden": [], "custom": [], "stats": {}, "overrides": {}, "covers": {}}

    def __init__(self, path: Path | None, initial: dict | None = None):
        self.path = path
        self.lock = threading.RLock()
        self.data = json.loads(json.dumps(self.DEFAULTS))
        if path and path.is_file():
            try:
                loaded = json.loads(path.read_text("utf-8"))
                for k, default in self.DEFAULTS.items():
                    if isinstance(loaded.get(k), type(default)):
                        self.data[k] = loaded[k]
            except (OSError, ValueError):
                log.exception("Couldn't read %s, starting fresh", path)
                try:
                    path.replace(path.with_suffix(".broken.json"))
                except OSError:
                    pass
        if initial:
            self.data.update(json.loads(json.dumps(initial)))

    def save(self):
        if not self.path:
            return
        with self.lock:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), "utf-8")
            os.replace(tmp, self.path)


def custom_game(rec: dict) -> dict:
    spec = launch_from_target(rec.get("target", ""), rec.get("args", ""))
    folder = ""
    if spec["type"] in ("exe", "open") and os.path.exists(spec["target"]):
        folder = os.path.dirname(spec["target"])
    return make_game("custom", rec["id"].split(":", 1)[1], rec.get("name"), spec, folder)


class Library:
    def __init__(self, store: Store, demo: bool = False):
        self.store = store
        self.demo = demo
        self.games: list = []
        self.launchers: dict = {}
        self.errors: list = []
        self.steam_root: str | None = None
        self.scanned_at = 0.0
        self._scan_lock = threading.Lock()
        self._ready = threading.Event()

    # -- scanning --
    def scan(self):
        with self._scan_lock:
            t0 = time.time()
            try:
                res = demo_library() if self.demo else scan_all()
            except Exception as e:
                log.exception("Scan failed")
                res = {"games": [], "launchers": {}, "errors": [f"Scan failed: {e}"], "steam_root": None}
            self.games, self.launchers = res["games"], res["launchers"]
            self.errors, self.steam_root = res["errors"], res["steam_root"]
            self.scanned_at = time.time()
            log.info("Scan found %d games in %.1fs", len(self.games), self.scanned_at - t0)
            self._ready.set()

    def wait_ready(self):
        if not self._ready.wait(180):
            raise HubError("Still scanning your launchers\u2026 try again in a moment.")

    # -- lookups --
    def all_games(self) -> list:
        return self.games + [custom_game(c) for c in self.store.data["custom"]]

    def get(self, gid) -> dict:
        self.wait_ready()
        for g in self.all_games():
            if g["id"] == gid:
                return g
        raise HubError("That game isn't in your library anymore. Try Rescan.")

    def display_name(self, g) -> str:
        return self.store.data["overrides"].get(g["id"], {}).get("name") or g["name"]

    def effective_launch(self, g) -> dict:
        o = self.store.data["overrides"].get(g["id"], {})
        return launch_from_target(o["launch"]) if o.get("launch") else g["launch"]

    def public_game(self, g) -> dict:
        s = self.store.data
        gid = g["id"]
        o = s["overrides"].get(gid, {})
        st = s["stats"].get(gid, {})
        cover = o.get("cover") or ""
        if cover and not re.match(r"^https?://", cover, re.I):
            cover = "/cover-file?id=" + urllib.parse.quote(gid, safe="")
        return {
            "id": gid, "name": o.get("name") or g["name"], "original_name": g["name"],
            "launcher": g["launcher"], "install_dir": g.get("install_dir") or "",
            "steam_appid": g.get("steam_appid"), "cover": cover, "cover_override": o.get("cover", ""),
            "favorite": gid in s["favorites"], "hidden": gid in s["hidden"],
            "last_played": st.get("last"), "plays": st.get("count", 0),
            "launch_desc": describe_launch(self.effective_launch(g)),
            "launch_override": o.get("launch", ""), "custom": g["launcher"] == "custom",
        }

    def public_launchers(self) -> list:
        counts = Counter(g["launcher"] for g in self.all_games())
        out = []
        for key, d in LAUNCHERS.items():
            info = self.launchers.get(key, {})
            installed = counts[key] > 0 if key == "custom" else bool(info.get("installed") or counts[key])
            out.append({"key": key, "name": d["name"], "short": d["short"], "color": d["color"],
                        "installed": installed, "games": counts[key], "exe": info.get("exe") or ""})
        return out

    def snapshot(self) -> dict:
        self.wait_ready()
        with self.store.lock:
            games = [self.public_game(g) for g in self.all_games()]
        return {"games": games, "launchers": self.public_launchers(), "errors": self.errors,
                "scanned_at": self.scanned_at, "platform": sys.platform, "version": VERSION, "demo": self.demo}

    # -- actions --
    def launch(self, gid) -> dict:
        g = self.get(gid)
        if not self.demo:
            run_launch(self.effective_launch(g), self.launchers)
        with self.store.lock:
            st = self.store.data["stats"].setdefault(gid, {})
            st["last"] = time.time()
            st["count"] = int(st.get("count", 0)) + 1
            self.store.save()
        return {"ok": True, "demo": self.demo, "last_played": st["last"], "plays": st["count"]}

    def set_flag(self, list_name: str, gid, on: bool) -> dict:
        self.get(gid)
        with self.store.lock:
            items = self.store.data[list_name]
            if on and gid not in items:
                items.append(gid)
            elif not on and gid in items:
                items.remove(gid)
            self.store.save()
        return {"ok": True}

    def edit(self, gid, name=None, cover=None, launch=None) -> dict:
        g = self.get(gid)
        cover = None if cover is None else str(cover).strip().strip('"')
        if cover and not re.match(r"^https?://", cover, re.I) and not os.path.isfile(cover):
            raise HubError("Couldn't find that image file.")
        with self.store.lock:
            o = self.store.data["overrides"].setdefault(gid, {})
            for field, value in (("name", name), ("cover", cover), ("launch", launch)):
                if value is None:
                    continue
                value = str(value).strip()
                if value and not (field == "name" and value == g["name"]):
                    o[field] = value
                else:
                    o.pop(field, None)
            if not o:
                self.store.data["overrides"].pop(gid, None)
            self.store.save()
            return self.public_game(g)

    def add_custom(self, name, target, args="") -> dict:
        target = str(target or "").strip()
        if not target:
            raise HubError("Choose a game file, or paste a path or link.")
        spec = launch_from_target(target, args)
        if spec["type"] in ("exe", "open") and not spec["target"].lower().startswith("shell:") \
                and not os.path.exists(spec["target"]):
            raise HubError("Couldn't find that file. Check the path.")
        name = clean_name(name) or Path(spec["target"]).stem or spec["target"]
        rec = {"id": f"custom:{uuid.uuid4().hex[:10]}", "name": name, "target": target, "args": str(args or "").strip()}
        with self.store.lock:
            self.store.data["custom"].append(rec)
            self.store.save()
            return self.public_game(custom_game(rec))

    def remove_custom(self, gid) -> dict:
        with self.store.lock:
            d = self.store.data
            before = len(d["custom"])
            d["custom"] = [c for c in d["custom"] if c["id"] != gid]
            if len(d["custom"]) == before:
                raise HubError("Only games you added yourself can be removed.")
            for k in ("favorites", "hidden"):
                if gid in d[k]:
                    d[k].remove(gid)
            d["stats"].pop(gid, None)
            d["overrides"].pop(gid, None)
            self.store.save()
        return {"ok": True}

    def cover_info(self, gid) -> dict:
        g = self.get(gid)
        if g.get("steam_appid"):
            return {"appid": g["steam_appid"]}
        name = self.display_name(g)
        key = norm_title(name)
        if not key:
            return {"appid": None}
        covers = self.store.data["covers"]
        if key in covers:
            return {"appid": covers[key]}
        try:
            appid = steam_search_appid(name)
        except Exception as e:   # offline: try again next time
            log.info("Cover lookup for %r failed: %s", name, e)
            return {"appid": None}
        with self.store.lock:
            covers[key] = appid
            self.store.save()
        return {"appid": appid}

    def steam_art_file(self, appid: str, kind: str) -> str | None:
        if not self.steam_root or not appid.isdigit() or kind not in ("library_600x900.jpg", "header.jpg"):
            return None
        cache = os.path.join(self.steam_root, "appcache", "librarycache")
        return first_file(os.path.join(cache, f"{appid}_{kind}"), os.path.join(cache, appid, kind),
                          *glob.glob(os.path.join(cache, appid, "*", kind)))

    def cover_file(self, gid) -> str | None:
        cover = self.store.data["overrides"].get(gid, {}).get("cover", "")
        return cover if cover and os.path.isfile(cover) else None

    def open_folder(self, gid) -> dict:
        d = self.get(gid).get("install_dir")
        if not d or not os.path.isdir(d):
            raise HubError("Couldn't find this game's folder.")
        open_path(d)
        return {"ok": True}

    def running(self) -> dict:
        if self.demo:
            return {k: k in ("steam", "battlenet", "riot") for k in LAUNCHERS if k != "custom"}
        procs = running_processes()
        return {k: launcher_is_running(k, procs) for k in LAUNCHERS if k != "custom"}

    def open_launcher(self, key) -> dict:
        if not self.demo:
            open_launcher(key, self.launchers)
        return {"ok": True}

    def close_launcher(self, key) -> dict:
        if not self.demo:
            close_launcher(key, self.launchers)
        return {"ok": True}

    def close_all(self) -> dict:
        running = self.running()
        closed = [k for k, on in running.items() if on and (self.launchers.get(k) or {}).get("installed")]
        if not self.demo:
            for k in closed:
                try:
                    close_launcher(k, self.launchers)
                except Exception:
                    log.exception("Closing %s failed", k)
        return {"ok": True, "closed": [LAUNCHERS[k]["name"] for k in closed]}


# --------------------------------------------------------------------------
# Demo library (for previews and tests; nothing is launched)
# --------------------------------------------------------------------------
DEMO_GAMES = [
    ("steam", "1086940", "Baldur's Gate 3"), ("steam", "1245620", "ELDEN RING"),
    ("steam", "570", "Dota 2"), ("steam", "730", "Counter-Strike 2"),
    ("steam", "1091500", "Cyberpunk 2077"), ("steam", "1145360", "Hades"),
    ("steam", "413150", "Stardew Valley"), ("steam", "105600", "Terraria"),
    ("steam", "2358720", "Black Myth: Wukong"), ("steam", "1172470", "Apex Legends"),
    ("steam", "1623730", "Palworld"), ("epic", "Fortnite", "Fortnite"),
    ("epic", "Sugar", "Rocket League"), ("epic", "AlanWake2", "Alan Wake 2"),
    ("gog", "1207664663", "The Witcher 3: Wild Hunt"), ("gog", "1771589310", "Disco Elysium"),
    ("ea", "fc25", "EA SPORTS FC\u2122 25"), ("ea", "bf2042", "Battlefield\u2122 2042"),
    ("ea", "sims4", "The Sims\u2122 4"), ("ubisoft", "635", "Tom Clancy's Rainbow Six Siege"),
    ("ubisoft", "11903", "Assassin's Creed Mirage"), ("battlenet", "prometheus", "Overwatch"),
    ("battlenet", "fenris", "Diablo IV"), ("riot", "valorant.live", "VALORANT"),
    ("riot", "league_of_legends.live", "League of Legends"),
    ("rockstar", "rdr2", "Red Dead Redemption 2"), ("xbox", "forza", "Forza Horizon 5"),
    ("xbox", "starfield", "Starfield"),
]


def demo_library() -> dict:
    games = [make_game(l, gid, name, {"type": "uri", "target": f"demo://{l}/{gid}"},
                       steam_appid=int(gid) if l == "steam" else None) for l, gid, name in DEMO_GAMES]
    launchers = {k: {"exe": None, "installed": k != "amazon"} for k in LAUNCHERS if k != "custom"}
    return {"games": games, "launchers": launchers, "errors": [], "steam_root": None}


def demo_store() -> dict:
    now, h = time.time(), 3600
    return {
        "favorites": ["steam:1086940", "riot:valorant.live", "battlenet:prometheus", "steam:1145360"],
        "stats": {"steam:1086940": {"last": now - 2 * h, "count": 41},
                  "riot:valorant.live": {"last": now - 20 * h, "count": 120},
                  "battlenet:prometheus": {"last": now - 53 * h, "count": 33},
                  "steam:1145360": {"last": now - 120 * h, "count": 12},
                  "epic:Fortnite": {"last": now - 220 * h, "count": 57}},
        "custom": [{"id": "custom:minecraft", "name": "Minecraft Launcher",
                    "target": r"C:\XboxGames\Minecraft Launcher\Content\Minecraft.exe", "args": ""}],
    }


# --------------------------------------------------------------------------
# Local web server
# --------------------------------------------------------------------------
class Hub:
    """App state shared by the request handlers, plus window lifetime tracking."""

    def __init__(self, library: Library, auto_exit: bool = True):
        self.library = library
        self.token = secrets.token_urlsafe(24)
        self.auto_exit = auto_exit
        self.url = ""
        self.clients: dict = {}
        self.had_client = False
        self.started = self.last_change = time.time()
        self.lock = threading.Lock()

    def heartbeat(self, cid) -> dict:
        with self.lock:
            self.clients[str(cid)] = time.time()
            self.had_client = True
        return {"ok": True}

    def bye(self, cid):
        with self.lock:
            self.clients.pop(str(cid), None)
            self.last_change = time.time()

    def should_exit(self) -> bool:
        """Quit once every window is closed (or silent for 3 minutes)."""
        now = time.time()
        with self.lock:
            for cid, t in list(self.clients.items()):
                if now - t > 180:
                    del self.clients[cid]
                    self.last_change = now
            if self.clients:
                return False
            if self.had_client:
                return now - self.last_change > 6
            return now - self.started > 600

    def open_window(self) -> dict:
        open_app_window(self.url)
        return {"ok": True}


def find_app_browser() -> str | None:
    """Edge or Chrome can show a page as a plain app window (no tabs or address bar)."""
    if IS_WIN:
        pf, pf86 = os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        return first_file(os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
                          local and os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(pf, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"))
    if IS_MAC:
        return first_file("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def open_app_window(url: str):
    browser = find_app_browser()
    if browser:
        profile = data_dir() / "window"
        try:
            popen_detached([browser, f"--app={url}", f"--user-data-dir={profile}", "--window-size=1320,860",
                            "--no-first-run", "--no-default-browser-check", "--disable-sync",
                            "--hide-crash-restore-bubble", "--disable-features=Translate"])
            return
        except OSError:
            log.exception("Couldn't open %s", browser)
    webbrowser.open(url)


def _body_id(b):
    return str(b.get("id") or "")


API = {
    ("GET", "/api/library"): lambda hub, b, q: hub.library.snapshot(),
    ("GET", "/api/cover"): lambda hub, b, q: hub.library.cover_info(q("id")),
    ("GET", "/api/status"): lambda hub, b, q: {"running": hub.library.running()},
    ("POST", "/api/rescan"): lambda hub, b, q: (hub.library.scan(), hub.library.snapshot())[1],
    ("POST", "/api/launch"): lambda hub, b, q: hub.library.launch(_body_id(b)),
    ("POST", "/api/favorite"): lambda hub, b, q: hub.library.set_flag("favorites", _body_id(b), bool(b.get("value"))),
    ("POST", "/api/hide"): lambda hub, b, q: hub.library.set_flag("hidden", _body_id(b), bool(b.get("value"))),
    ("POST", "/api/edit"): lambda hub, b, q: hub.library.edit(_body_id(b), b.get("name"), b.get("cover"), b.get("launch")),
    ("POST", "/api/custom/add"): lambda hub, b, q: hub.library.add_custom(b.get("name"), b.get("target"), b.get("args", "")),
    ("POST", "/api/custom/remove"): lambda hub, b, q: hub.library.remove_custom(_body_id(b)),
    ("POST", "/api/open-folder"): lambda hub, b, q: hub.library.open_folder(_body_id(b)),
    ("POST", "/api/launcher/open"): lambda hub, b, q: hub.library.open_launcher(str(b.get("key"))),
    ("POST", "/api/launcher/close"): lambda hub, b, q: hub.library.close_launcher(str(b.get("key"))),
    ("POST", "/api/launchers/close-all"): lambda hub, b, q: hub.library.close_all(),
    ("POST", "/api/browse"): lambda hub, b, q: browse_file(str(b.get("kind") or "game")),
    ("POST", "/api/heartbeat"): lambda hub, b, q: hub.heartbeat(b.get("cid")),
    ("POST", "/api/show"): lambda hub, b, q: hub.open_window(),
}

CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                 ".css": "text/css; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml",
                 ".ico": "image/x-icon", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                 ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp"}

CSP = ("default-src 'self'; img-src 'self' https: http: data:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")


class HubServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not IS_WIN   # on Windows this would let two programs share the port
    hub: Hub


class Handler(BaseHTTPRequestHandler):
    server_version = f"GameHub/{VERSION}"
    server: HubServer

    def log_message(self, fmt, *args):
        log.debug("%s " + fmt, self.address_string(), *args)

    # -- responses --
    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    def _file(self, path: str):
        ctype = CONTENT_TYPES.get(Path(path).suffix.lower())
        if not ctype or not os.path.isfile(path):
            return self._json({"error": "Not found"}, 404)
        with open(path, "rb") as f:
            self._send(200, f.read(), ctype)

    # -- checks --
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

    # -- routing --
    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def _handle(self, method: str):
        try:
            self._route(method)
        except HubError as e:
            self._json({"error": str(e)}, 400)
        except Exception as e:
            log.exception("Request %s %s failed", method, self.path)
            self._json({"error": f"Something went wrong: {e}"}, 500)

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
                html = (WEB_DIR / "index.html").read_text("utf-8")
                html = html.replace("{{TOKEN}}", hub.token).replace("{{VERSION}}", VERSION)
                return self._send(200, html.encode("utf-8"), CONTENT_TYPES[".html"],
                                  {"Content-Security-Policy": CSP})
            if path.startswith("/static/"):
                base = WEB_DIR.resolve()
                target = (base / urllib.parse.unquote(path[len("/static/"):])).resolve()
                if base not in target.parents:
                    return self._json({"error": "Not found"}, 404)
                return self._file(str(target))
            if path == "/api/ping":
                return self._json({"app": "gamehub", "version": VERSION})
            if path.startswith("/art/steam/") or path == "/cover-file":
                if not self._token_ok(q("t")):
                    return self._json({"error": "Forbidden"}, 403)
                if path == "/cover-file":
                    f = hub.library.cover_file(q("id"))
                else:
                    parts = path.split("/")
                    f = hub.library.steam_art_file(parts[3], parts[4]) if len(parts) == 5 else None
                return self._file(f) if f else self._json({"error": "Not found"}, 404)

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
            hub.url = f"http://127.0.0.1:{srv.server_address[1]}/"
            return srv
        except OSError as e:
            last = e
            log.warning("Port %s is busy (%s), trying another", p, e)
    raise SystemExit(f"Couldn't start Game Hub's local server: {last}")


def watchdog(hub: Hub, server: HubServer):
    while True:
        time.sleep(2)
        if hub.should_exit():
            log.info("All windows closed, exiting")
            server.shutdown()
            return


def signal_running_instance(ddir: Path) -> bool:
    """If Game Hub is already running, ask it to open a window instead of starting twice."""
    try:
        info = json.loads((ddir / "instance.json").read_text("utf-8"))
        port, token = int(info["port"]), str(info["token"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        c.request("POST", "/api/show", body=b"{}", headers={
            "Host": f"127.0.0.1:{port}", "X-Hub-Token": token, "Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        return r.status == 200
    except OSError:
        return False


# --------------------------------------------------------------------------
# Self-test (used by the Windows build to check the exe really works)
# --------------------------------------------------------------------------
def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def server_roundtrip() -> dict:
    """Start a demo server on a free port and exercise the API, including the security checks."""
    lib = Library(Store(None, initial=demo_store()), demo=True)
    hub = Hub(lib, auto_exit=False)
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
        _check(req("GET", "/api/status", token=tok)[0] == 200, "status failed")
        _check(req("POST", "/api/launch", {"id": "nope:1"}, tok)[0] == 400, "unknown game not rejected")
        for f in ("app.js", "style.css", "icon.png"):
            _check(req("GET", "/static/" + f)[0] == 200, f"{f} missing")
        _check(req("GET", "/static/../gamehub.py")[0] == 404, "path traversal not blocked")
        _check(req("GET", "/static/%2e%2e/gamehub.py")[0] == 404, "encoded path traversal not blocked")
        return {"port": port, "games": len(data["games"])}
    finally:
        srv.shutdown()
        srv.server_close()


def self_test(out: str | None = None) -> int:
    report = {"app": APP_NAME, "version": VERSION, "platform": sys.platform,
              "python": sys.version.split()[0], "frozen": bool(getattr(sys, "frozen", False)), "checks": {}}

    def check(name, fn):
        try:
            report["checks"][name] = {"ok": True, "result": fn()}
        except Exception as e:
            log.exception("self-test %s failed", name)
            report["checks"][name] = {"ok": False, "error": f"{type(e).__name__}: {e}"}

    def scan():
        t = time.time()
        res = scan_all()
        return {"seconds": round(time.time() - t, 2), "games": len(res["games"]),
                "launchers_found": [k for k, v in res["launchers"].items() if v["installed"]],
                "errors": res["errors"], "sample": [g["name"] for g in res["games"][:15]]}

    check("scan", scan)
    check("processes", lambda: len(running_processes(max_age=0)))
    check("web_files", lambda: sorted(p.name for p in WEB_DIR.iterdir()))
    check("server", server_roundtrip)
    report["ok"] = all(c["ok"] for c in report["checks"].values())
    text = json.dumps(report, indent=2)
    print(text)
    if out:
        Path(out).write_text(text, "utf-8")
    return 0 if report["ok"] else 1


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def _fix_std_streams():
    # A windowed exe has no console: give print() somewhere harmless to go.
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
        else:
            try:
                getattr(sys, name).reconfigure(errors="replace")
            except (AttributeError, ValueError):
                pass


def setup_logging(ddir: Path, verbose: bool = False):
    handlers = [logging.StreamHandler(sys.stderr)]
    try:
        handlers.append(logging.FileHandler(ddir / "gamehub.log", mode="w", encoding="utf-8"))
    except OSError:
        pass
    handlers[0].setLevel(logging.DEBUG if verbose else logging.WARNING)
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(message)s")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gamehub", description=f"{APP_NAME}: one app for all your game launchers.")
    ap.add_argument("--demo", action="store_true", help="show a sample library (nothing is launched)")
    ap.add_argument("--list", action="store_true", help="print the games found and exit")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT, help="local port (default %(default)s)")
    ap.add_argument("--no-window", action="store_true", help="don't open a window, just print the address")
    ap.add_argument("--stay-open", action="store_true", help="keep running after the last window closes")
    ap.add_argument("--self-test", action="store_true", help="check everything works and print a JSON report")
    ap.add_argument("--out", help="with --self-test: also write the report to this file")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    _fix_std_streams()
    ddir = data_dir()
    setup_logging(ddir, args.verbose)

    if args.self_test:
        return self_test(args.out)
    if args.list:
        res = scan_all()
        for g in sorted(res["games"], key=lambda g: (g["launcher"], g["name"].lower())):
            print(f"{LAUNCHERS[g['launcher']]['name']:<16} {g['name']}")
        print(f"\n{len(res['games'])} games.", *(f"\n! {e}" for e in res["errors"]))
        return 0
    if not args.demo and signal_running_instance(ddir):
        return 0

    store = Store(None, initial=demo_store()) if args.demo else Store(ddir / "library.json")
    library = Library(store, demo=args.demo)
    hub = Hub(library, auto_exit=not (args.stay_open or args.no_window))
    server = start_server(hub, args.port)
    instance = ddir / "instance.json"
    if not args.demo:
        instance.write_text(json.dumps({"port": server.server_address[1], "token": hub.token,
                                        "pid": os.getpid()}), "utf-8")
    threading.Thread(target=library.scan, name="scan", daemon=True).start()
    print(f"{APP_NAME} {VERSION} is running at {hub.url}  (Ctrl+C to quit)", flush=True)
    if not args.no_window:
        open_app_window(hub.url)
    if hub.auto_exit:
        threading.Thread(target=watchdog, args=(hub, server), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if not args.demo:
            try:
                if json.loads(instance.read_text("utf-8")).get("pid") == os.getpid():
                    instance.unlink()
            except (OSError, ValueError):
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
