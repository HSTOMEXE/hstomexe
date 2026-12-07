"""Finding games: runs every launcher adapter and merges the results.

Also computes a cheap fingerprint per launcher (file times, registry key times) so
Game Hub can notice installs and uninstalls and rescan only that launcher.
"""
from __future__ import annotations

import glob
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor

from .common import IS_WIN, log, norm_path
from .registry import UNINSTALL_KEYS, Registry, default_registry, read_uninstall_entries
from .stores import ADAPTERS, BY_KEY, LAUNCHERS, steam


class ScanContext:
    """What every adapter needs: the registry, standard folders, and Apps & features entries."""

    def __init__(self, reg: Registry | None = None, env: dict | None = None,
                 uninstall: list | None = None, steam_root: str | None = None):
        env = env or {}
        e = os.environ
        self.reg = reg or default_registry()
        win = IS_WIN or bool(env)
        self.programdata = env.get("programdata") or e.get("ProgramData") or (r"C:\ProgramData" if win else "")
        self.localappdata = env.get("localappdata") or e.get("LOCALAPPDATA") or ""
        self.pf = env.get("pf") or e.get("ProgramFiles") or (r"C:\Program Files" if win else "")
        self.pf86 = env.get("pf86") or e.get("ProgramFiles(x86)") or (r"C:\Program Files (x86)" if win else "")
        self.uninstall = uninstall if uninstall is not None else read_uninstall_entries(self.reg)
        self._by_key = {str(u.get("_key", "")).lower(): u for u in self.uninstall}
        self.steam_root = steam_root if steam_root is not None else steam.find_root(self)
        self.launchers = detect_launchers(self)

    def uninstall_entry(self, key: str) -> dict:
        return self._by_key.get(key.lower()) or {}

    def launcher_exe(self, key: str) -> str | None:
        return (self.launchers.get(key) or {}).get("exe")


def detect_launchers(ctx: ScanContext) -> dict:
    """Find each launcher's program file. {key: {"exe": path|None, "installed": bool}}"""
    out = {}
    for a in ADAPTERS:
        try:
            exe = a.find_client(ctx)
        except Exception:
            log.exception("Looking for %s failed", a.INFO["name"])
            exe = None
        installed = a.installed(ctx, exe) if hasattr(a, "installed") else bool(exe)
        out[a.KEY] = {"exe": exe, "installed": bool(installed)}
    return out


def scan_adapters(ctx: ScanContext, keys=None) -> tuple:
    """Run the adapters in `keys` (default: all). Returns (games by key, errors by key, seconds by key)."""
    keys = [a.KEY for a in ADAPTERS if keys is None or a.KEY in keys]
    results, errors, timings = {}, {}, {}

    def run(key):
        t = time.time()
        try:
            return BY_KEY[key].scan(ctx) or [], None, time.time() - t
        except Exception as e:  # one broken launcher must not hide the others
            log.exception("Scanning %s failed", key)
            return [], f"{LAUNCHERS[key]['name']}: {type(e).__name__}: {e}", time.time() - t

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {key: pool.submit(run, key) for key in keys}
        for key, fut in futures.items():
            games, err, secs = fut.result()
            results[key], timings[key] = games, round(secs, 3)
            if err:
                errors[key] = err
    return results, errors, timings


def merge(results: dict) -> list:
    """One list, without duplicates (same id, or the same install folder)."""
    games, seen_ids, seen_dirs = [], set(), set()
    for a in ADAPTERS:
        for g in results.get(a.KEY) or []:
            d = norm_path(g.get("install_dir"))
            if g["id"] in seen_ids or (d and d in seen_dirs):
                continue
            seen_ids.add(g["id"])
            if d:
                seen_dirs.add(d)
            games.append(g)
    return games


def launchers_with_games(launchers: dict, games: list) -> dict:
    out = {k: dict(v) for k, v in launchers.items()}
    for g in games:
        if g["launcher"] in out:
            out[g["launcher"]]["installed"] = True
    return out


def scan_all(ctx: ScanContext | None = None) -> dict:
    ctx = ctx or ScanContext()
    results, errors, timings = scan_adapters(ctx)
    games = merge(results)
    return {"games": games, "launchers": launchers_with_games(ctx.launchers, games),
            "errors": list(errors.values()), "steam_root": ctx.steam_root,
            "results": results, "timings": timings}


# --------------------------------------------------------------------------
# Change detection
# --------------------------------------------------------------------------
def _stat(path):
    try:
        st = os.stat(path)
        return (st.st_mtime_ns, st.st_size)
    except (OSError, TypeError, ValueError):
        return None


def _watch_value(ctx: ScanContext, spec):
    kind = spec[0]
    if kind in ("file", "dir"):
        return _stat(spec[1])
    if kind == "glob":
        folder, pattern = spec[1], spec[2]
        files = sorted(glob.glob(os.path.join(glob.escape(folder), pattern)))
        return [(os.path.basename(f), _stat(f)) for f in files]
    if kind == "reg":
        return ctx.reg.stamp(spec[1], spec[2])
    if kind == "uninstall":
        return [ctx.reg.stamp(root, path) for root, path in UNINSTALL_KEYS]
    return None


def fingerprint(ctx: ScanContext, key: str) -> str:
    """Changes whenever something that adapter reads changes (installs, uninstalls, updates)."""
    try:
        specs = BY_KEY[key].watch(ctx)
        parts = [(spec, _watch_value(ctx, spec)) for spec in specs]
    except Exception as e:
        parts = ["error", repr(e)]
    return hashlib.sha1(repr(parts).encode("utf-8", "replace")).hexdigest()[:16]


def fingerprints(ctx: ScanContext) -> dict:
    return {a.KEY: fingerprint(ctx, a.KEY) for a in ADAPTERS}
