"""Epic Games: the launcher keeps one .item manifest (JSON) per installed app."""
from __future__ import annotations

import glob
import json
import os
import urllib.parse
from pathlib import Path

from ..common import IS_MAC, first_file, join_if, make_game, read_text

KEY = "epic"
INFO = {"name": "Epic Games", "short": "E", "color": "#d6d6d6",
        "procs": ["EpicGamesLauncher.exe"], "uri": "com.epicgames.launcher://store"}


def find_client(ctx) -> str | None:
    pf, pf86 = ctx.pf, ctx.pf86
    return first_file(
        join_if(pf86, "Epic Games", "Launcher", "Portal", "Binaries", "Win64", "EpicGamesLauncher.exe"),
        join_if(pf86, "Epic Games", "Launcher", "Portal", "Binaries", "Win32", "EpicGamesLauncher.exe"),
        join_if(pf, "Epic Games", "Launcher", "Portal", "Binaries", "Win64", "EpicGamesLauncher.exe"))


def manifest_dir(ctx) -> str | None:
    cands = []
    p = ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Epic Games\EpicGamesLauncher", "AppDataPath")
    if p:
        cands.append(os.path.join(p, "Manifests"))
    if ctx.programdata:
        cands.append(os.path.join(ctx.programdata, "Epic", "EpicGamesLauncher", "Data", "Manifests"))
    if IS_MAC:
        cands.append(str(Path.home() / "Library" / "Application Support" / "Epic" / "EpicGamesLauncher"
                         / "Data" / "Manifests"))
    return next((c for c in cands if os.path.isdir(c)), None)


def scan(ctx) -> list:
    d = manifest_dir(ctx)
    if not d:
        return []
    q = urllib.parse.quote
    games = []
    for f in sorted(glob.glob(os.path.join(glob.escape(d), "*.item"))):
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
        games.append(make_game(KEY, app, j.get("DisplayName") or app,
                               {"type": "uri", "target": target + "?action=launch&silent=true"}, loc,
                               source=f"Epic manifest: {f}"))
    return games


def watch(ctx) -> list:
    d = manifest_dir(ctx)
    return [("glob", d, "*.item")] if d else []
