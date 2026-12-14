"""Tests for Game Hub 3: game info and screenshots from the Steam store, wallpapers, and Steam friends.
Run from the game-hub folder:
    python -m unittest discover tests
"""
import json
import sys
import traceback
import unittest
import urllib.error
import urllib.parse
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hub import art as artmod  # noqa: E402
from hub import friends as fr  # noqa: E402
from hub.common import HubError  # noqa: E402
from hub.data import Settings  # noqa: E402
from hub.demo import demo_friends, demo_store  # noqa: E402
from hub.meta import KEEP, RETRY_MISSING, Meta, html_text, image_url_ok, parse_appdetails  # noqa: E402

from test_gamehub import write  # noqa: E402
from test_v2 import JPG, Base, FakeClock, steam_manifest  # noqa: E402

SHOT0 = "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/1086940/ss_0.1920x1080.jpg"
SHOT1 = "https://cdn.akamai.steamstatic.com/steam/apps/1086940/ss_2.1920x1080.jpg"
BG3 = {"success": True, "data": {
    "name": "Baldur's Gate 3",
    "short_description": "Gather your party &amp; return to the Forgotten Realms.",
    "about_the_game": "<h2>A story</h2><p>First paragraph.<br>Second line.</p>"
                      "<ul><li>Point one</li><li>Point two</li></ul><script>alert(1)</script>",
    "developers": ["Larian Studios"], "publishers": ["Larian Studios", "Larian Studios"],
    "genres": [{"id": "3", "description": "RPG"}, {"id": "2", "description": "Strategy"}],
    "categories": [{"id": 2, "description": "Single-player"}, {"id": 38, "description": "Online Co-op"},
                   {"id": 22, "description": "Steam Achievements"}],
    "release_date": {"coming_soon": False, "date": "3 Aug, 2023"},
    "metacritic": {"score": 96, "url": "https://www.metacritic.com/game/pc/baldurs-gate-3"},
    "ratings": {"pegi": {"rating": "18"}},
    "website": "https://baldursgate3.game",
    "screenshots": [
        {"id": 0, "path_thumbnail": SHOT0.replace("1920x1080", "600x338"), "path_full": SHOT0},
        {"id": 1, "path_thumbnail": "https://evil.example.com/1.jpg", "path_full": "https://evil.example.com/1.jpg"},
        {"id": 2, "path_thumbnail": SHOT1.replace("1920x1080", "600x338"), "path_full": SHOT1},
    ],
    "background_raw": "https://store.akamai.steamstatic.com/images/storepagebackground/app/1086940.jpg",
}}
HADES = {"success": True, "data": {"name": "Hades", "short_description": "Defy the god of the dead.",
                                   "developers": ["Supergiant Games"], "screenshots": []}}


class FakeWeb:
    """Answers Game Hub's web requests in tests: the Steam store, store search and pictures."""

    def __init__(self):
        self.calls = []
        self.appdetails = {"1086940": BG3, "1145360": HADES}
        self.search = {"hades": [{"id": 1145360, "name": "Hades", "type": "app"}]}
        self.down = False

    def __call__(self, url, headers=None):
        self.calls.append(url)
        if self.down:
            raise OSError("no network")
        u = urllib.parse.urlsplit(url)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/api/appdetails":
            appid = q["appids"][0]
            return json.dumps({appid: self.appdetails.get(appid, {"success": False})}).encode()
        if u.path == "/api/storesearch/":
            return json.dumps({"items": self.search.get(q["term"][0].lower(), [])}).encode()
        if (u.hostname or "").endswith(".steamstatic.com"):
            return JPG
        raise artmod.NotFound()

    def count(self, part):
        return sum(1 for c in self.calls if part in c)


