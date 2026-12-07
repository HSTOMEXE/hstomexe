"""Riot Client (VALORANT, League of Legends, ...): found through uninstall entries."""
from __future__ import annotations

import json
import os
import re

from ..common import IS_WIN, first_file, make_game, pick, read_text

KEY = "riot"
INFO = {"name": "Riot Client", "short": "R", "color": "#ff3d57",
        "procs": ["RiotClientServices.exe", "Riot Client.exe", "RiotClientUx.exe"]}


def find_client(ctx) -> str | None:
    cands = []
    try:
        j = json.loads(read_text(os.path.join(ctx.programdata, "Riot Games", "RiotClientInstalls.json")))
        cands += [j.get(k) for k in ("rc_default", "rc_live", "rc_beta") if isinstance(j.get(k), str)]
    except (OSError, ValueError):
        pass
    if IS_WIN:
        cands.append(r"C:\Riot Games\Riot Client\RiotClientServices.exe")
    return first_file(*cands)


def scan(ctx) -> list:
    client = ctx.launcher_exe(KEY)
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
            launch = {"type": "launcher", "target": KEY}
        name = pick(e, "DisplayName") or product.replace("_", " ").title()
        games.append(make_game(KEY, f"{product}.{patch}", name, launch,
                               pick(e, "InstallLocation", default=""),
                               source=f"Apps & features entry \u201c{e['_key']}\u201d"))
    return games


def watch(ctx) -> list:
    return [("uninstall",)]
