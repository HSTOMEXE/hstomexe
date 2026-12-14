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


# ---------------------------------------------------------------------------
# Game info, screenshots and Steam friends for previews (pictures are drawn, nothing is downloaded)
# ---------------------------------------------------------------------------
DEMO_INFO = {
    "steam:1086940": ("Larian Studios", "Larian Studios", "RPG, Strategy, Adventure", "3 Aug, 2023",
                      "Gather a party and set out across a war-torn realm in a deep, choice-driven role-playing game "
                      "where every roll of the dice can change the story."),
    "steam:1245620": ("FromSoftware, Inc.", "BANDAI NAMCO Entertainment", "Action, RPG", "25 Feb, 2022",
                      "Explore a vast open world of crumbling castles and hidden dungeons, and face punishing bosses "
                      "on your own terms."),
    "steam:570": ("Valve", "Valve", "Action, Strategy", "9 Jul, 2013",
                  "Two teams of five pick from over a hundred heroes and battle to destroy the enemy's Ancient."),
    "steam:730": ("Valve", "Valve", "Action, Shooter", "27 Sep, 2023",
                  "Five-versus-five tactical shooting: plant the bomb or defuse it, with a new engine under the "
                  "classic maps."),
    "steam:1091500": ("CD PROJEKT RED", "CD PROJEKT RED", "RPG, Open World", "10 Dec, 2020",
                      "Become a mercenary in a sprawling neon city and chase an implant that holds the key to "
                      "immortality."),
    "steam:1145360": ("Supergiant Games", "Supergiant Games", "Action, Roguelike, Indie", "17 Sep, 2020",
                      "Battle out of the underworld again and again, growing stronger with the help of the gods "
                      "of Olympus."),
    "steam:413150": ("ConcernedApe", "ConcernedApe", "Simulation, RPG, Indie", "26 Feb, 2016",
                     "Inherit an old farm, grow crops, befriend the town and discover the secrets of the valley."),
    "steam:2358720": ("Game Science", "Game Science", "Action, RPG", "20 Aug, 2024",
                      "Journey across myth-inspired landscapes as the Destined One and take on legendary foes."),
    "epic:Fortnite": ("Epic Games", "Epic Games", "Battle Royale, Building", "21 Jul, 2017",
                      "Drop onto an island with 99 others, build fast, and be the last one standing."),
    "riot:valorant.live": ("Riot Games", "Riot Games", "Tactical Shooter", "2 Jun, 2020",
                           "A five-versus-five character-based shooter where precise gunplay meets unique "
                           "agent abilities."),
    "battlenet:prometheus": ("Blizzard Entertainment", "Blizzard Entertainment", "Hero Shooter", "4 Oct, 2022",
                             "Team up in fast five-versus-five battles with a roster of heroes, each with their "
                             "own abilities."),
    "gog:1771589310": ("ZA/UM", "ZA/UM", "RPG, Detective", "15 Oct, 2019",
                       "Wake up as a detective with no memory and talk your way through a murder case in a city "
                       "full of characters."),
}
DEMO_SHOTS = 5

DEMO_FRIENDS = [
    ("76561190000000001", "Nyx", "playing", "steam:1245620", 280),
    ("76561190000000002", "Kairo", "playing", "steam:1245620", 20),
    ("76561190000000003", "Mira", "playing", "steam:730", 200),
    ("76561190000000004", "Vex", "playing", "steam:1086940", 330),
    ("76561190000000005", "Toast", "playing", "Deadlock", 150),
    ("76561190000000006", "Juno", "online", None, 95),
    ("76561190000000007", "Rook", "away", None, 45),
    ("76561190000000008", "Ash", "offline", None, 0),
    ("76561190000000009", "Pip", "offline", None, 260),
]
DEMO_ME = ("76561190000000000", "Player One", 265)


def _hue(text: str) -> int:
    return sum(ord(c) * (i + 3) for i, c in enumerate(text)) % 360


