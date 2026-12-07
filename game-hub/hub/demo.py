"""A sample library for previews and tests (--demo). Nothing is launched."""
from __future__ import annotations

import time

from .common import make_game
from .stores import LAUNCHERS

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
    games = []
    for launcher, gid, name in DEMO_GAMES:
        target = f"steam://rungameid/{gid}" if launcher == "steam" else f"demo://{launcher}/{gid}"
        g = make_game(launcher, gid, name, {"type": "uri", "target": target},
                      install_dir=f"C:\\Games\\{name}", steam_appid=int(gid) if launcher == "steam" else None,
                      source="Demo library")
        if launcher == "gog":
            g["direct"] = {"type": "exe", "target": f"C:\\Games\\{name}\\game.exe", "args": ""}
        games.append(g)
    launchers = {k: {"exe": None, "installed": k != "amazon"} for k in LAUNCHERS if k != "custom"}
    return {"games": games, "launchers": launchers, "errors": [], "steam_root": None}


def _history(now, sessions):
    out = []
    for hours_ago, minutes in sessions:
        start = now - hours_ago * 3600
        out.append({"start": int(start), "end": int(start + minutes * 60), "seconds": minutes * 60})
    return out


def demo_store() -> dict:
    now, h = time.time(), 3600
    stats = {
        "steam:1086940": {"last": now - 2 * h, "count": 41, "playtime": 312 * h, "sessions": 41,
                          "history": _history(now, [(2.5, 95), (26, 140), (50, 61), (75, 210)])},
        "riot:valorant.live": {"last": now - 20 * h, "count": 120, "playtime": 188 * h, "sessions": 120,
                               "history": _history(now, [(20.6, 38), (44, 52), (68, 75)])},
        "battlenet:prometheus": {"last": now - 53 * h, "count": 33, "playtime": 74 * h, "sessions": 33,
                                 "history": _history(now, [(53.8, 47), (99, 88)])},
        "steam:1145360": {"last": now - 120 * h, "count": 12, "playtime": 41 * h, "sessions": 12,
                          "history": _history(now, [(121, 44)])},
        "epic:Fortnite": {"last": now - 220 * h, "count": 57, "playtime": 96 * h, "sessions": 57,
                          "history": _history(now, [(221, 63)])},
        "steam:730": {"last": now - 300 * h, "count": 230, "playtime": 640 * h, "sessions": 230,
                      "history": _history(now, [(301, 55)])},
    }
    return {
        "favorites": ["steam:1086940", "riot:valorant.live", "battlenet:prometheus", "steam:1145360"],
        "stats": stats,
        "custom": [{"id": "custom:minecraft", "name": "Minecraft Launcher",
                    "target": r"C:\XboxGames\Minecraft Launcher\Content\Minecraft.exe", "args": ""}],
        "overrides": {
            "steam:730": {"profiles": [
                {"id": "p1a2b3c", "name": "Competitive (max FPS)", "launch": "", "args": "-high -novid -fullscreen"},
                {"id": "p4d5e6f", "name": "Windowed", "launch": "", "args": "-windowed -w 1600 -h 900"}]},
            "steam:1086940": {"before": "start \"\" \"C:\\Tools\\HDR On.bat\""},
        },
    }


def start_demo_session(tracker):
    """Show one game as 'playing' in previews."""
    tracker.simulate("steam:1245620", 3600, started_ago=42 * 60)
