"""Your Steam friends: who's online and what they're playing, with their profile pictures.

Needs a free Steam Web API key (steamcommunity.com/dev/apikey), typed into Settings. The key stays in
Game Hub's settings and is only ever sent to Steam. Your Steam account is the one last signed in on this
PC (from Steam's loginusers.vdf), or the profile typed into Settings.

Steam only shares a friends list that is public, and a friend's game only when their game details are
public. Nothing here signs in to Steam or touches the Steam client.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .common import USER_AGENT, log, norm_title, read_text
from .stores.steam import parse_vdf

API = "https://api.steampowered.com"
LIST_EVERY = 600         # the friends list itself: every 10 minutes
STATUS_EVERY = 55        # who's online and what they play: about every minute, while the window asks
OFFLINE_PAUSE = 60
MAX_FRIENDS = 300
STEAMID = re.compile(r"^7656119\d{10}$")
KEY_RE = re.compile(r"^[0-9A-Fa-f]{32}$")
AVATAR_HOSTS = ("avatars.steamstatic.com", "avatars.akamai.steamstatic.com", "avatars.cloudflare.steamstatic.com",
                "avatars.fastly.steamstatic.com", "steamcdn-a.akamaihd.net", "cdn.akamai.steamstatic.com")
STATES = {0: "offline", 1: "online", 2: "busy", 3: "away", 4: "away", 5: "online", 6: "online"}
ORDER = {"playing": 0, "online": 1, "busy": 2, "away": 3, "offline": 4}


class ApiError(Exception):
    def __init__(self, code: int):
        super().__init__(f"Steam answered {code}")
        self.code = code


def api_get(url: str, timeout: float = 10) -> dict:
    """GET a Steam Web API URL. The URL holds the key, so it never goes into a message or the log."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read(4_000_000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise ApiError(e.code) from None
    return data if isinstance(data, dict) else {}


def parse_account(text) -> tuple | None:
    """What someone typed as their Steam account: ("id", steamid64) or ("vanity", custom URL name)."""
    t = str(text or "").strip()
    if STEAMID.match(t):
        return ("id", t)
    m = re.search(r"steamcommunity\.com/profiles/(7656119\d{10})", t)
    if m:
        return ("id", m.group(1))
    m = re.search(r"steamcommunity\.com/id/([A-Za-z0-9_-]{2,64})", t)
    if m:
        return ("vanity", m.group(1))
    if re.fullmatch(r"[A-Za-z0-9_-]{2,64}", t):
        return ("vanity", t)
    return None


def local_accounts(steam_root) -> list:
    """Steam accounts that signed in on this PC, the most recent first (from config/loginusers.vdf)."""
    if not steam_root:
        return []
    try:
        users = parse_vdf(read_text(os.path.join(steam_root, "config", "loginusers.vdf"))).get("users") or {}
    except OSError:
        return []
    out = []
    for sid, v in users.items():
        if STEAMID.match(sid) and isinstance(v, dict):
            try:
                t = int(v.get("timestamp") or 0)
            except ValueError:
                t = 0
            out.append({"steamid": sid, "name": v.get("personaname") or "", "recent": v.get("mostrecent") == "1",
                        "t": t})
    out.sort(key=lambda a: (a["recent"], a["t"]), reverse=True)
    return out


def avatar_url_ok(url) -> bool:
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    return u.scheme == "https" and (u.hostname or "").lower() in AVATAR_HOSTS


