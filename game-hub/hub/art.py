"""Artwork: covers (2:3), backgrounds (wide "heroes"), logos and icons.

Where pictures come from, in order:
  1. a picture you picked yourself (Edit)
  2. Steam's own library cache on this PC
  3. Steam's servers (Steam has art for most PC games, even ones bought elsewhere)
  4. SteamGridDB, if you entered a free API key in Settings
  5. for covers only: Steam's wide store header, shown in a widescreen layout
Downloads are kept in the cache folder, so each picture is only fetched once.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

from .common import USER_AGENT, clean_name, log, norm_title, read_json, write_json_atomic
from .stores import steam

KINDS = ("cover", "hero", "logo", "icon")
STEAM_NAMES = {"cover": ["library_600x900_2x.jpg", "library_600x900.jpg"], "hero": ["library_hero.jpg"],
               "logo": ["logo.png"], "header": ["header.jpg"]}
CDN = ("https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/{name}",
       "https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/{name}")
SGDB = "https://www.steamgriddb.com/api/v2"
SGDB_KIND = {"cover": "grids", "hero": "heroes", "logo": "logos", "icon": "icons"}
SGDB_FILTER = {"types": "static", "nsfw": "false", "humor": "false"}
RETRY_AFTER = 14 * 86400          # look again for pictures that weren't found, two weeks later
MAX_BYTES = 8 * 1024 * 1024
OFFLINE_PAUSE = 60                # after a connection error, skip that host for a minute


class NotFound(Exception):
    """The server answered: there's no such picture."""


class BadKey(Exception):
    """SteamGridDB refused the API key."""


def sniff(data: bytes) -> str | None:
    """The file type of an image, from its first bytes (never trust the server's word)."""
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:2] == b"BM":
        return ".bmp"
    if data[:4] == b"\x00\x00\x01\x00":
        return ".ico"
    return None


