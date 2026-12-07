"""Ubisoft Connect: installed games are listed in the registry by Ubisoft's game id."""
from __future__ import annotations

import os

from ..common import first_file, join_if, make_game, pick

KEY = "ubisoft"
INFO = {"name": "Ubisoft Connect", "short": "U", "color": "#3d7bff",
        "procs": ["UbisoftConnect.exe", "upc.exe"], "uri": "uplay://"}
INSTALLS_KEY = r"SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"


def find_client(ctx) -> str | None:
    ubi = ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\Ubisoft\Launcher", "InstallDir")
    return first_file(join_if(ubi, "UbisoftConnect.exe"), join_if(ubi, "upc.exe"),
                      join_if(ctx.pf86, "Ubisoft", "Ubisoft Game Launcher", "UbisoftConnect.exe"),
                      join_if(ctx.pf86, "Ubisoft", "Ubisoft Game Launcher", "upc.exe"))


def scan(ctx) -> list:
    games = []
    for uid in ctx.reg.subkeys("HKLM", INSTALLS_KEY):
        d = ctx.reg.value("HKLM", INSTALLS_KEY + "\\" + uid, "InstallDir")
        if not d or not os.path.isdir(d):
            continue
        name = (pick(ctx.uninstall_entry(f"Uplay Install {uid}"), "DisplayName")
                or os.path.basename(os.path.normpath(d)))
        games.append(make_game(KEY, uid, name, {"type": "uri", "target": f"uplay://launch/{uid}/0"}, d,
                               source=f"Registry: HKLM\\{INSTALLS_KEY}\\{uid}"))
    return games


def watch(ctx) -> list:
    return [("reg", "HKLM", INSTALLS_KEY)]
