"""Game info for a game's page: what it's about, who made it, genres, release date and screenshots.

It comes from the game's Steam store page (no account or key needed). Games from other launchers are
matched to their Steam store page by name, the same way artwork is. Answers are kept on disk and asked
again after a month, so each game costs one small request now and then.
"""
from __future__ import annotations

import re
import threading
import time
import urllib.parse
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

from .art import NotFound
from .common import log, norm_title, read_json, write_json_atomic

STORE = "https://store.steampowered.com/api/appdetails?{q}"
KEEP = 30 * 86400            # ask again after a month
RETRY_MISSING = 7 * 86400    # a game the Steam store doesn't know: ask again in a week
MAX_SHOTS = 8
MAX_ABOUT = 2400
IMAGE_HOSTS = (".steamstatic.com", ".akamaihd.net", ".steampowered.com")
FEATURES = ("Single-player", "Multi-player", "Online PvP", "PvP", "Online Co-op", "Co-op",
            "Cross-Platform Multiplayer", "MMO", "Shared/Split Screen", "Full controller support",
            "Partial Controller Support", "Remote Play Together")


def image_url_ok(url) -> bool:
    """Only pictures from Steam's own servers are fetched (Game Hub is no general-purpose proxy)."""
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(host.endswith(h) for h in IMAGE_HOSTS)