class GameInfoParsingTest(unittest.TestCase):
    def test_store_answer_becomes_what_the_game_page_shows(self):
        info = parse_appdetails(BG3, 1086940)
        self.assertEqual(info["status"], "ok")
        self.assertEqual(info["name"], "Baldur's Gate 3")
        self.assertEqual(info["summary"], "Gather your party & return to the Forgotten Realms.")
        self.assertEqual(info["about"], "A story\n\nFirst paragraph.\nSecond line.\n\n• Point one\n• Point two")
        self.assertEqual(info["developers"], ["Larian Studios"])
        self.assertEqual(info["publishers"], ["Larian Studios"])         # no repeats
        self.assertEqual(info["genres"], ["RPG", "Strategy"])
        self.assertEqual(info["features"], ["Single-player", "Online Co-op"])
        self.assertEqual((info["release"], info["coming_soon"]), ("3 Aug, 2023", False))
        self.assertEqual((info["metacritic"], info["rating"]), (96, "PEGI 18"))
        self.assertEqual(info["website"], "https://baldursgate3.game")
        self.assertEqual([s["full"] for s in info["shots"]], [SHOT0, SHOT1])   # the stranger's server is left out
        self.assertTrue(info["background"].startswith("https://store.akamai.steamstatic.com/"))

    def test_unknown_or_odd_answers(self):
        self.assertEqual(parse_appdetails({"success": False}, 5)["status"], "none")
        self.assertEqual(parse_appdetails(None, 5)["status"], "none")
        odd = parse_appdetails({"success": True, "data": {"website": "javascript:alert(1)", "required_age": "16",
                                                          "metacritic": {"score": "x"}, "genres": "RPG"}}, 5)
        self.assertEqual((odd["website"], odd["rating"], odd["metacritic"]), ("", "16+", None))

    def test_long_descriptions_end_at_a_sentence(self):
        text = html_text("<p>" + "This is a sentence. " * 300 + "</p>", limit=500)
        self.assertLessEqual(len(text), 500)
        self.assertTrue(text.endswith("sentence."))

    def test_only_steam_pictures(self):
        self.assertTrue(image_url_ok(SHOT0))
        for bad in ("http://cdn.akamai.steamstatic.com/a.jpg", "https://steamstatic.com.evil.com/a.jpg",
                    "https://evilsteamstatic.com/a.jpg", "file:///C:/a.jpg", "", None):
            self.assertFalse(image_url_ok(bad), bad)


