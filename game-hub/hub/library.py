"""The library: every game found, plus what you added and changed, and the actions on them."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from collections import Counter, deque
from pathlib import Path

from . import VERSION, data, procs
from .art import Art
from .common import HubError, cache_dir, clean_name, config_root, log, make_game, read_json, write_json_atomic
from .launch import (close_launcher, describe_launch, launch_from_target, launcher_is_running, open_launcher,
                     open_path, open_uri, run_launch, run_script, run_script_async, script_env, with_profile)
from .meta import MAX_SHOTS, Meta
from .scan import ScanContext, fingerprint, launchers_with_games, merge, scan_adapters
from .stores import ADAPTERS, LAUNCHERS

ART_FIELDS = ("cover", "hero", "logo", "icon")
EDIT_FIELDS = ("name", "launch", "track", "before", "after", "profiles") + ART_FIELDS
CACHE_VERSION = 2


def custom_game(rec: dict) -> dict:
    spec = launch_from_target(rec.get("target", ""), rec.get("args", ""))
    folder = ""
    if spec["type"] in ("exe", "open") and os.path.exists(spec["target"]):
        folder = os.path.dirname(spec["target"])
    return make_game("custom", rec["id"].split(":", 1)[1], rec.get("name"), spec, folder, source="Added by you")


def _digest(obj) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


class Library:
    def __init__(self, store: data.Store, settings: data.Settings, cache: Path | None = None,
                 demo: bool = False, art: Art | None = None):
        self.store = store
        self.settings = settings
        self.cache = Path(cache) if cache else None
        self.demo = demo
        self.art = art or Art((self.cache or cache_dir()) / "art", settings)
        self.meta = Meta(self.art.dir, self.art, settings)
        self.games: list = []
        self.launchers: dict = {}
        self.results: dict = {}
        self.errors_by_key: dict = {}
        self.timings: dict = {}
        self.prints: dict = {}
        self.steam_root: str | None = None
        self.ctx: ScanContext | None = None
        self.scanned_at = 0.0
        self.from_cache = False
        self.scanning = False
        self.rev = 1
        self.tracker = None
        self.make_context = ScanContext      # tests swap in a fake registry and folders
        self.last_launch: dict = {}
        self.scripts: dict = {}
        self._watch_seen: dict = {}
        self._scan_lock = threading.Lock()
        self._ready = threading.Event()

    # ------------------------------------------------------------------
    # Scanning, with a cache so the library shows instantly at startup
    # ------------------------------------------------------------------
    def _cache_file(self) -> Path | None:
        return self.cache / "scan-cache.json" if self.cache and not self.demo else None

    def load_cache(self) -> bool:
        f = self._cache_file()
        c = read_json(f) if f else None
        if not isinstance(c, dict) or c.get("v") != CACHE_VERSION or not isinstance(c.get("results"), dict):
            return False
        self.results = c["results"]
        self.launchers = c.get("launchers") or {}
        self.errors_by_key = c.get("errors") or {}
        self.prints = c.get("prints") or {}
        self.timings = c.get("timings") or {}
        self.steam_root = c.get("steam_root")
        self.scanned_at = float(c.get("scanned_at") or 0)
        self.games = merge(self.results)
        self.from_cache = True
        self._ready.set()
        log.info("Loaded %d games from the scan cache", len(self.games))
        return True

    def _save_cache(self):
        f = self._cache_file()
        if not f:
            return
        try:
            write_json_atomic(f, {"v": CACHE_VERSION, "results": self.results, "launchers": self.launchers,
                                  "errors": self.errors_by_key, "prints": self.prints, "timings": self.timings,
                                  "steam_root": self.steam_root, "scanned_at": self.scanned_at}, indent=None)
        except OSError:
            log.exception("Couldn't save the scan cache")

    @property
    def errors(self) -> list:
        return list(self.errors_by_key.values())

    def scan(self, keys=None):
        """Look for games again: in every launcher, or only those in `keys`."""
        with self._scan_lock:
            self.scanning = True
            t0 = time.time()
            try:
                if self.demo:
                    from .demo import demo_library
                    res = demo_library()
                    results = {a.KEY: [g for g in res["games"] if g["launcher"] == a.KEY] for a in ADAPTERS}
                    errors, launchers, steam_root = {}, res["launchers"], None
                    timings = {}
                else:
                    ctx = self.make_context()
                    which = [a.KEY for a in ADAPTERS if keys is None or a.KEY in keys]
                    self.prints.update({k: fingerprint(ctx, k) for k in which})   # before: changes during the scan count
                    results, errors, timings = scan_adapters(ctx, which)
                    if keys is not None:
                        results = {**self.results, **results}
                        errors = {**{k: v for k, v in self.errors_by_key.items() if k not in which}, **errors}
                    self.ctx, launchers, steam_root = ctx, ctx.launchers, ctx.steam_root
                games = merge(results)
                launchers = launchers_with_games(launchers, games)
                changed = _digest([games, launchers]) != _digest([self.games, self.launchers])
                self.results, self.errors_by_key = results, errors
                self.timings.update(timings)
                self.games, self.launchers, self.steam_root = games, launchers, steam_root
                self.scanned_at = time.time()
                self.from_cache = False
                if changed:
                    self.rev += 1
                self._save_cache()
                log.info("Scan (%s) found %d games in %.1fs", "all" if keys is None else ",".join(keys),
                         len(games), time.time() - t0)
            except Exception as e:
                log.exception("Scan failed")
                self.errors_by_key = {**self.errors_by_key, "_scan": f"Scan failed: {e}"}
            finally:
                self.scanning = False
                self._ready.set()

    def watch_once(self) -> list:
        """Rescan the launchers whose files changed (an install, an uninstall). Cheap: file times only."""
        if self.demo or self.scanning or not self.ctx:
            return []
        if self.tracker and self.tracker.busy():
            return []      # a game is running: leave the disk alone
        ready = []
        for a in ADAPTERS:
            fp = fingerprint(self.ctx, a.KEY)
            if fp == self.prints.get(a.KEY):
                self._watch_seen.pop(a.KEY, None)
            elif self._watch_seen.get(a.KEY) == fp:
                ready.append(a.KEY)      # stopped changing: the install or update is done
            else:
                self._watch_seen[a.KEY] = fp
        if ready:
            for k in ready:
                self._watch_seen.pop(k, None)
            self.scan(ready)
        for f in (self.store, self.settings):
            if f.changed_on_disk():      # e.g. OneDrive brought in another PC's changes
                log.info("%s changed on disk, reloading", f.path)
                f.load()
                self.rev += 1
        return ready

    def wait_ready(self):
        if not self._ready.wait(180):
            raise HubError("Still scanning your launchers… try again in a moment.")

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------
    def all_games(self) -> list:
        return self.games + [custom_game(c) for c in self.store.data["custom"]]

    def get(self, gid) -> dict:
        self.wait_ready()
        for g in self.all_games():
            if g["id"] == gid:
                return g
        raise HubError("That game isn't in your library anymore. Try Rescan.")

    def override(self, gid) -> dict:
        return self.store.data["overrides"].get(gid, {})

    def display_name(self, g) -> str:
        return self.override(g["id"]).get("name") or g["name"]

    def effective_launch(self, g) -> dict:
        o = self.override(g["id"])
        return launch_from_target(o["launch"]) if o.get("launch") else g["launch"]

    def profiles(self, g) -> list:
        out = []
        if g.get("direct"):
            out.append({"id": "direct", "name": "Start directly (skip " + LAUNCHERS[g["launcher"]]["name"] + ")",
                        "launch": describe_launch(g["direct"]), "args": "", "builtin": True})
        out += [dict(p, builtin=False) for p in self.override(g["id"]).get("profiles") or []]
        return out

    def launch_spec(self, g, profile_id=None) -> tuple:
        spec = self.effective_launch(g)
        if not profile_id:
            return spec, ""
        if profile_id == "direct" and g.get("direct"):
            return dict(g["direct"]), "Start directly"
        for p in self.override(g["id"]).get("profiles") or []:
            if p.get("id") == profile_id:
                return with_profile(spec, g, p), p.get("name", "")
        raise HubError("That launch profile doesn't exist anymore.")

    def art_version(self, gid) -> str:
        o = self.override(gid)
        raw = "|".join(str(o.get(k, "")) for k in ART_FIELDS)
        return f"{self.art.version(gid)}.{hashlib.sha1(raw.encode()).hexdigest()[:6]}"

    def public_game(self, g) -> dict:
        s = self.store.data
        gid = g["id"]
        o = s["overrides"].get(gid, {})
        st = s["stats"].get(gid, {})
        return {
            "id": gid, "name": o.get("name") or g["name"], "original_name": g["name"],
            "launcher": g["launcher"], "install_dir": g.get("install_dir") or "",
            "steam_appid": g.get("steam_appid"),
            "favorite": gid in s["favorites"], "hidden": gid in s["hidden"], "custom": g["launcher"] == "custom",
            "last_played": st.get("last"), "plays": st.get("count", 0),
            "playtime": int(st.get("playtime", 0)), "sessions": st.get("sessions", 0),
            "launch_desc": describe_launch(self.effective_launch(g)), "default_launch": describe_launch(g["launch"]),
            "art_v": self.art_version(gid),
            "edits": {k: o.get(k, "") for k in ("launch", "track", "before", "after") + ART_FIELDS},
            "profiles": [{k: p.get(k) for k in ("id", "name", "launch", "args", "builtin")} for p in self.profiles(g)],
        }

    def game_detail(self, gid) -> dict:
        """One game for its page: what the grid has, plus recent sessions."""
        g = self.get(gid)
        with self.store.lock:
            out = self.public_game(g)
            out["history"] = list(self.store.data["stats"].get(gid, {}).get("history", []))
        out["found_in"] = g.get("source") or ""
        out["folder_exists"] = bool(out["install_dir"]) and os.path.isdir(out["install_dir"])
        return out

    def public_launchers(self) -> list:
        counts = Counter(g["launcher"] for g in self.all_games())
        out = []
        for key, d in LAUNCHERS.items():
            info = self.launchers.get(key, {})
            installed = counts[key] > 0 if key == "custom" else bool(info.get("installed") or counts[key])
            out.append({"key": key, "name": d["name"], "short": d["short"], "color": d["color"],
                        "installed": installed, "games": counts[key], "exe": info.get("exe") or ""})
        return out

    def snapshot(self, wait: bool = True) -> dict:
        if wait:
            self.wait_ready()
        with self.store.lock:
            games = [self.public_game(g) for g in self.all_games()]
        return {"games": games, "launchers": self.public_launchers(), "errors": self.errors,
                "scanned_at": self.scanned_at, "platform": sys.platform, "version": VERSION, "demo": self.demo,
                "rev": self.rev, "scanning": self.scanning, "from_cache": self.from_cache,
                "ready": self._ready.is_set()}

    def recent(self, n=6) -> list:
        stats = self.store.data["stats"]
        games = [g for g in self.all_games() if stats.get(g["id"], {}).get("last")
                 and g["id"] not in self.store.data["hidden"]]
        games.sort(key=lambda g: stats[g["id"]]["last"], reverse=True)
        return [(g["id"], self.display_name(g)) for g in games[:n]]

    # ------------------------------------------------------------------
    # Playing
    # ------------------------------------------------------------------
    def launch(self, gid, profile=None) -> dict:
        g = self.get(gid)
        spec, pname = self.launch_spec(g, profile)
        name = self.display_name(g)
        pre = {k for k, on in self.running().items() if on}
        ran = []
        try:
            if not self.demo:
                for cmd in (self.settings.get("script_before"), self.override(gid).get("before")):
                    if cmd:
                        res = run_script(cmd, script_env(g, name, "before", pname), self._script_log("before"))
                        res["event"] = "before"
                        ran.append(res)
                        self._note_script(gid, res)
                run_launch(spec, self.launchers)
        except HubError as e:
            self.last_launch[gid] = {"time": time.time(), "ok": False, "error": str(e), "how": describe_launch(spec),
                                     "profile": pname}
            raise
        now = time.time()
        self.last_launch[gid] = {"time": now, "ok": True, "how": describe_launch(spec), "profile": pname}
        with self.store.lock:
            st = self.store.data["stats"].setdefault(gid, {})
            st["last"] = now
            st["count"] = int(st.get("count", 0)) + 1
            self.store.save()
        if self.tracker:
            self.tracker.note_launch(gid, pre, pname)
            if self.demo:
                self.tracker.simulate(gid, 90)
        failed = [r["command"] for r in ran if not r["ok"]]
        return {"ok": True, "demo": self.demo, "last_played": st["last"], "plays": st["count"],
                "script_failed": failed}

    def _script_log(self, event) -> Path | None:
        return (self.cache / "scripts" / f"{event}.log") if self.cache else None

    def _note_script(self, gid, res):
        self.scripts.setdefault(gid, deque(maxlen=6)).append(res)

    def record_play_started(self, gid, t):
        """A game started outside Game Hub: it still counts as a play."""
        with self.store.lock:
            st = self.store.data["stats"].setdefault(gid, {})
            st["last"] = t
            st["count"] = int(st.get("count", 0)) + 1
            self.store.save()
        self.rev += 1

    def record_session(self, gid, start, end, played, profile=""):
        with self.store.lock:
            st = self.store.data["stats"].setdefault(gid, {})
            st["playtime"] = int(st.get("playtime", 0)) + int(played)
            st["sessions"] = int(st.get("sessions", 0)) + 1
            st["last"] = max(float(st.get("last") or 0), end)
            hist = st.setdefault("history", [])
            hist.insert(0, {"start": int(start), "end": int(end), "seconds": int(played)})
            del hist[10:]
            self.store.save()
        self.rev += 1
        if self.demo:
            return
        try:
            g = self.get(gid)
        except HubError:
            return
        name = self.display_name(g)
        for cmd in (self.settings.get("script_after"), self.override(gid).get("after")):
            if cmd:
                def done(res, gid=gid):
                    res["event"] = "after"
                    self._note_script(gid, res)
                run_script_async(cmd, script_env(g, name, "after", profile, played), self._script_log("after"), done)

    # ------------------------------------------------------------------
    # Your changes
    # ------------------------------------------------------------------
    def set_flag(self, list_name: str, gid, on: bool) -> dict:
        self.get(gid)
        with self.store.lock:
            items = self.store.data[list_name]
            if on and gid not in items:
                items.append(gid)
            elif not on and gid in items:
                items.remove(gid)
            self.store.save()
        return {"ok": True}

    def edit(self, gid, **fields) -> dict:
        g = self.get(gid)
        clean = {}
        for k, v in fields.items():
            if k not in EDIT_FIELDS or v is None:
                continue
            if k == "profiles":
                clean[k] = self._clean_profiles(v)
                continue
            v = str(v).strip()
            if k in ART_FIELDS:
                v = v.strip('"')
                if v and not re.match(r"^https?://", v, re.I) and not os.path.isfile(v) \
                        and not (self.demo and re.fullmatch(r"demo-shot:\d", v)):
                    raise HubError(f"Couldn't find that picture file ({k}).")
            elif k in ("before", "after"):
                if "\n" in v or len(v) > 2000:
                    raise HubError("A script must be a single command line (put longer scripts in a .bat file).")
            elif len(v) > 2000:
                raise HubError("That's too long.")
            if k == "name" and v == g["name"]:
                v = ""
            clean[k] = v
        with self.store.lock:
            o = self.store.data["overrides"].setdefault(gid, {})
            for k, v in clean.items():
                if v:
                    o[k] = v
                else:
                    o.pop(k, None)
            if not o:
                self.store.data["overrides"].pop(gid, None)
            self.store.save()
            return self.public_game(g)

    @staticmethod
    def _clean_profiles(items) -> list:
        if not isinstance(items, list) or len(items) > 12:
            raise HubError("Up to 12 launch profiles per game.")
        out = []
        for p in items:
            if not isinstance(p, dict):
                raise HubError("Bad launch profile.")
            name = clean_name(p.get("name"))[:60]
            launch = str(p.get("launch") or "").strip()[:1000]
            args = str(p.get("args") or "").strip()[:500]
            if not (launch or args):
                continue
            if not name:
                raise HubError("Give each launch profile a name.")
            pid = str(p.get("id") or "") if re.fullmatch(r"p[0-9a-f]{6,12}", str(p.get("id") or "")) else ""
            out.append({"id": pid or "p" + uuid.uuid4().hex[:8], "name": name, "launch": launch, "args": args})
        return out

    def add_custom(self, name, target, args="") -> dict:
        target = str(target or "").strip()
        if not target:
            raise HubError("Choose a game file, or paste a path or link.")
        spec = launch_from_target(target, args)
        if spec["type"] in ("exe", "open") and not spec["target"].lower().startswith("shell:") \
                and not os.path.exists(spec["target"]):
            raise HubError("Couldn't find that file. Check the path.")
        name = clean_name(name) or Path(spec["target"]).stem or spec["target"]
        rec = {"id": f"custom:{uuid.uuid4().hex[:10]}", "name": name, "target": target, "args": str(args or "").strip()}
        with self.store.lock:
            self.store.data["custom"].append(rec)
            self.store.save()
            return self.public_game(custom_game(rec))

    def remove_custom(self, gid) -> dict:
        with self.store.lock:
            d = self.store.data
            before = len(d["custom"])
            d["custom"] = [c for c in d["custom"] if c["id"] != gid]
            if len(d["custom"]) == before:
                raise HubError("Only games you added yourself can be removed.")
            for k in ("favorites", "hidden"):
                if gid in d[k]:
                    d[k].remove(gid)
            d["stats"].pop(gid, None)
            d["overrides"].pop(gid, None)
            self.store.save()
        return {"ok": True}

    # ------------------------------------------------------------------
    # Artwork
    # ------------------------------------------------------------------
    def art_file(self, gid, kind, auto: bool = False) -> str | None:
        """The picture to show; auto=True skips the user's own choice (for the "Default" wallpaper tile)."""
        try:
            g = self.get(gid)
        except HubError:
            return None
        override = None if auto else self.override(gid).get(kind)
        path, _src = self.art.resolve(g, kind, self.display_name(g), self.steam_root, override)
        return path

    def demo_svg(self, gid, kind) -> str | None:
        """Demo library only: drawn pictures for backgrounds and screenshots."""
        if not self.demo:
            return None
        from .demo import demo_shot_svg
        m = re.fullmatch(r"demo-shot:(\d)", self.override(gid).get("hero", "")) if kind == "hero" else None
        return demo_shot_svg(gid, int(m.group(1))) if m else None

    def refresh_art(self, gid=None) -> dict:
        if gid:
            self.get(gid)
        res = self.art.refresh(gid or None)
        self.rev += 1
        return res

    # ------------------------------------------------------------------
    # Game info and screenshots (from the Steam store)
    # ------------------------------------------------------------------
    def game_meta(self, gid) -> dict:
        g = self.get(gid)
        name = self.display_name(g)
        if self.demo and self.settings.get("game_info"):
            from .demo import demo_meta
            info = demo_meta(gid, name)
        else:
            info = self.meta.get(g, name)          # also says "off" when game info is turned off
        out = {k: v for k, v in info.items() if k not in ("shots", "fetched")}
        out["shots"] = len(info.get("shots") or [])
        out["wallpaper"] = self._wallpaper_choice(gid, info)
        return out

    def _wallpaper_choice(self, gid, info) -> str:
        hero = self.override(gid).get("hero", "")
        if not hero:
            return "default"
        for i, s in enumerate(info.get("shots") or []):
            if hero in (s.get("full"), f"demo-shot:{i}"):
                return f"shot:{i}"
        return "custom"

    def shot_file(self, gid, n, size) -> str | None:
        try:
            g = self.get(gid)
            n = int(n)
        except (HubError, ValueError):
            return None
        url = self.meta.shot_url(g, self.display_name(g), n, size)
        if not url:
            return None
        path, _src = self.art.remote(f"{gid}|shot{n}{size}", url)
        return path

    def set_wallpaper(self, gid, shot) -> dict:
        """Use one of the game's screenshots as its background, or go back to the usual one."""
        g = self.get(gid)
        value = ""
        if shot not in (None, "", "default"):
            try:
                n = int(shot)
            except (TypeError, ValueError):
                raise HubError("Bad screenshot.")
            if not 0 <= n < MAX_SHOTS:
                raise HubError("Bad screenshot.")
            if self.demo:
                value = f"demo-shot:{n}"
            else:
                value = self.meta.shot_url(g, self.display_name(g), n, "full") or ""
                if not value:
                    raise HubError("That screenshot isn't available anymore.")
        with self.store.lock:
            o = self.store.data["overrides"].setdefault(gid, {})
            if value:
                o["hero"] = value
            else:
                o.pop("hero", None)
            if not o:
                self.store.data["overrides"].pop(gid, None)
            self.store.save()
            return self.public_game(g)

    def store_page(self, gid) -> dict:
        g = self.get(gid)
        appid = self.meta.cached_appid(g, self.display_name(g))
        if not appid or not str(appid).isdigit():
            raise HubError("Game Hub doesn't know this game's store page.")
        if not self.demo:
            open_uri(f"steam://store/{int(appid)}")
        return {"ok": True}

    # ------------------------------------------------------------------
    # Launchers
    # ------------------------------------------------------------------
    def running(self) -> dict:
        if self.demo:
            return {k: k in ("steam", "battlenet", "riot") for k in LAUNCHERS if k != "custom"}
        names = procs.names()
        return {k: launcher_is_running(k, names) for k in LAUNCHERS if k != "custom"}

    def open_launcher(self, key) -> dict:
        if not self.demo:
            open_launcher(key, self.launchers)
        return {"ok": True}

    def close_launcher(self, key) -> dict:
        if not self.demo:
            close_launcher(key, self.launchers)
        return {"ok": True}

    def close_all(self) -> dict:
        running = self.running()
        closed = [k for k, on in running.items() if on and (self.launchers.get(k) or {}).get("installed")]
        if not self.demo:
            for k in closed:
                try:
                    close_launcher(k, self.launchers)
                except Exception:
                    log.exception("Closing %s failed", k)
        return {"ok": True, "closed": [LAUNCHERS[k]["name"] for k in closed]}

    def open_folder(self, gid) -> dict:
        d = self.get(gid).get("install_dir")
        if not d or not os.path.isdir(d):
            raise HubError("Couldn't find this game's folder.")
        open_path(d)
        return {"ok": True}

    # ------------------------------------------------------------------
    # Inspect: everything Game Hub knows about one game, for when something's off
    # ------------------------------------------------------------------
    def inspect(self, gid) -> dict:
        g = self.get(gid)
        o = self.override(gid)
        st = self.store.data["stats"].get(gid, {})
        info = self.launchers.get(g["launcher"], {})
        tracker = self.tracker
        matched = []
        how = {"how": "off", "target": ""}
        if tracker:
            how = tracker.how(gid)
            try:
                matched = [{"pid": p.pid, "name": p.name, "path": p.path or ""}
                           for p in tracker.match(procs.snapshot()).get(gid, [])][:12]
            except Exception as e:
                matched = [{"pid": 0, "name": f"(couldn't list programs: {e})", "path": ""}]
        return {
            "id": gid, "name": self.display_name(g), "launcher": LAUNCHERS[g["launcher"]]["name"],
            "found_in": g.get("source") or "", "install_dir": g.get("install_dir") or "",
            "install_dir_exists": bool(g.get("install_dir")) and os.path.isdir(g["install_dir"]),
            "launch": describe_launch(self.effective_launch(g)), "launch_spec": self.effective_launch(g),
            "default_launch": describe_launch(g["launch"]), "launch_overridden": bool(o.get("launch")),
            "launcher_program": info.get("exe") or "",
            "steam_appid": g.get("steam_appid"),
            "profiles": self.profiles(g),
            "tracking": {"enabled": bool(self.settings.get("track_playtime")), **how},
            "running_now": matched,
            "session": tracker.session(gid) if tracker else None,
            "last_launch": self.last_launch.get(gid),
            "scripts": list(self.scripts.get(gid, [])),
            "script_settings": {"before (all games)": self.settings.get("script_before"),
                                "after (all games)": self.settings.get("script_after"),
                                "before (this game)": o.get("before", ""), "after (this game)": o.get("after", "")},
            "stats": {k: st.get(k) for k in ("count", "playtime", "sessions", "last")},
            "history": st.get("history", []),
            "art": {k: self.art.sources.get(f"{gid}|{k}", "not loaded yet") for k in ART_FIELDS},
            "edits": o,
        }

    def diagnostics(self) -> dict:
        ddir = data.data_dir()
        counts = Counter(g["launcher"] for g in self.games)
        return {
            "version": VERSION, "platform": sys.platform, "python": sys.version.split()[0],
            "frozen": bool(getattr(sys, "frozen", False)), "demo": self.demo,
            "data_dir": str(self.store.path.parent if self.store.path else ddir),
            "default_data_dir": str(config_root()), "cache_dir": str(self.cache or ""),
            "log_file": str((self.cache / "gamehub.log") if self.cache else ""),
            "backups": data.backups(self.store.path.parent) if self.store.path else [],
            "scanned_at": self.scanned_at, "from_cache": self.from_cache,
            "launchers": {k: {"name": LAUNCHERS[k]["name"], "program": v.get("exe") or "",
                              "installed": v.get("installed"), "games": counts.get(k, 0),
                              "scan_seconds": self.timings.get(k), "error": self.errors_by_key.get(k, "")}
                          for k, v in self.launchers.items()},
            "artwork": {"steamgriddb_key": self.art.key_state if self.settings.get("sgdb_key") else "none",
                        "cache_entries": len(self.art.index)},
            "tracker": {"playing": self.tracker.playing() if self.tracker else {},
                        "recent_events": list(self.tracker.events)[-10:] if self.tracker else []},
        }

    # ------------------------------------------------------------------
    # Moving the data folder (e.g. into OneDrive)
    # ------------------------------------------------------------------
    def change_data_dir(self, path, mode="") -> dict:
        if path is None or str(path).strip() == "":
            folder = config_root()
        else:
            folder = data.check_folder(path)
        current = self.store.path.parent if self.store.path else data.data_dir()
        if data.same_folder(folder, current):
            raise HubError("Game Hub already keeps its data there.")
        if data.has_library(folder) and mode not in ("use", "replace"):
            return {"ok": False, "needs_choice": True, "path": str(folder)}
        keep_mine = mode != "use"
        self.store.relocate(folder, keep_mine)
        self.settings.relocate(folder, keep_mine)
        data.set_data_dir(None if data.same_folder(folder, config_root()) else folder)
        self.rev += 1
        log.info("Data folder is now %s (%s)", folder, "copied this PC's data" if keep_mine else "using what was there")
        return {"ok": True, "data_dir": str(folder)}