class Friends:
    def __init__(self, settings, library, fetch=api_get, clock=time.time):
        self.settings = settings
        self.library = library
        self.fetch = fetch
        self.clock = clock
        self.lock = threading.Lock()          # one refresh at a time
        self.ids: list = []
        self.ids_at = 0.0
        self.people: dict = {}                # steamid -> Steam's player summary
        self.status_at = 0.0
        self.state = "unknown"
        self.private = False                  # the friends list isn't public
        self.account_id = ""
        self.account_from = ""
        self.vanity: dict = {}
        self.down_until = 0.0
        self._sig = None

    def reset(self):
        with self.lock:
            self.ids, self.people, self.ids_at, self.status_at = [], {}, 0.0, 0.0
            self.state, self.private, self._sig = "unknown", False, None

    # ---- Steam Web API ----
    def _api(self, method: str, params: dict) -> dict:
        if self.down_until > self.clock():
            raise OSError("Steam couldn't be reached a moment ago")
        q = urllib.parse.urlencode({**params, "key": self.settings.get("steam_key"), "format": "json"})
        try:
            return self.fetch(f"{API}/{method}/?{q}")
        except ApiError:
            raise
        except Exception:
            self.down_until = self.clock() + OFFLINE_PAUSE
            raise

    def account(self) -> tuple:
        """(steamid or "", where it came from)."""
        typed = str(self.settings.get("steam_id") or "").strip()
        if typed:
            p = parse_account(typed)
            if p and p[0] == "id":
                return p[1], "typed"
            if p and p[0] == "vanity":
                name = p[1].lower()
                if name not in self.vanity:
                    data = self._api("ISteamUser/ResolveVanityURL/v1", {"vanityurl": p[1]})
                    r = data.get("response") or {}
                    self.vanity[name] = r.get("steamid") if r.get("success") == 1 else None
                sid = self.vanity.get(name)
                return (sid, "typed") if sid and STEAMID.match(sid) else ("", "typed")
            return "", "typed"
        acc = local_accounts(self.library.steam_root)
        return (acc[0]["steamid"], "this PC") if acc else ("", "")

    def _refresh(self, force: bool):
        sid, source = self.account()
        self.account_id, self.account_from = sid, source
        if not sid:
            self.state = "no_account"
            return
        now = self.clock()
        sig = (self.settings.get("steam_key"), sid)
        if force or self._sig != sig or now - self.ids_at > LIST_EVERY:
            try:
                data = self._api("ISteamUser/GetFriendList/v1", {"steamid": sid, "relationship": "friend"})
            except ApiError as e:
                if e.code != 401:
                    raise
                self.ids, self.private = [], True          # Steam only shares a public friends list
            else:
                friends = ((data.get("friendslist") or {}).get("friends")) or []
                self.ids = [str(f.get("steamid")) for f in friends
                            if isinstance(f, dict) and STEAMID.match(str(f.get("steamid", "")))][:MAX_FRIENDS]
                self.private = False
            self.ids_at, self._sig = now, sig
        people = {}
        everyone = [sid] + [i for i in self.ids if i != sid]
        for i in range(0, len(everyone), 100):
            data = self._api("ISteamUser/GetPlayerSummaries/v2", {"steamids": ",".join(everyone[i:i + 100])})
            for p in ((data.get("response") or {}).get("players")) or []:
                if isinstance(p, dict) and STEAMID.match(str(p.get("steamid", ""))):
                    people[str(p["steamid"])] = p
        self.people = people
        self.status_at = now
        self.state = "private" if self.private else "ok"

    def snapshot(self, force: bool = False) -> dict:
        if not self.settings.get("friends"):
            return {"status": "off", "friends": []}
        if not self.settings.get("steam_key"):
            return {"status": "no_key", "friends": [], "accounts": self.public_accounts()}
        stale = force or self.clock() - self.status_at > STATUS_EVERY \
            or self._sig is None or self._sig[0] != self.settings.get("steam_key")
        if stale and self.lock.acquire(blocking=False):
            try:
                self._refresh(force)
            except ApiError as e:
                self.state = "bad_key" if e.code == 403 else ("busy" if e.code == 429 else "error")
                self._sig = None        # start over with the friends list next time
                log.info("Steam friends: %s", e)
            except Exception as e:      # offline, a timeout, or an answer that wasn't JSON
                self.state, self._sig = "offline", None
                key = str(self.settings.get("steam_key") or "")
                msg = str(e).replace(key, "••••") if key else str(e)
                log.info("Steam friends: couldn't connect (%s: %s)", type(e).__name__, msg[:200])
            finally:
                self.lock.release()
        return self.public()

    def public_accounts(self) -> list:
        return [{"steamid": a["steamid"], "name": a["name"]} for a in local_accounts(self.library.steam_root)][:5]

    # ---- what the window gets ----
    def _games_index(self) -> tuple:
        ids, names = set(), {}
        lib = self.library
        for g in lib.all_games():
            ids.add(g["id"])
            names.setdefault(norm_title(lib.display_name(g)), g["id"])
        return ids, names

    def person(self, p: dict, ids: set, names: dict) -> dict:
        try:
            state = STATES.get(int(p.get("personastate") or 0), "online")
        except (TypeError, ValueError):
            state = "online"
        game = None
        if p.get("gameid") or p.get("gameextrainfo"):
            appid = str(p.get("gameid") or "")
            gid = f"steam:{appid}" if appid.isdigit() and f"steam:{appid}" in ids else None
            gid = gid or names.get(norm_title(p.get("gameextrainfo") or ""))
            game = {"name": str(p.get("gameextrainfo") or "a game"), "gid": gid,
                    "appid": int(appid) if appid.isdigit() and len(appid) < 12 else None}
        url = p.get("avatarfull") or p.get("avatarmedium") or p.get("avatar") or ""
        return {"id": str(p.get("steamid")), "name": str(p.get("personaname") or "Steam friend")[:64],
                "state": "playing" if game else state, "game": game,
                "avatar": (str(p.get("avatarhash") or "")[:40] or "1") if avatar_url_ok(url) else ""}

    def public(self) -> dict:
        ids, names = self._games_index()
        friends = [self.person(self.people[i], ids, names) for i in self.ids if i in self.people]
        friends.sort(key=lambda f: (ORDER.get(f["state"], 5), f["name"].lower()))
        me = self.people.get(self.account_id)
        return {"status": self.state, "friends": friends, "updated": self.status_at,
                "me": self.person(me, ids, names) if me else None,
                "account": {"steamid": self.account_id, "from": self.account_from},
                "playing": sum(1 for f in friends if f["state"] == "playing"),
                "online": sum(1 for f in friends if f["state"] != "offline")}

    def avatar_url(self, steamid: str) -> str | None:
        p = self.people.get(str(steamid))
        url = p and (p.get("avatarfull") or p.get("avatarmedium") or p.get("avatar"))
        return url if url and avatar_url_ok(url) else None
