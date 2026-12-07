"""One adapter per launcher.

Each adapter module has:
    KEY            short id, e.g. "steam"
    INFO           name, short label, color, process names, and how to open/close it
    find_client()  the launcher's own program file, if installed
    scan()         the games it has installed (see common.make_game)
    watch()        what to check for changes, so Game Hub only rescans what changed
and optionally installed() when "is the launcher installed" isn't just "is its exe there".
"""
from . import amazon, battlenet, ea, epic, gog, riot, rockstar, steam, ubisoft, xbox

# Order matters for duplicates: a game installed through Steam or Epic that also
# registers with Ubisoft/EA keeps its Steam/Epic entry.
ADAPTERS = [steam, epic, gog, ubisoft, ea, battlenet, riot, rockstar, amazon, xbox]
BY_KEY = {a.KEY: a for a in ADAPTERS}

CUSTOM = {"name": "My Games", "short": "★", "color": "#a0a7b4", "procs": []}
LAUNCHERS = {**{a.KEY: a.INFO for a in ADAPTERS}, "custom": CUSTOM}
