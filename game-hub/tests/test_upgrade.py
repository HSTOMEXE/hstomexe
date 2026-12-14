"""Tests for updating by double-click (hub/upgrade.py): a newer Game Hub closes an older one that is
running and copies itself over the old GameHub.exe. Run from the game-hub folder:
python -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import threading
import time
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hub import VERSION, procs, system, upgrade  # noqa: E402
from hub.data import Settings  # noqa: E402
from hub.server import Hub  # noqa: E402

from test_v2 import Base  # noqa: E402


def fake_exe(path: Path, body: bytes = b"old", gamehub: bool = True) -> Path:
    """A file that looks like a GameHub.exe built by PyInstaller (or like some other program)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    toc = b"\0gamehub\0web\\app.js\0web\\style.css\0assets\\icon.ico\0" if gamehub else b"\0other\0stuff\0"
    path.write_bytes(b"MZ" + body * 5000 + toc + upgrade.PYI_COOKIE + b"\0" * 80)
    return path


class FakeOldHub:
    """Stands in for a running Game Hub: answers /api/ping, and on /api/quit ends its process."""

    def __init__(self, version="2.0.0", app="gamehub", token="tok", quits=True):
        self.child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.quit_calls = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _json(self, code, obj):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                if self.path == "/api/ping":
                    return self._json(200, {"app": app, "version": version})
                return self._json(404, {})

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path != "/api/quit":
                    return self._json(404, {})
                if self.headers.get("X-Hub-Token") != token:
                    return self._json(403, {"error": "Forbidden"})
                outer.quit_calls += 1
                self._json(200, {"ok": True})
                if quits:
                    threading.Thread(target=outer.stop, daemon=True).start()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.stopped = False

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        self.server.shutdown()
        self.server.server_close()
        self.child.kill()
        self.child.wait()

    def write_instance(self, cache: Path, token="tok"):
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "instance.json").write_text(json.dumps({"port": self.port, "token": token, "pid": self.child.pid}))


class VersionTest(unittest.TestCase):
    def test_older(self):
        self.assertTrue(upgrade.is_older("2.0.0", "3.0.1"))
        self.assertTrue(upgrade.is_older("3.0.0", "3.0.1"))
        self.assertTrue(upgrade.is_older("3.0", "3.0.0.1"))
        self.assertFalse(upgrade.is_older("3.0.1", "3.0.1"))
        self.assertFalse(upgrade.is_older("3.0", "3.0.0"))           # the same version, written shorter
        self.assertFalse(upgrade.is_older("3.1.0", "3.0.9"))
        self.assertFalse(upgrade.is_older("10.0.0", "9.9.9"))         # numbers, not text
        for junk in (None, "", "abc", "2.x", "-1.0", "1.2.3.4.5", {}):
            self.assertFalse(upgrade.is_older(junk, "3.0.1"), junk)
        self.assertFalse(upgrade.is_older("2.0.0", "dev"))
        self.assertTrue(upgrade.is_older("2.0.0"))                   # older than this version


class FindAndQuitTest(Base):
    def setUp(self):
        super().setUp()
        self.cache = self.tmp / "cache"
        self.fakes = []

    def tearDown(self):
        for f in self.fakes:
            f.stop()
        super().tearDown()

    def fake(self, **kw):
        f = FakeOldHub(**kw)
        self.fakes.append(f)
        return f

    def test_nothing_running(self):
        self.assertIsNone(upgrade.find_older(self.cache))
        self.cache.mkdir(parents=True)
        for junk in ("", "[]", "{}", '{"port": "x", "token": "t"}', "not json"):
            (self.cache / "instance.json").write_text(junk)
            self.assertIsNone(upgrade.find_older(self.cache), junk)

    def test_stale_instance_file(self):
        f = self.fake()
        f.write_instance(self.cache)
        f.stop()                                   # it crashed long ago: nobody answers on that port
        self.assertIsNone(upgrade.find_older(self.cache))

    def test_same_or_newer_is_left_alone(self):
        for version in (VERSION, "99.0.0"):
            f = self.fake(version=version)
            f.write_instance(self.cache)
            self.assertIsNone(upgrade.find_older(self.cache), version)
            self.assertEqual(f.quit_calls, 0)

    def test_something_else_on_the_port(self):
        f = self.fake(app="other")
        f.write_instance(self.cache)
        self.assertIsNone(upgrade.find_older(self.cache))

    def test_older_copy_is_closed(self):
        f = self.fake(version="2.0.0")
        f.write_instance(self.cache)
        old = upgrade.find_older(self.cache)
        self.assertEqual(old["version"], "2.0.0")
        self.assertEqual(old["pid"], f.child.pid)
        self.assertEqual(old["path"], procs.exe_path(f.child.pid))
        self.assertTrue(procs.alive(f.child.pid))
        self.assertTrue(upgrade.ask_to_quit(old, wait=10))
        self.assertEqual(f.quit_calls, 1)
        self.assertFalse(procs.alive(f.child.pid))
        self.assertFalse(upgrade._answers(f.port))

    def test_wrong_token_does_nothing(self):
        f = self.fake(version="2.0.0")
        f.write_instance(self.cache, token="not-the-token")
        old = upgrade.find_older(self.cache)
        self.assertFalse(upgrade.ask_to_quit(old, wait=1))
        self.assertEqual(f.quit_calls, 0)
        self.assertTrue(procs.alive(f.child.pid))

    def test_gives_up_when_it_does_not_quit(self):
        f = self.fake(version="2.0.0", quits=False)
        f.write_instance(self.cache)
        old = upgrade.find_older(self.cache)
        t = time.monotonic()
        self.assertFalse(upgrade.ask_to_quit(old, wait=0.6))
        self.assertLess(time.monotonic() - t, 5)
        self.assertTrue(procs.alive(f.child.pid))


