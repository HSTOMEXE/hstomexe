"""Rockstar Games Launcher: found through uninstall entries (-uninstall=title)."""
from __future__ import annotations

import os
import re

from ..common import first_file, join_if, make_game, pick

KEY = "rockstar"
INFO = {"name": "Rockstar Games", "short": "R★", "color": "#fcaf17",
        "procs": ["RockstarService.exe", "SocialClubHelper.exe", "LauncherPatcher.exe"],
        # Rockstar's window is a generic "Launcher.exe": only close the one with this title.
        "window_title": ("Launcher.exe", "Rockstar Games Launcher")}


def find_client(ctx) -> str | None:
    rs = ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Rockstar Games\Launcher", "InstallFolder")
    return first_file(join_if(rs, "Launcher.exe"), join_if(ctx.pf, "Rockstar Games", "Launcher", "Launcher.exe"))


def scan(ctx) -> list:
    launcher = ctx.launcher_exe(KEY)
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
            launch = {"type": "launcher", "target": KEY}
        games.append(make_game(KEY, m.group(1).lower(), pick(e, "DisplayName") or m.group(1), launch, loc,
                               source=f"Apps & features entry “{e['_key']}”"))
    return games


def watch(ctx) -> list:
    return [("uninstall",)]
