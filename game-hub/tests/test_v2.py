"""Tests for Game Hub 2: change detection, the scan cache, playtime, artwork, settings,
data folder, launch profiles and scripts. Run from the game-hub folder:
    python -m unittest discover tests
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hub import art as artmod  # noqa: E402
from hub import data, launch, scan  # noqa: E402
from hub.art import Art  # noqa: E402
from hub.common import HubError  # noqa: E402
from hub.data import Settings, Store  # noqa: E402
from hub.demo import demo_store  # noqa: E402
from hub.library import Library  # noqa: E402
from hub.procs import Proc  # noqa: E402
from hub.tracker import GRACE, Tracker, trackable_dir  # noqa: E402

from test_gamehub import FakeRegistry, write  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"0" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def offline(url, headers=None):
    raise OSError("no network in tests")


class StampRegistry(FakeRegistry):
    """FakeRegistry + key stamps (the number of subkeys and values) for change detection."""

    def stamp(self, root, path):
        prefix = f"{root}\\{path}".lower()
        if not any(k == prefix or k.startswith(prefix + "\\") for k in self.keys):
            return None
        return [len(self.subkeys(root, path)), len(self.values(root, path))]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._env = os.environ.get("GAMEHUB_HOME")
        os.environ["GAMEHUB_HOME"] = str(self.tmp / "home")

    def tearDown(self):
        if self._env is None:
            os.environ.pop("GAMEHUB_HOME", None)
        else:
            os.environ["GAMEHUB_HOME"] = self._env
        self._tmp.cleanup()

    def ctx(self, reg=None, uninstall=None, steam_root=None):
        env = {k: str(self.tmp / k) for k in ("programdata", "localappdata", "pf", "pf86")}
        for v in env.values():
            os.makedirs(v, exist_ok=True)
        return scan.ScanContext(reg=reg or StampRegistry({}), env=env, uninstall=uninstall or [],
                                steam_root=steam_root)

    def library(self, demo=False, fetch=offline, settings=None, store_path=None):
        settings = settings or Settings(None)
        lib = Library(Store(store_path), settings, cache=self.tmp / "cache", demo=demo,
                      art=Art(self.tmp / "cache" / "art", settings, fetch=fetch))
        return lib


def steam_manifest(lib_dir, appid, name, flags=4):
    write(Path(lib_dir) / "steamapps" / f"appmanifest_{appid}.acf",
          f'"AppState" {{ "appid" "{appid}" "name" "{name}" "StateFlags" "{flags}" "installdir" "{name}" }}')
    (Path(lib_dir) / "steamapps" / "common" / name).mkdir(parents=True, exist_ok=True)


class ChangeDetectionTest(Base):
    def test_fingerprints_change_only_for_the_launcher_that_changed(self):
        root = self.tmp / "Steam"
        steam_manifest(root, 570, "Dota 2")
        reg = StampRegistry({r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\1803": {"InstallDir": "x"}})
        ctx = self.ctx(reg, steam_root=str(root))
        before = scan.fingerprints(ctx)
        self.assertEqual(before, scan.fingerprints(ctx))      # stable when nothing changes
        steam_manifest(root, 730, "Counter-Strike 2")
        after = scan.fingerprints(ctx)
        self.assertNotEqual(before["steam"], after["steam"])
        self.assertEqual(before["ubisoft"], after["ubisoft"])
        reg.keys[r"hklm\software\wow6432node\ubisoft\launcher\installs\635"] = (
            r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\635", {"InstallDir": "y"})
        self.assertNotEqual(after["ubisoft"], scan.fingerprints(ctx)["ubisoft"])

    def test_watch_rescans_once_the_install_has_settled(self):
        root = self.tmp / "Steam"
        steam_manifest(root, 570, "Dota 2")
        lib = self.library()
        lib.make_context = lambda: self.ctx(steam_root=str(root))
        lib.scan()
        self.assertEqual([g["name"] for g in lib.games], ["Dota 2"])
        rev = lib.rev
        self.assertEqual(lib.watch_once(), [])                 # nothing changed
        steam_manifest(root, 1145360, "Hades")
        self.assertEqual(lib.watch_once(), [])                 # changed: wait one more round
        self.assertEqual(lib.watch_once(), ["steam"])          # same as last time: rescan Steam only
        self.assertEqual(sorted(g["name"] for g in lib.games), ["Dota 2", "Hades"])
        self.assertGreater(lib.rev, rev)

    def test_scan_cache_shows_the_library_instantly(self):
        root = self.tmp / "Steam"
        steam_manifest(root, 570, "Dota 2")
        lib = self.library()
        lib.make_context = lambda: self.ctx(steam_root=str(root))
        lib.scan()
        lib2 = self.library()
        self.assertTrue(lib2.load_cache())
        snap = lib2.snapshot(wait=False)
        self.assertTrue(snap["ready"] and snap["from_cache"])
        self.assertEqual([g["id"] for g in snap["games"]], ["steam:570"])

    def test_library_file_changed_by_another_pc_is_reloaded(self):
        path = self.tmp / "data" / "library.json"
        lib = self.library(store_path=path)
        lib.make_context = lambda: self.ctx()
        lib.scan()
        lib.store.save()
        time.sleep(0.02)
        other = json.loads(path.read_text("utf-8"))
        other["favorites"] = ["steam:1"]
        path.write_text(json.dumps(other), "utf-8")
        os.utime(path, ns=(time.time_ns(), time.time_ns() + 10_000_000))
        lib.watch_once()
        self.assertEqual(lib.store.data["favorites"], ["steam:1"])


class FakeClock:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


class TrackerTest(Base):
    def setUp(self):
        super().setUp()
        self.clock = FakeClock()
        self.procs = []
        self.settings = Settings(None)
        self.lib = self.library(demo=True, settings=self.settings)
        self.lib.store.data.update(demo_store())
        self.lib.scan()
        self.game_dir = str(self.tmp / "Games" / "Hades")
        self.lib.games[0]["install_dir"] = self.game_dir   # steam:1086940 in the demo library
        self.gid = self.lib.games[0]["id"]
        self.tracker = Tracker(self.lib, self.settings, clock=self.clock,
                               snapshot=lambda max_age=0: list(self.procs))
        self.lib.tracker = self.tracker

    def run_game(self, on=True):
        exe = os.path.join(self.game_dir, "bin", "Hades.exe")
        self.procs = [Proc(4242, "Hades.exe", exe)] if on else []

    def tick(self, seconds):
        self.clock.t += seconds
        self.tracker.poll()

    def test_session_playtime_and_stats(self):
        self.run_game()
        self.tick(5)
        self.assertIn(self.gid, self.tracker.playing())
        for _ in range(12):
            self.tick(5)                       # 60 s of play
        self.run_game(False)
        self.tick(5)
        self.assertIn(self.gid, self.tracker.playing())   # grace period: maybe it's just restarting
        self.tick(GRACE + 1)
        self.assertNotIn(self.gid, self.tracker.playing())
        st = self.lib.store.data["stats"][self.gid]
        self.assertEqual(st["playtime"] - 312 * 3600, 60)
        self.assertEqual(st["sessions"], 42)
        self.assertEqual(st["history"][0]["seconds"], 60)

    def test_sleep_does_not_count_and_outside_starts_count_as_plays(self):
        before = self.lib.store.data["stats"][self.gid]["count"]
        self.run_game()
        self.tick(5)
        self.assertEqual(self.lib.store.data["stats"][self.gid]["count"], before + 1)  # not started by Game Hub
        self.tick(5)
        self.tick(3600)                        # PC asleep for an hour
        self.tick(5)
        self.assertEqual(self.tracker.playing()[self.gid]["seconds"], 10)

    def test_auto_close_only_launchers_the_play_click_opened(self):
        self.settings.update({"auto_close": True, "auto_close_delay": 30})
        self.tracker.note_launch(self.gid, pre_running={"steam"}, profile="")
        self.procs = [Proc(1, "steam.exe", None), Proc(2, "EADesktop.exe", None)]
        self.tick(1)
        self.run_game()
        self.procs += [Proc(1, "steam.exe", None), Proc(2, "EADesktop.exe", None)]
        self.tick(5)
        s = self.tracker.session(self.gid)
        self.assertTrue(s["hub"])
        self.assertEqual(s["opened"], ["ea"])  # Steam was already open before the click
        count = self.lib.store.data["stats"][self.gid]["count"]
        self.procs = [Proc(1, "steam.exe", None), Proc(2, "EADesktop.exe", None)]
        self.tick(GRACE + 1)
        self.assertEqual(self.lib.store.data["stats"][self.gid]["count"], count)  # no double count
        self.assertEqual([p["launchers"] for p in self.tracker.pending_close], [{"ea"}])
        self.tick(31)
        self.assertEqual(self.tracker.pending_close, [])
        self.assertEqual(self.tracker.events[-1]["launchers"], ["ea"])

    def test_the_window_hears_about_games_started_elsewhere(self):
        rev = self.lib.rev
        self.run_game()
        self.tick(5)
        self.assertIn(self.gid, self.tracker.playing())
        self.assertGreater(self.lib.rev, rev)       # the window reloads and shows it as just played

    def test_sessions_survive_a_restart(self):
        state = self.tmp / "sessions.json"
        self.tracker.state_file = state
        self.run_game()
        self.tick(5)
        self.tick(5)
        self.tracker.save()
        t2 = Tracker(self.lib, self.settings, state_file=state, clock=self.clock,
                     snapshot=lambda max_age=0: list(self.procs))
        self.assertIn(self.gid, t2.playing())
        self.clock.t += 5
        t2.poll()
        self.assertEqual(t2.playing()[self.gid]["seconds"], 10)

    def test_broad_folders_are_never_a_game(self):
        for p in (r"C:\Program Files (x86)", "C:\\", "/home/me/Desktop", r"D:\SteamLibrary\steamapps\common",
                  r"C:\XboxGames"):
            self.assertIsNone(trackable_dir(p), p)
        self.assertTrue(trackable_dir(r"D:\Games\Hades"))

    def test_track_override_by_program_name(self):
        self.lib.store.data["overrides"][self.gid] = {"track": "javaw.exe"}
        self.procs = [Proc(7, "javaw.exe", "/usr/lib/jvm/bin/javaw.exe")]
        self.tick(5)
        self.assertIn(self.gid, self.tracker.playing())
        self.assertEqual(self.tracker.how(self.gid), {"how": "program", "target": "javaw.exe"})


class ArtTest(Base):
    def make(self, responses, key=""):
        self.calls = []

        def fetch(url, headers=None):
            self.calls.append(url)
            for frag, resp in responses.items():
                if frag in url:
                    if isinstance(resp, Exception):
                        raise resp
                    return resp() if callable(resp) else resp
            raise artmod.NotFound()

        settings = Settings(None)
        if key:
            settings.update({"sgdb_key": key})
        return Art(self.tmp / "art", settings, fetch=fetch)

    def test_steam_cdn_first_then_cached_on_disk(self):
        a = self.make({"/steam/apps/570/library_600x900_2x.jpg": JPG})
        g = {"id": "steam:570", "steam_appid": 570}
        path, src = a.resolve(g, "cover", "Dota 2", None)
        self.assertEqual(src, "Steam")
        self.assertEqual(Path(path).read_bytes(), JPG)
        n = len(self.calls)
        self.assertEqual(a.resolve(g, "cover", "Dota 2", None)[0], path)
        self.assertEqual(len(self.calls), n)      # no second download

    def test_local_steam_cache_needs_no_network(self):
        root = self.tmp / "Steam"
        write(root / "appcache" / "librarycache" / "570" / "abc123" / "library_hero.jpg")
        a = self.make({})
        path, src = a.resolve({"id": "steam:570", "steam_appid": 570}, "hero", "Dota 2", str(root))
        self.assertEqual(src, "Steam library cache")
        self.assertEqual(self.calls, [])

    def test_steamgriddb_for_games_steam_does_not_have(self):
        responses = {
            "storesearch": json.dumps({"items": []}).encode(),
            "/search/autocomplete/": json.dumps({"data": [{"id": 99, "name": "Genshin Impact"}]}).encode(),
            "/grids/game/99": json.dumps({"data": [{"url": "https://cdn2.steamgriddb.com/grid/x.png"}]}).encode(),
            "cdn2.steamgriddb.com/grid/x.png": PNG,
        }
        g = {"id": "custom:genshin", "steam_appid": None}
        a = self.make(responses)
        self.assertEqual(a.resolve(g, "cover", "Genshin Impact", None), (None, "Not found"))   # no key yet
        a = self.make(responses, key="0123456789abcdef0123456789abcdef")
        path, src = a.resolve(g, "cover", "Genshin Impact", None)   # adding a key retries the miss
        self.assertEqual(src, "SteamGridDB")
        self.assertTrue(path.endswith(".png"))
        self.assertTrue(any("Bearer" in c or "/grids/game/99" in c for c in self.calls))
        self.assertEqual(a.key_state, "ok")

    def test_wide_header_is_the_last_resort_and_misses_are_remembered(self):
        a = self.make({"/apps/570/header.jpg": JPG})
        g = {"id": "steam:570", "steam_appid": 570}
        self.assertEqual(a.resolve(g, "cover", "Dota 2", None)[1], "Steam (wide header)")
        self.assertEqual(a.resolve({"id": "steam:1", "steam_appid": 1}, "logo", "X", None), (None, "Not found"))
        n = len(self.calls)
        a.resolve({"id": "steam:1", "steam_appid": 1}, "logo", "X", None)
        self.assertEqual(len(self.calls), n)          # a miss isn't asked again (for two weeks)
        a.refresh()
        a.resolve({"id": "steam:1", "steam_appid": 1}, "logo", "X", None)
        self.assertGreater(len(self.calls), n)        # ... unless you press Refresh

    def test_offline_is_not_a_miss_and_html_is_not_a_picture(self):
        a = self.make({"library_600x900": OSError("offline")})
        g = {"id": "steam:570", "steam_appid": 570}
        self.assertEqual(a.resolve(g, "cover", "Dota 2", None)[1], "Couldn't connect")
        self.assertNotIn("steam:570|cover", a.index)
        a = self.make({"library_600x900": b"<html>blocked</html>"})
        self.assertEqual(a.resolve(g, "cover", "Dota 2", None)[1], "Not found")

    def test_refreshing_one_game_changes_only_its_picture_urls(self):
        a = self.make({"library_600x900": JPG})
        v570, v730 = a.version("steam:570"), a.version("steam:730")
        a.refresh("steam:570")
        self.assertNotEqual(a.version("steam:570"), v570)
        self.assertEqual(a.version("steam:730"), v730)        # other games keep their cached pictures
        b = Art(self.tmp / "art", Settings(None), fetch=offline)
        self.assertEqual(b.version("steam:570"), a.version("steam:570"))   # survives a restart
        a.refresh()
        self.assertNotEqual(a.version("steam:730"), v730)     # "look again for everything" changes every URL

    def test_an_unreachable_server_is_skipped_for_a_minute(self):
        a = self.make({"steamstatic.com": OSError("offline")})
        self.assertEqual(a.resolve({"id": "steam:570", "steam_appid": 570}, "cover", "Dota 2", None)[1], "Couldn't connect")
        n = len(self.calls)
        self.assertEqual(a.resolve({"id": "steam:730", "steam_appid": 730}, "cover", "CS2", None)[1], "Couldn't connect")
        self.assertEqual(len(self.calls), n)          # no waiting on a server that just failed
        a.down = {}
        a.resolve({"id": "steam:730", "steam_appid": 730}, "cover", "CS2", None)
        self.assertGreater(len(self.calls), n)        # ... and it's tried again later

    def test_your_own_picture_wins(self):
        pic = write(self.tmp / "my cover.jpg")
        a = self.make({"library_600x900": JPG})
        g = {"id": "steam:570", "steam_appid": 570}
        self.assertEqual(a.resolve(g, "cover", "Dota 2", None, override=pic), (pic, "Your file"))


class GamePageTest(Base):
    def test_game_page_has_recent_sessions(self):
        lib = self.library(demo=True)
        lib.store.data.update(demo_store())
        lib.scan()
        d = lib.game_detail("steam:1086940")
        self.assertEqual(d["name"], "Baldur's Gate 3")
        self.assertEqual(len(d["history"]), 4)
        self.assertEqual(d["found_in"], "Demo library")
        self.assertFalse(d["folder_exists"])
        with self.assertRaises(HubError):
            lib.game_detail("steam:nope")


class SettingsAndDataTest(Base):
    def test_settings_are_checked_and_the_key_never_leaves(self):
        s = Settings(self.tmp / "settings.json")
        with self.assertRaises(HubError):
            s.update({"theme": "<script>"})
        with self.assertRaises(HubError):
            s.update({"accent": "red; background:url(x)"})
        with self.assertRaises(HubError):
            s.update({"sgdb_key": "not a key!"})
        s.update({"auto_close_delay": 99999, "accent": "#AABBCC", "sgdb_key": "0123456789abcdef",
                  "auto_close_launchers": ["steam", "nope"], "unknown": 1})
        pub = s.public()
        self.assertNotIn("sgdb_key", pub)
        self.assertTrue(pub["sgdb_key_set"])
        self.assertEqual(pub["auto_close_delay"], 3600)
        self.assertEqual(pub["accent"], "#aabbcc")
        self.assertEqual(pub["auto_close_launchers"], ["steam"])
        self.assertEqual(Settings(self.tmp / "settings.json").get("accent"), "#aabbcc")

    def test_daily_backup(self):
        st = Store(self.tmp / "d" / "library.json")
        st.save()
        st.data["favorites"].append("steam:1")
        st.save()
        st.save()
        backups = list((self.tmp / "d" / "backups").glob("library-*.json"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(json.loads(backups[0].read_text("utf-8"))["favorites"], [])

    def test_move_data_folder(self):
        home = Path(os.environ["GAMEHUB_HOME"])
        lib = self.library(demo=True, store_path=home / "library.json")
        lib.settings = Settings(home / "settings.json")
        lib.scan()
        lib.set_flag("favorites", "steam:570", True)
        cloud = self.tmp / "OneDrive" / "GameHub"
        res = lib.change_data_dir(str(cloud))
        self.assertTrue(res["ok"])
        self.assertEqual(data.data_dir(), cloud)
        self.assertIn("steam:570", json.loads((cloud / "library.json").read_text("utf-8"))["favorites"])
        # Another PC already has a library there: ask before replacing it
        other = self.tmp / "Other"
        write(other / "library.json", json.dumps({"favorites": ["epic:Fortnite"]}))
        self.assertTrue(lib.change_data_dir(str(other))["needs_choice"])
        lib.change_data_dir(str(other), "use")
        self.assertEqual(lib.store.data["favorites"], ["epic:Fortnite"])
        self.assertTrue(lib.change_data_dir("")["needs_choice"])    # the default folder has an old copy
        lib.change_data_dir("", "replace")                            # back to the default, with today's data
        self.assertEqual(data.data_dir(), home)
        self.assertFalse(data.location_file().exists())
        self.assertEqual(json.loads((home / "library.json").read_text("utf-8"))["favorites"], ["epic:Fortnite"])


class ProfilesAndScriptsTest(Base):
    def test_profiles(self):
        exe_spec = {"type": "exe", "target": r"C:\G\game.exe", "args": "-a"}
        self.assertEqual(launch.with_profile(exe_spec, {}, {"args": "-dx11"})["args"], "-a -dx11")
        steam_spec = {"type": "uri", "target": "steam://rungameid/730"}
        self.assertEqual(launch.with_profile(steam_spec, {"steam_appid": 730}, {"args": "-novid -high"})["target"],
                         "steam://run/730//-novid%20-high/")
        self.assertEqual(launch.with_profile(steam_spec, {}, {"launch": r'"C:\x\y.exe" -w'}),
                         {"type": "exe", "target": r"C:\x\y.exe", "args": "-w"})
        with self.assertRaises(HubError):
            launch.with_profile({"type": "uri", "target": "uplay://launch/1/0"}, {}, {"args": "-x"})

    def test_library_profiles_and_direct_start(self):
        lib = self.library(demo=True)
        lib.scan()
        g = lib.edit("steam:570", profiles=[{"name": "Low", "args": "-low"}, {"name": "", "args": ""}])
        self.assertEqual([p["name"] for p in g["profiles"]], ["Low"])
        pid = g["profiles"][0]["id"]
        spec, name = lib.launch_spec(lib.get("steam:570"), pid)
        self.assertEqual((spec["target"], name), ("steam://run/570//-low/", "Low"))
        with self.assertRaises(HubError):
            lib.edit("steam:570", profiles=[{"name": "", "args": "-x"}])
        gog = lib.get("gog:1207664663")
        self.assertEqual(lib.profiles(gog)[0]["id"], "direct")
        self.assertEqual(lib.launch_spec(gog, "direct")[0]["type"], "exe")
        r = lib.launch("steam:570", pid)
        self.assertTrue(r["ok"])
        self.assertEqual(lib.inspect("steam:570")["last_launch"]["profile"], "Low")

    @unittest.skipIf(sys.platform == "win32", "uses /bin/sh")
    def test_scripts_get_the_game_and_can_keep_running(self):
        game = {"id": "steam:570", "launcher": "steam", "install_dir": "/games/dota"}
        env = launch.script_env(game, "Dota 2", "before", "Low")
        res = launch.run_script('echo "$GAMEHUB_GAME_NAME|$GAMEHUB_EVENT|$GAMEHUB_PROFILE"; exit 3', env,
                                self.tmp / "s.log")
        self.assertEqual((res["ok"], res["code"], res["output"]), (False, 3, "Dota 2|before|Low"))
        t = time.time()
        res = launch.run_script("sleep 5", env, self.tmp / "s2.log", wait=0.3)
        self.assertTrue(res["ok"])
        self.assertLess(time.time() - t, 3)
        self.assertIn("still running", res["output"])

    def test_edit_rejects_multiline_scripts_and_missing_pictures(self):
        lib = self.library(demo=True)
        lib.scan()
        with self.assertRaises(HubError):
            lib.edit("steam:570", before="a\nb")
        with self.assertRaises(HubError):
            lib.edit("steam:570", hero=str(self.tmp / "missing.jpg"))
        g = lib.edit("steam:570", hero="https://example.com/h.jpg", track="dota2.exe", after="echo done")
        self.assertEqual((g["edits"]["hero"], g["edits"]["track"]), ("https://example.com/h.jpg", "dota2.exe"))
        lib.edit("steam:570", hero="", track="", after="")
        self.assertNotIn("steam:570", lib.store.data["overrides"])


if __name__ == "__main__":
    unittest.main()