class ReplaceTest(Base):
    def setUp(self):
        super().setUp()
        self.old = fake_exe(self.tmp / "Games" / "GameHub.exe", b"old")
        self.me = fake_exe(self.tmp / "Downloads" / "GameHub.exe", b"new")

    def test_looks_like_gamehub(self):
        self.assertTrue(upgrade.looks_like_gamehub(self.old))
        self.assertTrue(upgrade.looks_like_gamehub(fake_exe(self.tmp / "renamed" / "Games.EXE")))
        self.assertFalse(upgrade.looks_like_gamehub(fake_exe(self.tmp / "x" / "Other.exe", gamehub=False)))
        self.assertFalse(upgrade.looks_like_gamehub(fake_exe(self.tmp / "py" / "python.exe")))
        self.assertFalse(upgrade.looks_like_gamehub(fake_exe(self.tmp / "py" / "pythonw.exe")))
        self.assertFalse(upgrade.looks_like_gamehub(fake_exe(self.tmp / "y" / "GameHub.bin")))
        self.assertFalse(upgrade.looks_like_gamehub(self.tmp / "missing.exe"))
        self.assertFalse(upgrade.looks_like_gamehub(None))

    def test_replaces_the_old_file(self):
        new_bytes = self.me.read_bytes()
        res = upgrade.replace_old_copy(self.old, me=self.me, pause=0)
        self.assertEqual(res, {"ok": True, "path": str(self.old)})
        self.assertEqual(self.old.read_bytes(), new_bytes)
        self.assertEqual(self.me.read_bytes(), new_bytes)
        self.assertEqual(sorted(p.name for p in self.old.parent.iterdir()), ["GameHub.exe"])

    def test_waits_while_the_old_file_is_locked(self):
        real, calls = os.replace, []

        def locked_twice(a, b):
            calls.append(1)
            if len(calls) < 3:
                raise PermissionError(13, "The process cannot access the file")
            return real(a, b)

        with mock.patch.object(upgrade.os, "replace", locked_twice):
            res = upgrade.replace_old_copy(self.old, me=self.me, pause=0)
        self.assertTrue(res["ok"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.old.read_bytes(), self.me.read_bytes())

    def test_gives_up_and_leaves_the_old_file_whole(self):
        before = self.old.read_bytes()
        with mock.patch.object(upgrade.os, "replace", side_effect=PermissionError(13, "Access is denied")) as rep:
            res = upgrade.replace_old_copy(self.old, me=self.me, tries=3, pause=0)
        self.assertEqual(rep.call_count, 3)
        self.assertFalse(res["ok"])
        self.assertEqual(res["why"], "error")
        self.assertIn("Access is denied", res["error"])
        self.assertEqual(self.old.read_bytes(), before)
        self.assertFalse(self.old.with_name("GameHub.exe.new").exists())

    def test_other_errors_stop_at_once(self):
        with mock.patch.object(upgrade.os, "replace", side_effect=OSError(28, "No space left")) as rep:
            res = upgrade.replace_old_copy(self.old, me=self.me, tries=5, pause=0)
        self.assertEqual(rep.call_count, 1)
        self.assertEqual(res["why"], "error")

    def test_never_touches_other_programs(self):
        python = fake_exe(self.tmp / "Python" / "python.exe", b"py")
        other = fake_exe(self.tmp / "x" / "Other.exe", b"other", gamehub=False)
        for target in (python, other):
            before = target.read_bytes()
            self.assertEqual(upgrade.replace_old_copy(target, me=self.me, pause=0)["why"], "not-gamehub")
            self.assertEqual(target.read_bytes(), before)
        # ...and doesn't copy itself anywhere when it isn't a built GameHub.exe (running from source)
        before = self.old.read_bytes()
        self.assertEqual(upgrade.replace_old_copy(self.old, me=Path(sys.executable))["why"], "not-gamehub")
        self.assertEqual(self.old.read_bytes(), before)

    def test_nothing_to_do(self):
        self.assertEqual(upgrade.replace_old_copy(None, me=self.me)["why"], "unknown")
        self.assertEqual(upgrade.replace_old_copy(self.me, me=self.me)["why"], "same")
        self.assertEqual(upgrade.replace_old_copy(str(self.me), me=self.me)["why"], "same")


class FinishTest(Base):
    def test_messages(self):
        old = {"version": "2.0.0"}
        ok = upgrade.message(old, {"ok": True, "path": "C:\\Games\\GameHub.exe"})
        self.assertTrue(ok["ok"])
        self.assertIn(f"Updated to Game Hub {VERSION}", ok["message"])
        bad = upgrade.message(old, {"ok": False, "why": "error", "path": "C:\\Games\\GameHub.exe", "error": "x"})
        self.assertFalse(bad["ok"])
        self.assertIn("C:\\Games\\GameHub.exe", bad["message"])
        for why in ("unknown", "same", "not-gamehub", "source"):
            self.assertEqual(upgrade.message(old, {"ok": False, "why": why})["message"],
                             f"Closed Game Hub 2.0.0 and opened {VERSION}.")

    def test_finish_from_source_only_says_so(self):
        hub = types.SimpleNamespace(upgrade=None)
        upgrade.finish(hub, {"version": "2.0.0", "path": sys.executable})
        self.assertEqual(hub.upgrade["message"], f"Closed Game Hub 2.0.0 and opened {VERSION}.")
        self.assertTrue(hub.upgrade["ok"])
        self.assertAlmostEqual(hub.upgrade["at"], time.time(), delta=5)

    def test_finish_in_the_exe_replaces_and_keeps_start_with_windows(self):
        old = fake_exe(self.tmp / "Games" / "GameHub.exe", b"old")
        me = fake_exe(self.tmp / "Downloads" / "GameHub.exe", b"new")
        hub = types.SimpleNamespace(upgrade=None)
        with mock.patch.object(upgrade, "IS_WIN", True), mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", str(me)), mock.patch.object(system, "point_autostart_at") as pa:
            upgrade.finish(hub, {"version": "2.0.0", "path": str(old)})
        pa.assert_called_once_with(str(old))
        self.assertTrue(hub.upgrade["ok"])
        self.assertIn("old copy was replaced", hub.upgrade["message"])
        self.assertEqual(old.read_bytes(), me.read_bytes())

    def test_finish_when_windows_says_no(self):
        old = fake_exe(self.tmp / "Games" / "GameHub.exe", b"old")
        me = fake_exe(self.tmp / "Downloads" / "GameHub.exe", b"new")
        hub = types.SimpleNamespace(upgrade=None)
        with mock.patch.object(upgrade, "IS_WIN", True), mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", str(me)), mock.patch.object(system, "point_autostart_at") as pa, \
                mock.patch.object(upgrade, "replace_old_copy",
                                  return_value={"ok": False, "why": "error", "path": str(old), "error": "denied"}):
            upgrade.finish(hub, {"version": "2.0.0", "path": str(old)})
        pa.assert_not_called()
        self.assertFalse(hub.upgrade["ok"])
        self.assertIn(str(old), hub.upgrade["message"])

    def test_status_tells_the_window_for_a_while(self):
        lib = self.library(demo=True)
        hub = Hub(lib, Settings(None), cache=self.tmp / "cache")
        self.assertNotIn("upgrade", hub.status())
        hub.upgrade = {"ok": True, "message": "Updated.", "at": time.time()}
        self.assertEqual(hub.status()["upgrade"], {"ok": True, "message": "Updated."})
        hub.upgrade["at"] = time.time() - 601
        self.assertNotIn("upgrade", hub.status())

    def test_start_command_for_another_file(self):
        self.assertEqual(system.start_command("C:\\Games\\GameHub.exe"), '"C:\\Games\\GameHub.exe" --tray')