def demo_meta(gid: str, name: str) -> dict:
    dev, pub, genres, release, summary = DEMO_INFO.get(
        gid, ("Demo Studio", "Demo Publishing", "Action, Adventure", "1 Jan, 2024",
              f"A sample entry for {name}, shown in the demo library."))
    return {
        "status": "ok", "appid": None, "name": name, "summary": summary,
        "about": "This is the demo library, so this text was written for the preview. "
                 "On your PC this space shows the game's own description from its Steam store page.\n\n"
                 "Screenshots, genres and the release date come from the same place.",
        "developers": [dev], "publishers": [pub], "genres": [x.strip() for x in genres.split(",")],
        "features": ["Single-player", "Online Co-op", "Full controller support"][: 1 + _hue(gid) % 3],
        "release": release, "coming_soon": False, "metacritic": 80 + _hue(gid) % 17, "rating": "PEGI 16",
        "website": "", "background": "", "fetched": time.time(),
        "shots": [{"thumb": f"demo:{i}", "full": f"demo:{i}"} for i in range(DEMO_SHOTS)],
    }


def demo_shot_svg(gid: str, n: int) -> str:
    """A made-up landscape, so screenshot strips and wallpapers have something to show."""
    h = (_hue(gid) + n * 47) % 360
    sun_x, ridge = 260 + (n * 173) % 1300, 520 + (n * 37) % 160
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">'
        f'<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="hsl({h},55%,22%)"/><stop offset=".6" stop-color="hsl({(h + 30) % 360},60%,48%)"/>'
        f'<stop offset="1" stop-color="hsl({(h + 50) % 360},70%,70%)"/></linearGradient>'
        f'<radialGradient id="g" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff8e0"/>'
        f'<stop offset="1" stop-color="#fff8e0" stop-opacity="0"/></radialGradient></defs>'
        f'<rect width="1920" height="1080" fill="url(#s)"/>'
        f'<circle cx="{sun_x}" cy="{ridge - 140}" r="260" fill="url(#g)" opacity=".55"/>'
        f'<circle cx="{sun_x}" cy="{ridge - 140}" r="70" fill="#fff6dc" opacity=".9"/>'
        f'<path d="M0 {ridge} L260 {ridge - 120} L470 {ridge - 30} L760 {ridge - 210} L1010 {ridge - 60} '
        f'L1290 {ridge - 190} L1560 {ridge - 40} L1920 {ridge - 150} L1920 1080 L0 1080Z" '
        f'fill="hsl({(h + 200) % 360},35%,18%)" opacity=".85"/>'
        f'<path d="M0 {ridge + 170} L340 {ridge + 60} L620 {ridge + 150} L980 {ridge + 40} L1330 {ridge + 170} '
        f'L1660 {ridge + 80} L1920 {ridge + 140} L1920 1080 L0 1080Z" fill="hsl({(h + 210) % 360},40%,9%)"/>'
        f'</svg>')


def demo_avatar_svg(name: str, hue: int) -> str:
    initial = (name[:1] or "?").upper().replace("&", "").replace("<", "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="184" height="184" viewBox="0 0 184 184">'
        f'<defs><linearGradient id="a" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="hsl({hue},75%,62%)"/><stop offset="1" stop-color="hsl({(hue + 50) % 360},70%,34%)"/>'
        f'</linearGradient></defs><rect width="184" height="184" fill="url(#a)"/>'
        f'<circle cx="150" cy="30" r="60" fill="#fff" opacity=".12"/>'
        f'<text x="92" y="122" text-anchor="middle" font-family="Segoe UI, DejaVu Sans, sans-serif" '
        f'font-size="96" font-weight="700" fill="#fff">{initial}</text></svg>')


def demo_friends(library) -> dict:
    names = {g["id"]: library.display_name(g) for g in library.all_games()}
    friends = []
    for sid, name, state, game, hue in DEMO_FRIENDS:
        g = None
        if state == "playing":
            g = {"name": names.get(game, game), "gid": game if game in names else None, "appid": None}
        friends.append({"id": sid, "name": name, "state": state, "game": g, "avatar": f"demo{hue}"})
    sid, name, hue = DEMO_ME
    return {"status": "ok", "friends": friends, "updated": time.time(),
            "me": {"id": sid, "name": name, "state": "online", "game": None, "avatar": f"demo{hue}"},
            "account": {"steamid": sid, "from": "this PC"},
            "playing": sum(1 for f in friends if f["state"] == "playing"),
            "online": sum(1 for f in friends if f["state"] != "offline")}


def demo_avatar(steamid: str) -> str | None:
    for sid, name, _state, _game, hue in DEMO_FRIENDS + [(DEMO_ME[0], DEMO_ME[1], "", None, DEMO_ME[2])]:
        if sid == steamid:
            return demo_avatar_svg(name, hue)
    return None
