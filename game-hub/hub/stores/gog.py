"""GOG: every GOG game (with or without Galaxy) registers itself in the registry."""
from __future__ import annotations

import os

from ..common import first_file, join_if, make_game, pick

KEY = "gog"
INFO = {"name": "GOG Galaxy", "short": "G", "color": "#b26bff", "procs": ["GalaxyClient.exe"]}
GAMES_KEY = r"SOFTWARE\WOW6432Node\GOG.com\Games"


def find_client(ctx) -> str | None:
    gog = ctx.reg.value("HKLM", r"SOFTWARE\WOW6432Node\GOG.com\GalaxyClient\paths", "client")
    return first_file(join_if(gog, "GalaxyClient.exe"), join_if(ctx.pf86, "GOG Galaxy", "GalaxyClient.exe"))


def scan(ctx) -> list:
    galaxy = ctx.launcher_exe(KEY)
    games = []
    for key in ctx.reg.subkeys("HKLM", GAMES_KEY):
        v = ctx.reg.values("HKLM", GAMES_KEY + "\\" + key)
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
        g = make_game(KEY, gid, name, launch, path, source=f"Registry: HKLM\\{GAMES_KEY}\\{key}")
        if galaxy and exe and os.path.isfile(exe):
            # GOG games are DRM-free: they can also start without waiting for Galaxy.
            g["direct"] = {"type": "exe", "target": exe, "args": pick(v, "launchParam", default=""),
                           "cwd": pick(v, "workingDir", default=path)}
        games.append(g)
    return games


def watch(ctx) -> list:
    return [("reg", "HKLM", GAMES_KEY)]