class StaleWindowTest(unittest.TestCase):
    """The old copy's window is closed only if its browser runs with Game Hub's own profile."""

    def test_only_game_hub_windows_are_closed(self):
        import ctypes
        from ctypes import wintypes
        from hub import window

        owners = {1: 100, 2: 200, 3: 0}

        def owner(hwnd, ref):
            ref._obj.value = owners[hwnd]
            return 1

        u = types.SimpleNamespace(GetWindowThreadProcessId=mock.Mock(side_effect=owner),
                                  PostMessageW=mock.Mock(return_value=1), IsWindow=mock.Mock(return_value=1))
        lines = {100: '"C:\\Program Files\\msedge.exe" --app=http://127.0.0.1:47820/ '
                      '"--user-data-dir=C:\\Users\\A B\\AppData\\Local\\GameHub\\window"',
                 200: '"C:\\Program Files\\msedge.exe" --profile-directory=Default'}
        profile = "C:\\users\\a b\\appdata\\local\\gamehub\\window"     # Windows paths ignore case
        with mock.patch.object(window, "IS_WIN", True), \
                mock.patch.object(window, "_user32", return_value=(ctypes, wintypes, u, None)), \
                mock.patch.object(window, "_command_lines", return_value=lines) as cl:
            self.assertEqual(window.close_windows([1, 2, 3], profile), 1)
        cl.assert_called_once_with({100, 200})
        u.PostMessageW.assert_called_once_with(1, 0x0010, 0, 0)
        with mock.patch.object(window, "IS_WIN", True):
            self.assertEqual(window.close_windows([], profile), 0)

if __name__ == "__main__":
    unittest.main()
