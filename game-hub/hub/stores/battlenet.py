"""Battle.net: games are found through their uninstall entries (--uid=product)."""
from __future__ import annotations

import re

from ..common import first_file, join_if, make_game, pick

KEY = "battlenet"
INFO = {"name": "Battle.net", "short": "B", "color": "#00b3ff", "procs": ["Battle.net.exe"]}

# The uninstaller's --uid  ->  the product code for `Battle.net.exe --exec="launch CODE"`.
CODES = {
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


def find_client(ctx) -> str | None:
    bnet = pick(ctx.uninstall_entry("Battle.net"), "InstallLocation")
    return first_file(join_if(bnet, "Battle.net.exe"), join_if(ctx.pf86, "Battle.net", "Battle.net.exe"),
                      join_if(ctx.pf, "Battle.net", "Battle.net.exe"),
                      join_if(ctx.pf86, "Battle.net", "Battle.net Launcher.exe"))


def scan(ctx) -> list:
    client = ctx.launcher_exe(KEY)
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
        code = CODES.get(uid)
        if client and code:
            launch = {"type": "exe", "target": client, "args": f'--exec="launch {code}"'}
        else:
            launch = {"type": "launcher", "target": KEY}
        games.append(make_game(KEY, uid, pick(e, "DisplayName") or uid, launch,
                               pick(e, "InstallLocation", default=""),
                               source=f"Apps & features entry “{e['_key']}”"))
    return games


def watch(ctx) -> list:
    return [("uninstall",)]