def http_get(url: str, headers: dict | None = None, timeout: float = 10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 401 and "steamgriddb.com" in url:
            raise BadKey() from e
        if e.code in (400, 403, 404, 410):
            raise NotFound() from e
        raise
    if len(data) > MAX_BYTES:
        raise NotFound("image too large")
    return data


def best_match(name: str, items: list, key: str = "name", threshold: float = 0.82):
    target = norm_title(name)
    best, best_score = None, 0.0
    for it in items:
        score = difflib.SequenceMatcher(None, target, norm_title(it.get(key, ""))).ratio()
        if score > best_score:
            best, best_score = it, score
    return best if best is not None and best_score >= threshold else None


def best_steam_match(name: str, items: list) -> int | None:
    best = best_match(name, [it for it in items if it.get("type", "app") == "app"])
    return int(best["id"]) if best else None


class Art:
    def __init__(self, folder: Path, settings, fetch=http_get):
        self.dir = Path(folder)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.settings = settings
        self.fetch = fetch
        self.index = read_json(self.dir / "index.json", {}) or {}
        self.ids = read_json(self.dir / "ids.json", {}) or {}
        self.epoch = int(self.index.pop("_epoch", 0) or 0)
        bumps = self.index.pop("_bumps", None)
        self.bumps = {str(k): int(v) for k, v in bumps.items()} if isinstance(bumps, dict) else {}
        self.lock = threading.Lock()
        self.key_locks: dict = defaultdict(threading.Lock)
        self.net = threading.Semaphore(4)
        self.key_state = "unknown"        # "ok" | "bad" | "unknown"
        self.sources: dict = {}           # "gid|kind" -> where the picture came from (for Inspect)
        self.down: dict = {}              # host -> time until which it's treated as unreachable
        self._dirty = False
        self._saved = 0.0

    # ---- bookkeeping ----
    def _mark(self):
        self._dirty = True
        if time.time() - self._saved > 3:
            self.flush()

    def flush(self):
        with self.lock:
            if not self._dirty:
                return
            self._dirty = False
            self._saved = time.time()
            idx = dict(self.index)
            idx["_epoch"] = self.epoch
            idx["_bumps"] = dict(self.bumps)
            ids = dict(self.ids)
        try:
            write_json_atomic(self.dir / "index.json", idx, indent=None)
            write_json_atomic(self.dir / "ids.json", ids, indent=None)
        except OSError:
            log.exception("Couldn't save the artwork index")

    def refresh(self, gid: str | None = None) -> dict:
        """Forget pictures that weren't found (all games), or everything for one game."""
        removed = 0
        with self.lock:
            for k in list(self.index):
                e = self.index[k]
                if gid is None and e.get("file"):
                    continue
                if gid is not None and not k.startswith(gid + "|"):
                    continue
                if e.get("file"):
                    try:
                        (self.dir / e["file"]).unlink()
                    except OSError:
                        pass
                del self.index[k]
                removed += 1
            if gid is None:
                self.ids = {k: v for k, v in self.ids.items() if v.get("id") is not None}
                self.epoch += 1              # every picture may change (e.g. a new SteamGridDB key)
            else:
                self.bumps[gid] = self.bumps.get(gid, 0) + 1   # only this game's pictures change
            self._dirty = True
        self.flush()
        return {"ok": True, "forgotten": removed}

    def version(self, gid: str) -> str:
        """Part of each picture's URL: changes when the picture may have changed, so the window reloads it."""
        return f"{self.epoch}.{self.bumps.get(gid, 0)}"

    def remote(self, ikey: str, url: str, label: str = "Steam") -> tuple:
        """A picture from a known web address (screenshots, profile pictures), kept on disk like artwork."""
        return self._cached(ikey, "url:" + url, [(label, lambda: self._get(url))])

    # ---- lookups ----
    def _get(self, url: str, headers: dict | None = None) -> bytes:
        host = urllib.parse.urlsplit(url).hostname or ""
        if self.down.get(host, 0) > time.time():
            raise OSError(f"{host} couldn't be reached a moment ago")    # offline: don't wait on every picture
        try:
            with self.net:
                return self.fetch(url, headers)
        except (NotFound, BadKey):
            raise
        except Exception:
            self.down[host] = time.time() + OFFLINE_PAUSE
            raise

    def _json(self, url: str, headers: dict | None = None) -> dict:
        return json.loads(self._get(url, headers).decode("utf-8", "replace"))

    def _remember_id(self, key: str, find):
        e = self.ids.get(key)
        if e and (e.get("id") is not None or time.time() - e.get("t", 0) < RETRY_AFTER):
            return e.get("id")
        value = find()      # network errors propagate: try again next time
        with self.lock:
            self.ids[key] = {"id": value, "t": time.time()}
            self._dirty = True
        return value

    def steam_appid(self, game: dict, name: str):
        if game.get("steam_appid"):
            return game["steam_appid"]
        key = norm_title(name)
        if not key:
            return None

        def find():
            q = urllib.parse.urlencode({"term": clean_name(name), "l": "english", "cc": "US"})
            data = self._json(f"https://store.steampowered.com/api/storesearch/?{q}")
            return best_steam_match(name, data.get("items") or [])
        return self._remember_id("steam:" + key, find)

    def sgdb_image(self, game: dict, name: str, kind: str, appid) -> bytes:
        key = self.settings.get("sgdb_key")
        if not key:
            raise NotFound()
        auth = {"Authorization": f"Bearer {key}"}
        q = dict(SGDB_FILTER)
        if kind == "cover":
            q["dimensions"] = "600x900,342x482,660x930"
        try:
            if appid:
                path = f"{SGDB_KIND[kind]}/steam/{appid}"
            else:
                def find():
                    term = urllib.parse.quote(clean_name(name), safe="")
                    data = self._json(f"{SGDB}/search/autocomplete/{term}", auth)
                    best = best_match(name, data.get("data") or [], threshold=0.75)
                    return best and best.get("id")
                sgdb_id = self._remember_id("sgdb:" + norm_title(name), find)
                if not sgdb_id:
                    raise NotFound()
                path = f"{SGDB_KIND[kind]}/game/{sgdb_id}"
            data = self._json(f"{SGDB}/{path}?{urllib.parse.urlencode(q)}", auth)
        except BadKey:
            self.key_state = "bad"
            raise
        self.key_state = "ok"
        items = [d for d in data.get("data") or [] if d.get("url")]
        if not items:
            raise NotFound()
        return self._get(items[0]["url"])

    def _steam_cdn(self, appid, names) -> bytes:
        if not appid:
            raise NotFound()
        for name in names:
            for pattern in CDN:
                try:
                    return self._get(pattern.format(appid=appid, name=name))
                except NotFound:
                    continue
        raise NotFound()

    # ---- the main entry ----
    def resolve(self, game: dict, kind: str, name: str, steam_root: str | None,
                override: str | None = None) -> tuple:
        """(file path or None, where it came from)."""
        if kind not in KINDS:
            return None, "unknown kind"
        gid = game["id"]
        ikey = f"{gid}|{kind}"
        if override:
            if re.match(r"^https?://", override, re.I):
                return self._cached(ikey, f"url:{override}", [("Your link", lambda: self._get(override))])
            if os.path.isfile(override):
                self.sources[ikey] = "Your file"
                return override, "Your file"
            return None, "Your picture file is missing"
        appid = game.get("steam_appid")
        if kind in STEAM_NAMES:
            local = steam.art_file(steam_root, appid, STEAM_NAMES[kind]) if appid else None
            if local:
                self.sources[ikey] = "Steam library cache"
                return local, "Steam library cache"

        memo = {}

        def matched_appid():   # looked up at most once per picture, and only if needed
            if "id" not in memo:
                memo["id"] = self.steam_appid(game, name)
            return memo["id"]

        sources = []
        if kind in STEAM_NAMES:
            sources.append(("Steam", lambda: self._steam_cdn(matched_appid(), STEAM_NAMES[kind])))
        sources.append(("SteamGridDB", lambda: self.sgdb_image(game, name, kind, matched_appid())))
        if kind == "cover":
            def header():
                appid2 = matched_appid()
                local = steam.art_file(steam_root, appid2, STEAM_NAMES["header"]) if appid2 else None
                if local:
                    with open(local, "rb") as f:
                        return f.read(MAX_BYTES)
                return self._steam_cdn(appid2, STEAM_NAMES["header"])
            sources.append(("Steam (wide header)", header))
        sig = "auto:" + ("k" if self.settings.get("sgdb_key") else "-")
        return self._cached(ikey, sig, sources)

    def _cached(self, ikey: str, sig: str, sources: list) -> tuple:
        with self.key_locks[ikey]:
            e = self.index.get(ikey)
            if e and e.get("sig") == sig:
                if e.get("file"):
                    p = self.dir / e["file"]
                    if p.is_file():
                        self.sources[ikey] = e.get("src", "")
                        return str(p), e.get("src", "")
                elif time.time() - e.get("t", 0) < RETRY_AFTER:
                    self.sources[ikey] = "Not found"
                    return None, "Not found"
            offline = False
            for label, fn in sources:
                try:
                    data = fn()
                except (NotFound, BadKey):
                    continue
                except Exception as ex:     # offline, timeout, server trouble: try again later
                    log.info("Artwork %s from %s failed: %s", ikey, label, ex)
                    offline = True
                    continue
                ext = sniff(data or b"")
                if not ext:
                    continue
                fname = hashlib.sha1(ikey.encode("utf-8")).hexdigest()[:20] + ext
                tmp = self.dir / (fname + ".tmp")
                tmp.write_bytes(data)
                os.replace(tmp, self.dir / fname)
                old = (e or {}).get("file")
                if old and old != fname:
                    try:
                        (self.dir / old).unlink()
                    except OSError:
                        pass
                with self.lock:
                    self.index[ikey] = {"file": fname, "src": label, "t": time.time(), "sig": sig}
                self.sources[ikey] = label
                self._mark()
                return str(self.dir / fname), label
            if offline:
                self.sources[ikey] = "Couldn't connect (will try again)"
                return None, "Couldn't connect"
            with self.lock:
                self.index[ikey] = {"file": None, "src": "Not found", "t": time.time(), "sig": sig}
            self.sources[ikey] = "Not found"
            self._mark()
            return None, "Not found"