class _Text(HTMLParser):
    PARA = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "blockquote"}
    LINE = {"br", "div"}
    SKIP = {"script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.PARA:
            self.parts.append("\n\n")
        elif tag in self.LINE:
            self.parts.append("\n")
        elif tag == "li":
            self.parts.append("\n• ")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in self.PARA:
            self.parts.append("\n\n")
        elif tag == "div":
            self.parts.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.parts.append(d)


def html_text(markup: str, limit: int = MAX_ABOUT) -> str:
    """Store-page HTML as plain text: paragraphs separated by a blank line."""
    p = _Text()
    try:
        p.feed(str(markup or ""))
        p.close()
    except Exception:          # malformed markup: whatever was read so far is fine
        pass
    text = re.sub(r"[ \t\r\f\v\xa0]+", " ", "".join(p.parts))
    paras = [re.sub(r"\s*\n\s*", "\n", block).strip() for block in re.split(r"\n\s*\n", text)]
    text = "\n\n".join(x for x in paras if x)
    if len(text) > limit:
        cut = text[:limit]
        end = max(cut.rfind(". "), cut.rfind(".\n"))
        text = (cut[:end + 1] if end > limit * 0.6 else cut.rsplit(" ", 1)[0] + "…").strip()
    return text


def _names(items) -> list:
    out = []
    for it in items or []:
        name = it.get("description") if isinstance(it, dict) else it
        name = re.sub(r"\s+", " ", str(name or "")).strip()
        if name and name not in out:
            out.append(name)
    return out


def _rating(d: dict) -> str:
    ratings = d.get("ratings") if isinstance(d.get("ratings"), dict) else {}
    pegi = (ratings.get("pegi") or {}).get("rating") if isinstance(ratings.get("pegi"), dict) else None
    if pegi and str(pegi).isdigit():
        return f"PEGI {pegi}"
    esrb = (ratings.get("esrb") or {}).get("rating") if isinstance(ratings.get("esrb"), dict) else None
    if esrb and re.fullmatch(r"[a-z0-9+]{1,4}", str(esrb), re.I):
        return f"ESRB {str(esrb).upper()}"
    try:
        age = int(str(d.get("required_age") or 0))
    except ValueError:
        age = 0
    return f"{age}+" if age > 0 else ""


def parse_appdetails(entry: dict, appid) -> dict:
    """The parts of a Steam store answer that a game's page shows."""
    if not isinstance(entry, dict) or not entry.get("success") or not isinstance(entry.get("data"), dict):
        return {"status": "none", "appid": appid}
    d = entry["data"]
    shots = []
    for s in d.get("screenshots") or []:
        if not isinstance(s, dict):
            continue
        thumb, full = s.get("path_thumbnail"), s.get("path_full")
        if image_url_ok(thumb) and image_url_ok(full):
            shots.append({"thumb": thumb, "full": full})
        if len(shots) >= MAX_SHOTS:
            break
    release = d.get("release_date") if isinstance(d.get("release_date"), dict) else {}
    meta = d.get("metacritic") if isinstance(d.get("metacritic"), dict) else {}
    about = html_text(d.get("about_the_game") or d.get("detailed_description") or "")
    summary = html_text(d.get("short_description") or "", 600)
    website = str(d.get("website") or "")
    background = d.get("background_raw") or d.get("background") or ""
    return {
        "status": "ok", "appid": appid, "name": str(d.get("name") or ""),
        "summary": summary or about[:600], "about": about if about != summary else "",
        "developers": _names(d.get("developers"))[:4], "publishers": _names(d.get("publishers"))[:4],
        "genres": _names(d.get("genres"))[:6],
        "features": [f for f in FEATURES if f in set(_names(d.get("categories")))][:6],
        "release": str(release.get("date") or ""), "coming_soon": bool(release.get("coming_soon")),
        "metacritic": meta.get("score") if isinstance(meta.get("score"), int) else None,
        "rating": _rating(d),
        "website": website if re.match(r"^https?://", website, re.I) else "",
        "shots": shots, "background": background if image_url_ok(background) else "",
    }


class Meta:
    def __init__(self, folder: Path, art, settings):
        self.file = Path(folder) / "meta.json"
        self.art = art
        self.settings = settings
        loaded = read_json(self.file, {})
        self.data: dict = loaded if isinstance(loaded, dict) else {}
        self.lock = threading.Lock()
        self.key_locks: dict = defaultdict(threading.Lock)

    def _save(self):
        with self.lock:
            snapshot = dict(self.data)
        try:
            write_json_atomic(self.file, snapshot, indent=None)
        except OSError:
            log.exception("Couldn't save game info")

    def cached_appid(self, game: dict, name: str):
        """The Steam store page a game was matched to, without asking the network."""
        if game.get("steam_appid"):
            return game["steam_appid"]
        return (self.art.ids.get("steam:" + norm_title(name)) or {}).get("id")

    def cached(self, game: dict, name: str) -> dict | None:
        appid = self.cached_appid(game, name)
        return self.data.get(str(appid)) if appid else None

    def get(self, game: dict, name: str) -> dict:
        if not self.settings.get("game_info"):
            return {"status": "off"}
        try:
            appid = self.art.steam_appid(game, name)
        except Exception as e:                 # offline or the store didn't answer: try again later
            log.info("Game info for %s: no store match yet (%s)", name, e)
            return {"status": "offline"}
        if not appid:
            return {"status": "none"}
        key = str(appid)
        with self.key_locks[key]:
            e = self.data.get(key)
            if e and time.time() - e.get("fetched", 0) < (KEEP if e.get("status") == "ok" else RETRY_MISSING):
                return e
            q = urllib.parse.urlencode({"appids": appid, "l": "english", "cc": "US"})
            try:
                raw = self.art._json(STORE.format(q=q))
            except NotFound:
                raw = {}
            except Exception as ex:
                log.info("Game info for %s failed: %s", name, ex)
                return e if e and e.get("status") == "ok" else {"status": "offline"}
            entry = parse_appdetails((raw or {}).get(key) if isinstance(raw, dict) else None, appid)
            entry["fetched"] = time.time()
            with self.lock:
                self.data[key] = entry
            self._save()
            return entry

    def shot_url(self, game: dict, name: str, n: int, size: str) -> str | None:
        e = self.cached(game, name)
        shots = (e or {}).get("shots") or []
        if size not in ("thumb", "full") or not 0 <= n < len(shots):
            return None
        url = shots[n].get(size)
        return url if image_url_ok(url) else None