class GameInfoTest(Base):
    def make(self, web=None, settings=None):
        web = web or FakeWeb()
        root = self.tmp / "Steam"
        steam_manifest(root, 1086940, "Baldur's Gate 3")
        steam_manifest(root, 570, "Dota 2")
        lib = self.library(fetch=web, settings=settings)
        lib.make_context = lambda: self.ctx(steam_root=str(root))
        lib.scan()
        return lib, web

    def test_game_info_is_kept_and_asked_again_after_a_month(self):
        lib, web = self.make()
        info = lib.game_meta("steam:1086940")
        self.assertEqual((info["status"], info["developers"], info["shots"]), ("ok", ["Larian Studios"], 2))
        self.assertEqual(info["wallpaper"], "default")
        self.assertNotIn("fetched", info)
        lib.game_meta("steam:1086940")
        self.assertEqual(web.count("appdetails"), 1)                        # the second look comes from disk
        again = Meta(lib.art.dir, lib.art, lib.settings)                     # ...even after a restart
        self.assertEqual(again.data["1086940"]["name"], "Baldur's Gate 3")
        lib.meta.data["1086940"]["fetched"] -= KEEP + 1
        lib.game_meta("steam:1086940")
        self.assertEqual(web.count("appdetails"), 2)

    def test_a_game_the_store_doesnt_know_is_asked_again_in_a_week(self):
        lib, web = self.make()
        self.assertEqual(lib.game_meta("steam:570")["status"], "none")
        self.assertEqual(lib.game_meta("steam:570")["status"], "none")
        self.assertEqual(web.count("appdetails"), 1)
        lib.meta.data["570"]["fetched"] -= RETRY_MISSING + 1
        lib.game_meta("steam:570")
        self.assertEqual(web.count("appdetails"), 2)

    def test_offline_keeps_what_was_known(self):
        lib, web = self.make()
        lib.game_meta("steam:1086940")
        web.down = True
        lib.meta.data["1086940"]["fetched"] -= KEEP + 1
        self.assertEqual(lib.game_meta("steam:1086940")["status"], "ok")    # the month-old answer
        self.assertEqual(lib.game_meta("steam:570")["status"], "offline")   # never heard of: try again later

    def test_games_from_other_launchers_are_matched_by_name(self):
        lib, web = self.make()
        info = lib.meta.get({"id": "epic:x", "steam_appid": None}, "Hades")
        self.assertEqual((info["status"], info["appid"], info["developers"]), ("ok", 1145360, ["Supergiant Games"]))
        self.assertEqual(lib.meta.get({"id": "epic:y"}, "A Game Nobody Sells")["status"], "none")

    def test_turned_off_in_settings(self):
        settings = Settings(None)
        settings.update({"game_info": False})
        lib, web = self.make(settings=settings)
        self.assertEqual(lib.game_meta("steam:1086940")["status"], "off")
        self.assertEqual(web.calls, [])

    def test_screenshots_are_downloaded_only_from_the_list(self):
        lib, web = self.make()
        lib.game_meta("steam:1086940")
        path = lib.shot_file("steam:1086940", 0, "thumb")
        self.assertEqual(Path(path).read_bytes(), JPG)
        self.assertIn(SHOT0.replace("1920x1080", "600x338"), web.calls)
        for args in (("steam:1086940", 2, "thumb"), ("steam:1086940", 0, "huge"), ("steam:1086940", "x", "full"),
                     ("steam:999", 0, "thumb"), ("steam:1086940", -1, "full")):
            self.assertIsNone(lib.shot_file(*args), args)

    def test_wallpaper_from_a_screenshot(self):
        lib, web = self.make()
        gid = "steam:1086940"
        lib.game_meta(gid)
        lib.set_wallpaper(gid, 1)
        self.assertEqual(lib.override(gid)["hero"], SHOT1)
        self.assertEqual(lib.game_meta(gid)["wallpaper"], "shot:1")
        for bad in (2, 7, 99, -1, "x"):
            with self.assertRaises(HubError):
                lib.set_wallpaper(gid, bad)
        self.assertEqual(lib.override(gid)["hero"], SHOT1)                   # a bad choice changes nothing
        lib.edit(gid, hero="https://example.com/my-wallpaper.jpg")
        self.assertEqual(lib.game_meta(gid)["wallpaper"], "custom")
        lib.set_wallpaper(gid, "default")
        self.assertNotIn("hero", lib.override(gid))
        self.assertEqual(lib.game_meta(gid)["wallpaper"], "default")

    def test_store_page(self):
        lib, web = self.make()
        with mock.patch("hub.library.open_uri") as opened:
            lib.store_page("steam:1086940")
        opened.assert_called_once_with("steam://store/1086940")
        exe = write(self.tmp / "Games" / "homebrew.exe", "x")
        mine = lib.add_custom("Homebrew Thing", exe)
        with self.assertRaises(HubError):                                    # not sold on Steam
            lib.store_page(mine["id"])

    def test_demo_wallpapers(self):
        lib = self.library(demo=True)
        lib.store.data.update(demo_store())
        lib.scan()
        gid = lib.games[0]["id"]
        self.assertEqual(lib.game_meta(gid)["shots"], 5)
        lib.set_wallpaper(gid, 3)
        self.assertEqual(lib.game_meta(gid)["wallpaper"], "shot:3")
        self.assertIn("<svg", lib.demo_svg(gid, "hero"))
        lib.settings.update({"game_info": False})                           # the switch works in the demo too
        self.assertEqual(lib.game_meta(gid)["status"], "off")


ME = "76561198000000002"
KEY = "0123456789ABCDEF0123456789abcdef"
KEY2 = "fedcba9876543210FEDCBA9876543210"
LOGINUSERS = '''"users"
{
\t"76561198000000001"
\t{
\t\t"AccountName"\t\t"oldlogin"
\t\t"PersonaName"\t\t"Old Account"
\t\t"MostRecent"\t\t"0"
\t\t"Timestamp"\t\t"1700000000"
\t}
\t"76561198000000002"
\t{
\t\t"AccountName"\t\t"secretlogin"
\t\t"PersonaName"\t\t"Player"
\t\t"MostRecent"\t\t"1"
\t\t"Timestamp"\t\t"1600000000"
\t}
}
'''


