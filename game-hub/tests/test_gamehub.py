"""Tests for Game Hub. Run from the game-hub folder:  python -m unittest discover tests

The launcher scanners are tested against fake install folders and a fake
Windows registry, so they run on any OS.
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hub import common, launch, registry, scan, selftest  # noqa: E402
from hub.art import Art, best_steam_match  # noqa: E402
from hub.data import Settings, Store  # noqa: E402
from hub.library import Library  # noqa: E402
from hub.stores import amazon, battlenet, ea, epic, gog, riot, rockstar, steam, ubisoft, xbox  # noqa: E402


def offline(url, headers=None):
    raise OSError("no network in tests")


class FakeRegistry(registry.Registry):
    """{'HKLM\\SOFTWARE\\Key': {'Value': data}} with Windows-style case-insensitive lookups."""

    def __init__(self, data):
        self.keys = {k.lower(): (k, v) for k, v in data.items()}

    def values(self, root, path):
        hit = self.keys.get(f"{root}\\{path}".lower())
        return dict(hit[1]) if hit else {}

    def value(self, root, path, name="", default=None):
        return common.pick(self.values(root, path), name, default=default)

    def subkeys(self, root, path):
        prefix = f"{root}\\{path}\\".lower()
        out = []
        for low, (orig, _) in self.keys.items():
            if low.startswith(prefix):
                part = orig[len(prefix):].split("\\")[0]
                if part not in out:
                    out.append(part)
        return out


def write(path, text=""):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    return str(path)


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def ctx(self, reg=None, uninstall=None, steam_root=""):
        env = {k: str(self.tmp / k) for k in ("programdata", "localappdata", "pf", "pf86")}
        for v in env.values():
            os.makedirs(v, exist_ok=True)
        return scan.ScanContext(reg=reg or FakeRegistry({}), env=env, uninstall=uninstall or [],
                              steam_root=steam_root or None)


class VdfTest(unittest.TestCase):
    def test_new_and_old_library_formats(self):
        new = parse = steam.parse_vdf('"libraryfolders"\n{\n "0" { "path" "C:\\\\Program Files (x86)\\\\Steam" "apps" { "570" "123" } }\n'
                                   ' "1" { "path" "D:\\\\SteamLibrary" }\n}')
        self.assertEqual(new["libraryfolders"]["1"]["path"], "D:\\SteamLibrary")
        self.assertEqual(parse["libraryfolders"]["0"]["apps"]["570"], "123")
        old = steam.parse_vdf('"LibraryFolders"\n{\n\t"TimeNextStatsReport"\t"1"\n\t"1"\t"E:\\\\Games"\n}')
        self.assertEqual(old["libraryfolders"]["1"], "E:\\Games")

    def test_comments_and_escaped_quotes(self):
        d = steam.parse_vdf('// header comment\n"AppState" { "name" "Say \\"Hi\\"" "url" "http://x//y" }')
        self.assertEqual(d["appstate"]["name"], 'Say "Hi"')
        self.assertEqual(d["appstate"]["url"], "http://x//y")


class SteamTest(TempDirTest):
    def manifest(self, lib, appid, name, flags=4):
        write(Path(lib) / "steamapps" / f"appmanifest_{appid}.acf",
              f'"AppState"\n{{\n\t"appid"\t"{appid}"\n\t"name"\t"{name}"\n\t"StateFlags"\t"{flags}"\n'
              f'\t"installdir"\t"{name}"\n}}\n')

    def test_scan_two_libraries_and_skip_tools(self):
        root, lib2 = self.tmp / "Steam", self.tmp / "SteamLibrary"
        write(root / "steamapps" / "libraryfolders.vdf",
              '"libraryfolders" { "0" { "path" "%s" } "1" { "path" "%s" } }'
              % (str(root).replace("\\", "\\\\"), str(lib2).replace("\\", "\\\\")))
        self.manifest(root, 570, "Dota 2")
        self.manifest(lib2, 1086940, "Baldur's Gate 3")
        self.manifest(lib2, 2000, "Big Update Pending", flags=6)   # installed, update queued: keep
        self.manifest(lib2, 3000, "Still Downloading", flags=1026)  # first download: skip
        self.manifest(root, 228980, "Steamworks Common Redistributables")
        self.manifest(root, 1493710, "Proton Experimental")
        games = steam.scan(self.ctx(steam_root=str(root)))
        names = sorted(g["name"] for g in games)
        self.assertEqual(names, ["Baldur's Gate 3", "Big Update Pending", "Dota 2"])
        dota = next(g for g in games if g["name"] == "Dota 2")
        self.assertEqual(dota["launch"], {"type": "uri", "target": "steam://rungameid/570"})
        self.assertEqual(dota["steam_appid"], 570)
        self.assertEqual(dota["id"], "steam:570")


class EpicTest(TempDirTest):
    def test_games_only(self):
        c = self.ctx()
        mdir = Path(c.programdata) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
        game_dir = self.tmp / "Fortnite"
        game_dir.mkdir()
        base = {"CatalogNamespace": "fn", "CatalogItemId": "4fe75bbc", "AppCategories": ["public", "games"],
                "InstallLocation": str(game_dir)}
        write(mdir / "a.item", json.dumps({**base, "AppName": "Fortnite", "DisplayName": "Fortnite"}))
        write(mdir / "b.item", json.dumps({**base, "AppName": "FN_DLC", "DisplayName": "Some DLC", "MainGameAppName": "Fortnite"}))
        write(mdir / "c.item", json.dumps({**base, "AppName": "UE_5.3", "DisplayName": "Unreal Engine", "AppCategories": ["engines"]}))
        write(mdir / "d.item", json.dumps({**base, "AppName": "Half", "DisplayName": "Half done", "bIsIncompleteInstall": True}))
        write(mdir / "e.item", json.dumps({**base, "AppName": "Gone", "DisplayName": "Deleted by hand", "InstallLocation": str(self.tmp / "nope")}))
        games = epic.scan(c)
        self.assertEqual([g["name"] for g in games], ["Fortnite"])
        self.assertEqual(games[0]["launch"]["target"],
                         "com.epicgames.launcher://apps/fn%3A4fe75bbc%3AFortnite?action=launch&silent=true")


class GogUbisoftTest(TempDirTest):
    def test_gog_with_and_without_galaxy(self):
        witcher = self.tmp / "Witcher 3"
        exe = write(witcher / "bin" / "witcher3.exe")
        reg = {
            r"HKLM\SOFTWARE\WOW6432Node\GOG.com\Games\1207664663": {
                "gameID": "1207664663", "gameName": "The Witcher 3: Wild Hunt", "path": str(witcher), "exe": exe},
            r"HKLM\SOFTWARE\WOW6432Node\GOG.com\Games\1207664700": {
                "gameID": "1207664700", "gameName": "Hearts of Stone", "path": str(witcher), "dependsOn": "1207664663"},
        }
        games = gog.scan(self.ctx(FakeRegistry(reg)))
        self.assertEqual([g["name"] for g in games], ["The Witcher 3: Wild Hunt"])
        self.assertEqual(games[0]["launch"]["target"], exe)   # no Galaxy: start the game directly

        galaxy_dir = self.tmp / "GOG Galaxy"
        galaxy = write(galaxy_dir / "GalaxyClient.exe")
        reg[r"HKLM\SOFTWARE\WOW6432Node\GOG.com\GalaxyClient\paths"] = {"client": str(galaxy_dir)}
        games = gog.scan(self.ctx(FakeRegistry(reg)))
        self.assertEqual(games[0]["launch"]["target"], os.path.normpath(galaxy))
        self.assertIn("/command=runGame /gameId=1207664663", games[0]["launch"]["args"])

    def test_ubisoft_name_from_uninstall(self):
        d = self.tmp / "games" / "Far Cry 5"
        d.mkdir(parents=True)
        reg = {r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\1803": {"InstallDir": str(d) + "/"},
               r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\9999": {"InstallDir": str(self.tmp / "missing")}}
        uninstall = [{"_key": "Uplay Install 1803", "DisplayName": "Far Cry\u00ae 5"}]
        games = ubisoft.scan(self.ctx(FakeRegistry(reg), uninstall))
        self.assertEqual([(g["name"], g["launch"]["target"]) for g in games], [("Far Cry 5", "uplay://launch/1803/0")])


class UninstallBasedTest(TempDirTest):
    def test_battlenet(self):
        bnet = write(self.tmp / "pf86" / "Battle.net" / "Battle.net.exe")
        uninstall = [
            {"_key": "Overwatch", "DisplayName": "Overwatch",
             "UninstallString": '"C:\\ProgramData\\Battle.net\\Agent\\Blizzard Uninstaller.exe" --lang=enUS --uid=prometheus --displayname="Overwatch"'},
            {"_key": "WoW Classic", "DisplayName": "World of Warcraft Classic",
             "UninstallString": '"C:\\ProgramData\\Battle.net\\Agent\\Blizzard Uninstaller.exe" --uid=wow_classic_era'},
            {"_key": "Battle.net", "DisplayName": "Battle.net", "UninstallString": '"C:\\x\\Battle.net\\Uninstall.exe" --uid=battle.net'},
        ]
        games = {g["name"]: g for g in battlenet.scan(self.ctx(uninstall=uninstall))}
        self.assertEqual(set(games), {"Overwatch", "World of Warcraft Classic"})
        self.assertEqual(games["Overwatch"]["launch"], {"type": "exe", "target": os.path.normpath(bnet), "args": '--exec="launch Pro"'})
        self.assertEqual(games["World of Warcraft Classic"]["launch"], {"type": "launcher", "target": "battlenet"})

    def test_riot(self):
        c0 = self.ctx()
        client = write(self.tmp / "Riot Games" / "Riot Client" / "RiotClientServices.exe")
        write(Path(c0.programdata) / "Riot Games" / "RiotClientInstalls.json", json.dumps({"rc_default": client}))
        uninstall = [
            {"_key": "Riot Game valorant.live", "DisplayName": "VALORANT",
             "UninstallString": f'"{client}" --uninstall-product=valorant --uninstall-patchline=live'},
            {"_key": "Riot Game league_of_legends.live", "DisplayName": "League of Legends"},
            {"_key": "Riot Client", "DisplayName": "Riot Client"},
        ]
        games = {g["id"]: g for g in riot.scan(self.ctx(uninstall=uninstall))}
        self.assertEqual(set(games), {"riot:valorant.live", "riot:league_of_legends.live"})
        self.assertEqual(games["riot:valorant.live"]["launch"]["args"], "--launch-product=valorant --launch-patchline=live")

    def test_rockstar(self):
        rdr2 = self.tmp / "Red Dead Redemption 2"
        rdr2.mkdir()
        launcher_dir = self.tmp / "Rockstar Launcher"
        write(launcher_dir / "Launcher.exe")
        reg = FakeRegistry({r"HKLM\SOFTWARE\WOW6432Node\Rockstar Games\Launcher": {"InstallFolder": str(launcher_dir)}})
        uninstall = [
            {"_key": "rdr2", "DisplayName": "Red Dead Redemption 2", "InstallLocation": str(rdr2),
             "UninstallString": '"C:\\Program Files\\Rockstar Games\\Launcher\\uninstall.exe" -uninstall=rdr2'},
            {"_key": "launcher", "DisplayName": "Rockstar Games Launcher", "InstallLocation": str(launcher_dir),
             "UninstallString": '"C:\\Program Files\\Rockstar Games\\Launcher\\uninstall.exe" -uninstall=launcher'},
        ]
        games = rockstar.scan(self.ctx(reg, uninstall))
        self.assertEqual([g["name"] for g in games], ["Red Dead Redemption 2"])
        self.assertEqual(games[0]["launch"]["args"], f'-launchTitleInFolder "{rdr2}"')

    def test_ea_offer_id_registry_exe_and_fallback(self):
        c0 = self.ctx()
        apex, bf, sims = self.tmp / "Apex", self.tmp / "Battlefield", self.tmp / "Sims"
        # 1) Offer id from LocalContent -> origin2:// link
        write(apex / "__Installer" / "installerdata.xml", "<DiPManifest/>")
        write(Path(c0.programdata) / "Origin" / "LocalContent" / "Apex" / "Origin.OFR.50.0002694.mfst",
              f"?currentstate=kReadyToStart&dipinstallpath={apex}&id=Origin.OFR.50.0002694@steam")
        # 2) No offer id: exe path from installerdata.xml via a registry value
        exe = write(bf / "bin" / "bf.exe")
        write(bf / "__Installer" / "installerdata.xml",
              "<DiPManifest><runtime><launcher><filePath>[HKEY_LOCAL_MACHINE\\SOFTWARE\\EA Games\\BF\\Install Dir]bin\\bf.exe"
              "</filePath><trial>0</trial></launcher></runtime></DiPManifest>".replace("bin\\bf.exe", "bin/bf.exe"))
        reg = FakeRegistry({r"HKLM\SOFTWARE\WOW6432Node\EA Games\BF": {"Install Dir": str(bf)}})
        # 3) Nothing usable: open the EA app
        sims.mkdir()
        uninstall = [
            {"_key": "Apex", "DisplayName": "Apex Legends", "InstallLocation": str(apex)},
            {"_key": "{BF-GUID}", "DisplayName": "Battlefield\u2122 2042", "InstallLocation": str(bf)},
            {"_key": "Sims", "DisplayName": "The Sims 4", "InstallLocation": str(sims),
             "UninstallString": '"C:\\Program Files\\Common Files\\EAInstaller\\The Sims 4\\Cleanup.exe" uninstall_game -autologging'},
            {"_key": "Notepad++", "DisplayName": "Notepad++", "InstallLocation": str(self.tmp)},
        ]
        games = {g["name"]: g for g in ea.scan(self.ctx(reg, uninstall))}
        self.assertEqual(set(games), {"Apex Legends", "Battlefield 2042", "The Sims 4"})
        self.assertEqual(games["Apex Legends"]["launch"]["target"], "origin2://game/launch?offerIds=Origin.OFR.50.0002694")
        self.assertEqual(games["Battlefield 2042"]["launch"], {"type": "exe", "target": os.path.normpath(exe), "args": ""})
        self.assertEqual(games["The Sims 4"]["launch"], {"type": "launcher", "target": "ea"})


class AmazonTest(TempDirTest):
    def test_installed_only(self):
        c = self.ctx()
        db = Path(c.localappdata) / "Amazon Games" / "Data" / "Games" / "Sql" / "GameInstallInfo.sqlite"
        db.parent.mkdir(parents=True)
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE DbSet (Id TEXT, ProductTitle TEXT, InstallDirectory TEXT, Installed INTEGER)")
        con.executemany("INSERT INTO DbSet VALUES (?,?,?,?)", [
            ("amzn1.adg.product.aaa", "Fallout 76", str(self.tmp), 1),
            ("amzn1.adg.product.bbb", "Not Installed", "", 0)])
        con.commit()
        con.close()
        games = amazon.scan(c)
        self.assertEqual([(g["name"], g["launch"]["target"]) for g in games],
                         [("Fallout 76", "amazon-games://play/amzn1.adg.product.aaa")])


class ScanAllTest(TempDirTest):
    def test_duplicates_keep_the_steam_copy_and_one_broken_scanner_is_reported(self):
        root = self.tmp / "Steam"
        game = root / "steamapps" / "common" / "Far Cry 5"
        game.mkdir(parents=True)
        write(root / "steamapps" / "appmanifest_552520.acf",
              '"AppState" { "appid" "552520" "name" "Far Cry 5" "StateFlags" "4" "installdir" "Far Cry 5" }')
        reg = FakeRegistry({r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\1803": {"InstallDir": str(game) + "/"}})
        ctx = self.ctx(reg, [{"_key": "Uplay Install 1803", "DisplayName": "Far Cry 5"}], steam_root=str(root))

        def boom(_ctx):
            raise RuntimeError("corrupt file")

        with mock.patch.object(xbox, "scan", boom):
            res = scan.scan_all(ctx)
        self.assertEqual([g["id"] for g in res["games"]], ["steam:552520"])
        self.assertTrue(res["launchers"]["steam"]["installed"])
        self.assertEqual(len(res["errors"]), 1)
        self.assertIn("Xbox", res["errors"][0])


class LaunchTargetTest(unittest.TestCase):
    def test_classify(self):
        f = launch.launch_from_target
        self.assertEqual(f(r"C:\Games\x\game.exe"), {"type": "exe", "target": r"C:\Games\x\game.exe", "args": ""})
        self.assertEqual(f(r'"C:\My Games\x\game.exe" -windowed'),
                         {"type": "exe", "target": r"C:\My Games\x\game.exe", "args": "-windowed"})
        self.assertEqual(f(r"C:\Games\x\game.exe -novid"), {"type": "exe", "target": r"C:\Games\x\game.exe", "args": "-novid"})
        self.assertEqual(f(r"C:\Users\me\Desktop\Game.lnk"), {"type": "open", "target": r"C:\Users\me\Desktop\Game.lnk"})
        self.assertEqual(f("steam://rungameid/570"), {"type": "uri", "target": "steam://rungameid/570"})
        self.assertEqual(f(r"shell:AppsFolder\Microsoft.MinecraftUWP_8wekyb3d8bbwe!App"),
                         {"type": "appx", "target": "Microsoft.MinecraftUWP_8wekyb3d8bbwe!App"})

    def test_cover_matching(self):
        items = [{"type": "app", "id": 2357570, "name": "Overwatch\u00ae 2"},
                 {"type": "app", "id": 1, "name": "Overwatch Soundtrack"}]
        self.assertEqual(best_steam_match("Overwatch 2", items), 2357570)
        self.assertIsNone(best_steam_match("League of Legends", [{"type": "app", "id": 5, "name": "Legends of Runeterra"}]))


class LibraryTest(TempDirTest):
    def library(self):
        settings = Settings(None)
        lib = Library(Store(self.tmp / "library.json"), settings, cache=self.tmp, demo=True,
                      art=Art(self.tmp / "art", settings, fetch=offline))
        lib.scan()
        return lib

    def test_favorites_edit_custom_games_persist(self):
        lib = self.library()
        lib.set_flag("favorites", "steam:570", True)
        exe = write(self.tmp / "MyGame" / "my game.exe")
        added = lib.add_custom("", exe, "-fast")
        self.assertEqual(added["name"], "my game")
        self.assertEqual(added["launch_desc"], f'"{exe}" -fast')
        lib.edit(added["id"], name="My Game", cover="https://example.com/c.jpg", launch=None)

        lib2 = self.library()   # read back from disk
        games = {g["id"]: g for g in lib2.snapshot()["games"]}
        self.assertTrue(games["steam:570"]["favorite"])
        self.assertEqual(games[added["id"]]["name"], "My Game")
        self.assertEqual(games[added["id"]]["edits"]["cover"], "https://example.com/c.jpg")
        lib2.remove_custom(added["id"])
        self.assertNotIn(added["id"], {g["id"] for g in lib2.snapshot()["games"]})

    def test_rejects_bad_input(self):
        lib = self.library()
        with self.assertRaises(common.HubError):
            lib.add_custom("x", str(self.tmp / "missing.exe"))
        with self.assertRaises(common.HubError):
            lib.edit("steam:570", cover=str(self.tmp / "missing.png"))
        with self.assertRaises(common.HubError):
            lib.launch("steam:999999")
        with self.assertRaises(common.HubError):
            lib.remove_custom("steam:570")

    def test_launch_records_stats(self):
        lib = self.library()
        r = lib.launch("epic:Fortnite")
        self.assertTrue(r["demo"])
        self.assertEqual(r["plays"], 1)


class ServerTest(unittest.TestCase):
    def test_roundtrip_and_security_checks(self):
        result = selftest.server_roundtrip()
        self.assertGreater(result["games"], 5)


if __name__ == "__main__":
    unittest.main()
