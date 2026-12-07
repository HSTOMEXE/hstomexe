"""Playtime: notices when a game is running and adds up the time you play.

A game counts as running while any program inside its install folder runs (or a
program you named in Edit -> "Detect playing by"). This is passive: Game Hub only
reads the list of running programs, every 5 seconds.

When a session ends, Game Hub can also close the launchers that your Play click
opened (Settings -> Launchers), after a delay so they can sync your cloud saves.
"""
from __future__ import annotations

import os
import re
import threading
import time
from collections import defaultdict, deque

from . import procs
from .common import log, norm_path, read_json, write_json_atomic
from .launch import close_launcher, launcher_is_running
from .stores import LAUNCHERS

POLL = 5.0            # seconds between checks
GRACE = 15.0          # a game may vanish this long (e.g. restarting itself) without ending the session
MAX_STEP = 60.0       # longer gaps (PC asleep) don't count as playtime
LAUNCH_WINDOW = 300   # a game that starts within 5 minutes of a Play click was started by Game Hub
WATCH_LAUNCHERS = 180  # launchers that open in the first 3 minutes belong to the session
HISTORY = 10

# Folders too broad to stand for a single game.
BROAD = {"program files", "program files (x86)", "windows", "users", "programdata", "xboxgames", "games",
         "riot games", "steamlibrary", "steam", "steamapps", "common", "epic games", "gog games", "gog galaxy",
         "ea games", "origin games", "ubisoft", "ubisoft game launcher", "windowsapps", "rockstar games",
         "battle.net", "amazon games", "desktop", "downloads", "documents"}


def trackable_dir(path) -> str | None:
    """A game folder to match running programs against, or None if it's too broad."""
    n = norm_path(path)
    if not n:
        return None
    parts = [p for p in re.split(r"[\\/]+", os.path.splitdrive(n)[1]) if p]
    if parts and re.fullmatch(r"[a-zA-Z]:", parts[0]):
        parts = parts[1:]          # a Windows drive letter
    if not parts or parts[-1].lower() in BROAD:
        return None
    return n + os.sep