def player(n, name, state=1, game=None, appid=None, avatar="https://avatars.steamstatic.com/{h}_full.jpg"):
    sid = f"7656119800000{n:04d}"
    p = {"steamid": sid, "personaname": name, "personastate": state, "avatarhash": f"hash{n}",
         "avatarfull": avatar.format(h=f"hash{n}")}
    if game:
        p["gameextrainfo"] = game
    if appid:
        p["gameid"] = appid
    return p


PLAYERS = [
    player(2, "Player"),
    player(11, "Zed", game="Counter-Strike 2", appid="730"),
    player(12, "amy", game="Deadlock", appid="1422450"),
    player(13, "Bob", game="Dota 2", appid="12345678901234567890"),      # a shortcut: matched by name
    player(14, "Cy", state=3),
    player(15, "Dee", state=0),
    player(16, "Eve", state=2, avatar="https://evil.example.com/{h}.jpg"),
    player(17, "Fay", state=4),
]
FRIEND_IDS = [p["steamid"] for p in PLAYERS[1:]] + ["76561198000009999"]   # the last one has no summary


class FakeSteamApi:
    def __init__(self):
        self.calls = []
        self.fail = {}
        self.keys = set()

    def __call__(self, url):
        u = urllib.parse.urlsplit(url)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        method = u.path.strip("/").split("/")[1]
        self.calls.append(method)
        self.keys.add(q.get("key"))
        if method in self.fail:
            raise self.fail[method]
        if method == "GetFriendList":
            return {"friendslist": {"friends": [{"steamid": s, "relationship": "friend"} for s in FRIEND_IDS]}}
        if method == "GetPlayerSummaries":
            ids = q["steamids"].split(",")
            return {"response": {"players": [p for p in PLAYERS if p["steamid"] in ids]}}
        if method == "ResolveVanityURL":
            ok = q["vanityurl"].lower() == "someone"
            return {"response": {"success": 1, "steamid": ME} if ok else {"success": 42}}
        raise AssertionError(method)


class FriendsParsingTest(unittest.TestCase):
    def test_what_people_type_as_their_steam_account(self):
        self.assertEqual(fr.parse_account(ME), ("id", ME))
        self.assertEqual(fr.parse_account(f" https://steamcommunity.com/profiles/{ME}/ "), ("id", ME))
        self.assertEqual(fr.parse_account("steamcommunity.com/id/Some_Name/"), ("vanity", "Some_Name"))
        self.assertEqual(fr.parse_account("Some_Name"), ("vanity", "Some_Name"))
        for bad in ("", None, "has spaces", "https://example.com/id/x?y", "a"):
            self.assertIsNone(fr.parse_account(bad), bad)

    def test_profile_pictures_only_from_steam(self):
        self.assertTrue(fr.avatar_url_ok("https://avatars.steamstatic.com/abc_full.jpg"))
        self.assertTrue(fr.avatar_url_ok("https://avatars.akamai.steamstatic.com/abc_full.jpg"))
        for bad in ("http://avatars.steamstatic.com/a.jpg", "https://avatars.steamstatic.com.evil.com/a.jpg",
                    "https://evil.example.com/a.jpg", "", None):
            self.assertFalse(fr.avatar_url_ok(bad), bad)

    def test_the_key_never_shows_up_in_errors(self):
        url = f"{fr.API}/ISteamUser/GetFriendList/v1/?key={KEY}&steamid={ME}"
        err = urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(fr.ApiError) as cm:
                fr.api_get(url)
        e = cm.exception
        self.assertEqual(e.code, 403)
        self.assertNotIn(KEY, "".join(traceback.format_exception(type(e), e, e.__traceback__)))


