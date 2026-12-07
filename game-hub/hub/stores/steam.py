"""Steam: every library folder from libraryfolders.vdf, one appmanifest per game."""
from __future__ import annotations

import glob
import os
import re
import shutil
from pathlib import Path

from ..common import IS_MAC, IS_WIN, first_file, join_if, make_game, norm_path, read_text

KEY = "steam"
INFO = {"name": "Steam", "short": "S", "color": "#66c0f4", "procs": ["steam.exe"],
        "uri": "steam://open/games",
        "close_args": "-shutdown"}   # lets Steam sync your saves and exit cleanly

# Steam "apps" that are tools, not games.
TOOL_IDS = {228980, 1070560, 1391110, 1628350, 1493710, 1420170, 1580130,
            1887720, 2180100, 2348590, 2805730, 3658110, 1826330, 1161040}
TOOL_NAME = re.compile(
    r"^(proton\b|steam linux runtime|steamworks (common|shared)|.*\bredistributables?\b)", re.I)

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


def find_root(ctx) -> str | None:
    cands = []
    if IS_WIN:
        cands += [ctx.reg.value("HKCU", r"Software\Valve\Steam", "SteamPath"),
                  ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                  join_if(ctx.pf86, "Steam")]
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


def find_client(ctx) -> str | None:
    sr = ctx.steam_root
    return first_file(ctx.reg.value("HKCU", r"Software\Valve\Steam", "SteamExe"),
                      join_if(sr, "steam.exe"), (not IS_WIN and sr and shutil.which("steam")))


def installed(ctx, exe) -> bool:
    return bool(ctx.steam_root or exe)


def libraries(root: str) -> list:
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


def scan(ctx) -> list:
    if not ctx.steam_root:
        return []
    games = []
    for lib in libraries(ctx.steam_root):
        apps = os.path.join(lib, "steamapps")
        for acf in sorted(glob.glob(os.path.join(glob.escape(apps), "appmanifest_*.acf"))):
            try:
                st = parse_vdf(read_text(acf)).get("appstate") or {}
            except OSError:
                continue
            appid, name = str(st.get("appid", "")).strip(), st.get("name") or ""
            if not appid.isdigit() or not name:
                continue
            if int(appid) in TOOL_IDS or TOOL_NAME.match(name):
                continue
            try:
                flags = int(st.get("stateflags") or 4)
            except ValueError:
                flags = 4
            if not flags & 4:  # still downloading for the first time
                continue
            install_dir = os.path.join(apps, "common", st.get("installdir") or "")
            games.append(make_game(KEY, appid, name, {"type": "uri", "target": f"steam://rungameid/{appid}"},
                                   install_dir, steam_appid=int(appid), source=f"Steam app manifest: {acf}"))
    return games


def watch(ctx) -> list:
    if not ctx.steam_root:
        return []
    specs = [("file", os.path.join(ctx.steam_root, "steamapps", "libraryfolders.vdf"))]
    for lib in libraries(ctx.steam_root):
        specs.append(("glob", os.path.join(lib, "steamapps"), "appmanifest_*.acf"))
    return specs


def art_file(steam_root: str | None, appid, names: list) -> str | None:
    """Artwork Steam already downloaded for its own library view."""
    if not steam_root or not str(appid).isdigit():
        return None
    cache = os.path.join(steam_root, "appcache", "librarycache")
    appid = str(appid)
    cands = []
    for n in names:
        cands += [os.path.join(cache, f"{appid}_{n}"), os.path.join(cache, appid, n)]
        cands += glob.glob(os.path.join(glob.escape(cache), appid, "*", n))
    return first_file(*cands)