class Tracker:
    def __init__(self, library, settings, state_file=None, clock=time.time, snapshot=procs.snapshot):
        self.lib = library
        self.settings = settings
        self.state_file = state_file
        self.clock = clock
        self.snapshot = snapshot
        self.lock = threading.RLock()
        self.sessions: dict = {}       # gid -> session
        self.launches: dict = {}       # gid -> {"t", "pre", "profile"} for recent Play clicks
        self.pending_close: list = []  # [{"due", "launchers", "game"}]
        self.events = deque(maxlen=30)
        self.fake: dict = {}           # demo mode: gid -> until
        self.skip_self = True          # Game Hub itself never counts as a game
        self.last_poll = None
        self._saved = 0.0
        self._stop = threading.Event()
        self._load()

    # ---- persistence: a crash or restart while playing doesn't lose the session ----
    def _load(self):
        st = read_json(self.state_file, {}) if self.state_file else {}
        if not isinstance(st, dict):
            return
        for gid, s in (st.get("sessions") or {}).items():
            if isinstance(s, dict) and "start" in s:
                s["opened"] = set(s.get("opened") or [])
                s["pre"] = set(s["pre"]) if s.get("pre") is not None else None
                self.sessions[gid] = s
        for p in st.get("pending_close") or []:
            p["launchers"] = set(p.get("launchers") or [])
            self.pending_close.append(p)

    def save(self):
        if not self.state_file:
            return
        with self.lock:
            data = {
                "sessions": {g: {**s, "opened": sorted(s["opened"]),
                                 "pre": sorted(s["pre"]) if s.get("pre") is not None else None}
                             for g, s in self.sessions.items()},
                "pending_close": [{**p, "launchers": sorted(p["launchers"])} for p in self.pending_close],
                "saved": self.clock(),
            }
        try:
            write_json_atomic(self.state_file, data, indent=None)
        except OSError:
            log.exception("Couldn't save play sessions")
        self._saved = self.clock()

    # ---- what counts as which game ----
    def index(self):
        dirs, exes = [], {}
        overrides = self.lib.store.data["overrides"]
        launcher_dirs = [trackable_dir(os.path.dirname(v["exe"])) for v in self.lib.launchers.values()
                         if v.get("exe")]
        launcher_dirs = [d for d in launcher_dirs if d]
        for g in self.lib.all_games():
            how = (overrides.get(g["id"], {}).get("track") or "").strip().strip('"')
            if how:
                if re.search(r"[\\/]", how):
                    d = norm_path(how)
                    if d:
                        dirs.append((d + os.sep, g["id"]))
                else:
                    exes[how.lower()] = g["id"]
                continue
            if g["launcher"] == "custom" and g["launch"].get("type") != "exe":
                continue   # a shortcut's folder (e.g. the Desktop) says nothing about the game
            d = trackable_dir(g.get("install_dir"))
            if not d or any(ld.startswith(d) for ld in launcher_dirs):
                continue   # the launcher lives inside that folder: can't tell them apart
            dirs.append((d, g["id"]))
        dirs.sort(key=lambda x: len(x[0]), reverse=True)
        return dirs, exes

    def how(self, gid) -> dict:
        """How a game is detected, in words (for Inspect)."""
        dirs, exes = self.index()
        for name, g in exes.items():
            if g == gid:
                return {"how": "program", "target": name}
        for d, g in dirs:
            if g == gid:
                return {"how": "folder", "target": d}
        return {"how": "off", "target": ""}

    def match(self, plist, index=None) -> dict:
        dirs, exes = index or self.index()
        found = defaultdict(list)
        own = os.getpid() if self.skip_self else None
        for p in plist:
            if p.pid == own:
                continue
            gid = exes.get(p.name.lower())
            if not gid and p.path:
                np = norm_path(p.path)
                for prefix, g in dirs:
                    if np.startswith(prefix):
                        gid = g
                        break
            if gid:
                found[gid].append(p)
        now = self.clock()
        for gid, until in list(self.fake.items()):
            if now < until:
                found[gid].append(procs.Proc(0, "demo.exe", None))
            else:
                del self.fake[gid]
        return found

    # ---- events from the app ----
    def note_launch(self, gid: str, pre_running: set, profile: str = ""):
        with self.lock:
            self.launches[gid] = {"t": self.clock(), "pre": set(pre_running), "profile": profile}

    def simulate(self, gid: str, seconds: float, started_ago: float = 0.0):
        """Demo mode: pretend a game runs for a while."""
        now = self.clock()
        with self.lock:
            self.fake[gid] = now + seconds
            if started_ago:
                self.sessions[gid] = {"start": now - started_ago, "last_seen": now, "played": started_ago,
                                      "hub": False, "pre": None, "opened": set(), "profile": "", "exe": "demo.exe",
                                      "pids": []}

    def busy(self) -> bool:
        return bool(self.sessions)

    def playing(self) -> dict:
        with self.lock:
            return {g: {"start": s["start"], "seconds": int(s["played"]), "profile": s.get("profile", "")}
                    for g, s in self.sessions.items()}

    def session(self, gid):
        with self.lock:
            s = self.sessions.get(gid)
            return dict(s, opened=sorted(s["opened"]), pre=None) if s else None

    # ---- the check every few seconds ----
    def poll(self):
        now = self.clock()
        if not self.settings.get("track_playtime") and not self.fake:
            with self.lock:
                for gid in list(self.sessions):
                    self._end(gid, now)
                self._closes(now)
            return
        plist = self.snapshot(1.0)
        found = self.match(plist)
        names = {p.name.lower() for p in plist}
        running = {k for k in LAUNCHERS if k != "custom" and launcher_is_running(k, names)}
        with self.lock:
            self.last_poll = now
            for gid, pl in found.items():
                s = self.sessions.get(gid)
                if s is None:
                    s = self._start(gid, now)
                else:
                    step = now - s["last_seen"]
                    if 0 < step <= MAX_STEP:
                        s["played"] += step
                    s["last_seen"] = now
                s["pids"] = sorted({p.pid for p in pl})[:12]
                s["exe"] = next((p.path for p in pl if p.path), pl[0].name)
                if s["hub"] and s.get("pre") is not None and now - s["start"] < WATCH_LAUNCHERS:
                    s["opened"] |= running - s["pre"]
            for gid in [g for g, s in self.sessions.items() if g not in found and now - s["last_seen"] > GRACE]:
                self._end(gid, now)
            for gid in [g for g, l in self.launches.items() if now - l["t"] > LAUNCH_WINDOW]:
                del self.launches[gid]
            self._closes(now, running)
        if self.sessions and now - self._saved > 60:
            self.save()

    def _start(self, gid, now):
        launch = self.launches.pop(gid, None)
        hub = bool(launch and now - launch["t"] < LAUNCH_WINDOW)
        s = {"start": now, "last_seen": now, "played": 0.0, "hub": hub,
             "pre": launch["pre"] if hub else None, "opened": set(),
             "profile": launch["profile"] if hub else "", "exe": "", "pids": []}
        self.sessions[gid] = s
        if not hub:
            self.lib.record_play_started(gid, now)   # started outside Game Hub: still count it
        self.events.append({"t": now, "game": gid, "event": "started", "via_hub": hub})
        log.info("Playing %s (started %s Game Hub)", gid, "by" if hub else "outside")
        self.save()
        return s

    def _end(self, gid, now):
        s = self.sessions.pop(gid)
        end = s["last_seen"]
        self.lib.record_session(gid, s["start"], end, s["played"], s.get("profile", ""))
        self.events.append({"t": now, "game": gid, "event": "ended", "seconds": int(s["played"])})
        log.info("Stopped playing %s after %d s", gid, s["played"])
        if self.settings.get("auto_close") and s["hub"] and s["opened"]:
            allowed = set(self.settings.get("auto_close_launchers") or [])
            close = {k for k in s["opened"] if k in allowed}
            if close:
                delay = float(self.settings.get("auto_close_delay") or 0)
                self.pending_close.append({"due": now + delay, "launchers": close, "game": gid})
        self.save()

    def _closes(self, now, running=None):
        """Close launchers once their delay is over and nobody is playing anymore."""
        if not self.pending_close or self.sessions:
            return
        due = [p for p in self.pending_close if p["due"] <= now]
        if not due:
            return
        self.pending_close = [p for p in self.pending_close if p["due"] > now]
        keys = set().union(*(p["launchers"] for p in due))
        if running is not None:
            keys &= running
        allowed = set(self.settings.get("auto_close_launchers") or [])
        keys = sorted(k for k in keys if k in allowed)
        if not keys or not self.settings.get("auto_close"):
            self.save()
            return
        self.events.append({"t": now, "event": "auto-close", "launchers": keys})

        def work():
            for k in keys:
                try:
                    if not self.lib.demo:
                        close_launcher(k, self.lib.launchers)
                    log.info("Closed %s after playing", LAUNCHERS[k]["name"])
                except Exception:
                    log.exception("Auto-closing %s failed", k)
        threading.Thread(target=work, name="auto-close", daemon=True).start()
        self.save()

    # ---- background loop ----
    def run(self):
        while not self._stop.wait(POLL):
            try:
                self.poll()
            except Exception:
                log.exception("Playtime check failed")

    def start(self):
        threading.Thread(target=self.run, name="tracker", daemon=True).start()

    def stop(self):
        self._stop.set()
        self.save()