class FriendsTest(Base):
    def setUp(self):
        super().setUp()
        root = self.tmp / "Steam"
        steam_manifest(root, 730, "Counter-Strike 2")
        steam_manifest(root, 570, "Dota 2")
        write(root / "config" / "loginusers.vdf", LOGINUSERS)
        self.settings = Settings(None)
        self.settings.update({"steam_key": KEY})
        self.lib = self.library(settings=self.settings)
        self.lib.make_context = lambda: self.ctx(steam_root=str(root))
        self.lib.scan()
        self.api = FakeSteamApi()
        self.clock = FakeClock()
        self.friends = fr.Friends(self.settings, self.lib, fetch=self.api, clock=self.clock)

    def test_friends_and_what_theyre_playing(self):
        snap = self.friends.snapshot()
        self.assertEqual(snap["status"], "ok")
        self.assertEqual(self.api.keys, {KEY})
        self.assertEqual([f["name"] for f in snap["friends"]], ["amy", "Bob", "Zed", "Eve", "Cy", "Fay", "Dee"])
        by = {f["name"]: f for f in snap["friends"]}
        self.assertEqual(by["Zed"]["game"], {"name": "Counter-Strike 2", "gid": "steam:730", "appid": 730})
        self.assertEqual(by["amy"]["game"], {"name": "Deadlock", "gid": None, "appid": 1422450})
        self.assertEqual(by["Bob"]["game"]["gid"], "steam:570")
        self.assertIsNone(by["Bob"]["game"]["appid"])
        self.assertEqual([by[n]["state"] for n in ("Cy", "Dee", "Eve", "Fay")], ["away", "offline", "busy", "away"])
        self.assertEqual((by["Zed"]["avatar"], by["Eve"]["avatar"]), ("hash11", ""))
        self.assertEqual((snap["playing"], snap["online"]), (3, 6))
        self.assertEqual(snap["me"]["name"], "Player")
        self.assertEqual(snap["account"], {"steamid": ME, "from": "this PC"})
        self.assertEqual(self.friends.avatar_url(by["Zed"]["id"]), "https://avatars.steamstatic.com/hash11_full.jpg")
        self.assertIsNone(self.friends.avatar_url(by["Eve"]["id"]))          # not a Steam server
        self.assertIsNone(self.friends.avatar_url("76561198000009999"))
        text = json.dumps(snap)
        self.assertNotIn(KEY, text)
        self.assertNotIn("secretlogin", text)

    def test_signed_in_account_and_no_login_names(self):
        accounts = fr.local_accounts(self.lib.steam_root)
        self.assertEqual([a["steamid"] for a in accounts], [ME, "76561198000000001"])   # the most recent first
        out = json.dumps(self.friends.public_accounts())
        self.assertIn("Player", out)
        self.assertNotIn("secretlogin", out)
        self.assertNotIn("oldlogin", out)
        self.assertEqual(fr.local_accounts(None), [])
        self.assertEqual(fr.local_accounts(str(self.tmp / "nowhere")), [])

    def test_steam_is_asked_now_and_then(self):
        self.friends.snapshot()
        self.assertEqual(self.api.calls, ["GetFriendList", "GetPlayerSummaries"])
        self.friends.snapshot()
        self.assertEqual(len(self.api.calls), 2)                              # straight after: no new questions
        self.clock.t += fr.STATUS_EVERY + 1
        self.friends.snapshot()
        self.assertEqual(self.api.calls[2:], ["GetPlayerSummaries"])          # who's playing: every minute
        self.clock.t += fr.LIST_EVERY
        self.friends.snapshot()
        self.assertEqual(self.api.calls[3:], ["GetFriendList", "GetPlayerSummaries"])   # the list: every 10
        self.friends.snapshot(force=True)
        self.assertEqual(self.api.calls[5:], ["GetFriendList", "GetPlayerSummaries"])
        self.settings.update({"steam_key": KEY2})
        self.friends.snapshot()
        self.assertEqual(self.api.calls[7:], ["GetFriendList", "GetPlayerSummaries"])   # a new key: ask again
        self.assertEqual(self.api.keys, {KEY, KEY2})

    def test_many_friends_are_asked_about_in_batches(self):
        many = [f"765611980{n:08d}" for n in range(1, 251)]
        with mock.patch.object(sys.modules[__name__], "FRIEND_IDS", many):
            self.friends.snapshot()
        self.assertEqual(self.api.calls, ["GetFriendList"] + ["GetPlayerSummaries"] * 3)

    def test_private_list_bad_key_busy_and_offline(self):
        self.api.fail["GetFriendList"] = fr.ApiError(401)
        snap = self.friends.snapshot()
        self.assertEqual((snap["status"], snap["friends"]), ("private", []))
        self.assertEqual(snap["me"]["name"], "Player")                       # you still show up
        for code, status in ((403, "bad_key"), (429, "busy"), (500, "error")):
            self.api.fail["GetFriendList"] = fr.ApiError(code)
            self.assertEqual(self.friends.snapshot(force=True)["status"], status)
        self.api.fail["GetFriendList"] = OSError(f"failed to fetch {fr.API}/?key={KEY}")
        with self.assertLogs("gamehub", "INFO") as logs:
            self.assertEqual(self.friends.snapshot(force=True)["status"], "offline")
        self.assertNotIn(KEY, "\n".join(logs.output))
        calls = len(self.api.calls)
        self.friends.snapshot(force=True)
        self.assertEqual(len(self.api.calls), calls)                         # offline: wait a minute
        del self.api.fail["GetFriendList"]
        self.clock.t += fr.OFFLINE_PAUSE + 1
        snap = self.friends.snapshot()
        self.assertEqual((snap["status"], len(snap["friends"])), ("ok", 7))   # the list is asked for again

    def test_off_and_no_key(self):
        self.settings.update({"friends": False})
        self.assertEqual(self.friends.snapshot()["status"], "off")
        self.settings.update({"friends": True, "steam_key": ""})
        snap = self.friends.snapshot()
        self.assertEqual(snap["status"], "no_key")
        self.assertEqual(snap["accounts"][0], {"steamid": ME, "name": "Player"})
        self.assertEqual(self.api.calls, [])

    def test_typed_profile_link_or_custom_url(self):
        self.settings.update({"steam_id": "https://steamcommunity.com/id/someone/"})
        snap = self.friends.snapshot()
        self.assertEqual(snap["account"], {"steamid": ME, "from": "typed"})
        self.friends.snapshot(force=True)
        self.assertEqual(self.api.calls.count("ResolveVanityURL"), 1)          # looked up once
        self.settings.update({"steam_id": "nobody_here"})
        self.friends.reset()
        self.assertEqual(self.friends.snapshot()["status"], "no_account")
        self.settings.update({"steam_id": "https://steamcommunity.com/profiles/76561198000000011"})
        self.assertEqual(self.friends.snapshot()["account"]["steamid"], "76561198000000011")

    def test_demo_friends_look_like_the_real_thing(self):
        real = self.friends.snapshot()
        lib = self.library(demo=True)
        lib.store.data.update(demo_store())
        lib.scan()
        demo = demo_friends(lib)
        self.assertEqual(set(demo), set(real))
        self.assertEqual(set(demo["friends"][0]), set(real["friends"][0]))
        self.assertEqual(set(demo["friends"][0]["game"]), set(real["friends"][0]["game"]))


class SettingsTest(Base):
    def test_steam_key_is_checked_and_never_sent_to_the_window(self):
        s = Settings(None)
        with self.assertRaises(HubError):
            s.update({"steam_key": "not a key"})
        s.update({"steam_key": KEY, "sgdb_key": "abcdefgh12345678"})
        pub = s.public()
        self.assertNotIn("steam_key", pub)
        self.assertNotIn("sgdb_key", pub)
        self.assertNotIn(KEY, json.dumps(pub))
        self.assertEqual((pub["steam_key_set"], pub["steam_key_hint"]), (True, "••••cdef"))
        s.update({"steam_key": ""})
        self.assertFalse(s.public()["steam_key_set"])

    def test_steam_profile_is_checked(self):
        s = Settings(None)
        with self.assertRaises(HubError):
            s.update({"steam_id": "who knows?"})
        s.update({"steam_id": f"https://steamcommunity.com/profiles/{ME}"})
        self.assertEqual(s.get("steam_id"), f"https://steamcommunity.com/profiles/{ME}")
        s.update({"game_info": 0, "friends": 1})
        self.assertEqual((s.get("game_info"), s.get("friends")), (False, True))


if __name__ == "__main__":
    unittest.main()
