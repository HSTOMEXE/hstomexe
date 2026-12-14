"""Starting Game Hub: python gamehub.py [--demo] [--tray] [--list] [--self-test] ..."""
from __future__ import annotations

import argparse
import http.client
import json
import logging
import os
import sys
import threading
import time
from pathlib import Path

from . import APP_NAME, VERSION, system, upgrade
from .art import Art
from .common import ASSETS_DIR, IS_WIN, cache_dir, log, read_json
from .data import Settings, Store, data_dir
from .demo import demo_store, start_demo_session
from .library import Library
from .scan import scan_all
from .server import Hub, start_server
from .stores import LAUNCHERS
from .tracker import Tracker
from .window import allow_foreground, close_windows, find_windows

DEFAULT_PORT = 47820
WATCH_EVERY = 15.0


def _fix_std_streams():
    # A windowed exe has no console: give print() somewhere harmless to go.
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
        else:
            try:
                getattr(sys, name).reconfigure(errors="replace")
            except (AttributeError, ValueError):
                pass


def setup_logging(folder: Path, verbose: bool = False):
    handlers = [logging.StreamHandler(sys.stderr)]
    try:
        handlers.append(logging.FileHandler(folder / "gamehub.log", mode="w", encoding="utf-8"))
    except OSError:
        pass
    handlers[0].setLevel(logging.DEBUG if verbose else logging.WARNING)
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(threadName)s %(message)s")


def signal_running_instance(cache: Path, show: bool) -> bool:
    """If Game Hub is already running, ask it to show its window instead of starting twice."""
    info = read_json(cache / "instance.json")
    try:
        port, token = int(info["port"]), str(info["token"])
    except (TypeError, ValueError, KeyError):
        return False
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        c.request("POST", "/api/show" if show else "/api/heartbeat", body=b"{}", headers={
            "Host": f"127.0.0.1:{port}", "X-Hub-Token": token, "Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        return r.status == 200
    except OSError:
        return False


def background(library: Library, cached: bool, hub: Hub):
    """Full scan shortly after start (the cached list is already on screen), then watch for changes."""
    time.sleep(1.5 if cached else 0)
    library.scan()
    while not hub.quitting.is_set():
        time.sleep(WATCH_EVERY)
        try:
            library.watch_once()
            library.art.flush()
        except Exception:
            log.exception("Watching for changes failed")


def watchdog(hub: Hub):
    while True:
        time.sleep(2)
        try:
            hub.maybe_tray_hint()
        except Exception:
            log.exception("Tray hint failed")
        if hub.should_exit():
            log.info("Exiting (%s)", "quit" if hub.quitting.is_set() else "all windows closed")
            hub.quit()
            return


def finish_upgrade(hub: Hub, old: dict, stale: list, cache: Path):
    """After taking over from an older Game Hub: close its leftover window, replace its file."""
    if stale:
        time.sleep(2)                    # the new window first, so the browser doesn't close with the old one
        try:
            log.info("Closed %d window(s) of Game Hub %s", close_windows(stale, cache / "window"), old["version"])
        except Exception:
            log.exception("Couldn't close the old window")
    try:
        upgrade.finish(hub, old)
    except Exception:
        log.exception("Replacing the old Game Hub failed")


def start_tray(hub: Hub, library: Library, settings: Settings):
    from .tray import Tray

    def play(gid):
        try:
            library.launch(gid)
        except Exception:
            log.exception("Starting %s from the tray failed", gid)

    tray = Tray(f"{APP_NAME}", ASSETS_DIR / "icon.ico", on_open=hub.open_window, on_quit=hub.quit,
                on_play=play, recent=library.recent, hotkey=bool(settings.get("hotkey")),
                autostart_get=system.autostart_enabled, autostart_set=system.set_autostart)
    if tray.start():
        hub.tray = tray
        return tray
    log.warning("No tray icon: %s", tray.error)
    hub.tray = tray if tray.hwnd else None
    return tray


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gamehub", description=f"{APP_NAME}: one app for all your game launchers.")
    ap.add_argument("--demo", action="store_true", help="show a sample library (nothing is launched)")
    ap.add_argument("--tray", action="store_true", help="start in the tray without opening a window")
    ap.add_argument("--list", action="store_true", help="print the games found and exit")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT, help="local port (default %(default)s)")
    ap.add_argument("--no-window", action="store_true", help="don't open a window, just print the address")
    ap.add_argument("--stay-open", action="store_true", help="keep running after the last window closes")
    ap.add_argument("--self-test", action="store_true", help="check everything works and print a JSON report")
    ap.add_argument("--out", help="with --self-test: also write the report to this file")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    _fix_std_streams()
    cache = cache_dir()
    setup_logging(cache, args.verbose)

    if args.self_test:
        from .selftest import self_test
        return self_test(args.out)
    if args.list:
        res = scan_all()
        for g in sorted(res["games"], key=lambda g: (g["launcher"], g["name"].lower())):
            print(f"{LAUNCHERS[g['launcher']]['name']:<16} {g['name']}")
        print(f"\n{len(res['games'])} games.", *(f"\n! {e}" for e in res["errors"]))
        return 0
    old, stale = None, []
    if not args.demo:
        allow_foreground()
        old = upgrade.find_older(cache)       # an older Game Hub is running: this one replaces it
        if old:
            log.info("Game Hub %s is running (%s); %s takes over", old["version"], old["path"], VERSION)
            if upgrade.ask_to_quit(old):
                stale = find_windows()        # its window stays open saying it stopped; closed below
            else:
                old = None
        if not old and signal_running_instance(cache, show=not args.tray):
            return 0

    if args.demo:
        settings = Settings(None)
        store = Store(None, initial=demo_store())
    else:
        ddir = data_dir()
        settings = Settings(ddir / "settings.json")
        store = Store(ddir / "library.json")
    library = Library(store, settings, cache=cache, demo=args.demo, art=Art(cache / "art", settings))
    tracker = Tracker(library, settings, state_file=None if args.demo else cache / "sessions.json")
    library.tracker = tracker
    cached = library.load_cache()
    if args.demo:
        library.scan()
        start_demo_session(tracker)

    tray_mode = args.tray and IS_WIN
    hub = Hub(library, settings, cache=cache,
              auto_exit=not (args.stay_open or args.no_window or (args.tray and not IS_WIN)))
    server = start_server(hub, args.port)
    instance = cache / "instance.json"
    if not args.demo:
        instance.write_text(json.dumps({"port": server.server_address[1], "token": hub.token,
                                        "pid": os.getpid()}), "utf-8")
        system.refresh_autostart()
    tray = start_tray(hub, library, settings) if IS_WIN and not args.demo else None

    print(f"{APP_NAME} {VERSION} is running at {hub.url}  (Ctrl+C to quit)", flush=True)
    if not (args.no_window or args.tray) or (tray_mode and not (tray and tray.ok)):
        hub.open_window(new=bool(old))   # (also when --tray was asked for but the tray icon couldn't be shown)
    if old:
        threading.Thread(target=finish_upgrade, args=(hub, old, stale, cache), name="upgrade", daemon=True).start()
    if not args.demo:
        threading.Thread(target=background, args=(library, cached, hub), name="scan", daemon=True).start()
    tracker.start()
    threading.Thread(target=watchdog, args=(hub,), name="watchdog", daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        hub.quitting.set()
        server.server_close()
        tracker.stop()
        library.art.flush()
        if tray:
            tray.stop()
        if not args.demo:
            try:
                if json.loads(instance.read_text("utf-8")).get("pid") == os.getpid():
                    instance.unlink()
            except (OSError, ValueError):
                pass
    return 0
