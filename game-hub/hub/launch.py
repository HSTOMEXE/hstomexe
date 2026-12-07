"""Starting games and launchers, closing launchers, launch profiles and scripts."""
from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from subprocess import DEVNULL

from . import procs
from .common import (CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW, DETACHED_PROCESS, IS_MAC, IS_WIN, NO_WINDOW,
                     HubError)
from .stores import LAUNCHERS


def command_line(exe: str, args: str = ""):
    if IS_WIN:
        return f'"{exe}" {args}'.strip()
    return [exe] + shlex.split(args or "")


def popen_detached(cmd, cwd=None):
    kw = {"stdin": DEVNULL, "stdout": DEVNULL, "stderr": DEVNULL, "close_fds": True}
    if IS_WIN:
        kw["creationflags"] = CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS
    else:
        kw["start_new_session"] = True
    subprocess.Popen(cmd, cwd=cwd if cwd and os.path.isdir(cwd) else None, **kw)


def start_exe(exe: str, args: str = "", cwd: str | None = None):
    if not os.path.isfile(exe):
        raise HubError(f"Couldn't find {os.path.basename(exe)}. Was it moved or uninstalled? Try Rescan.")
    cwd = cwd if cwd and os.path.isdir(cwd) else os.path.dirname(exe)
    try:
        if IS_WIN and sys.version_info >= (3, 10):
            os.startfile(exe, "open", args or "", cwd)   # like a double-click: handles admin prompts
        else:
            popen_detached(command_line(exe, args), cwd)
    except OSError as e:
        raise HubError(f"Couldn't start {os.path.basename(exe)}: {e.strerror or e}") from e


def open_uri(uri: str):
    try:
        if IS_WIN:
            os.startfile(uri)
        elif IS_MAC:
            subprocess.Popen(["open", uri], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
        else:
            subprocess.Popen(["xdg-open", uri], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
    except OSError as e:
        scheme = uri.split(":", 1)[0]
        raise HubError(f"Your PC couldn't open a “{scheme}:” link. Is that launcher still installed?") from e


def open_path(path: str):
    try:
        if IS_WIN:
            os.startfile(path)
        else:
            subprocess.Popen(["open" if IS_MAC else "xdg-open", path], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
    except OSError as e:
        raise HubError(f"Couldn't open {path}: {e.strerror or e}") from e


def open_appx(aumid: str):
    if not IS_WIN:
        raise HubError("Xbox games can only be started on Windows.")
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + aumid], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)


def launch_from_target(target: str, args: str = "") -> dict:
    """Turn what a person typed (a path, shortcut, URL or command) into a launch spec."""
    t = (target or "").strip()
    m = re.match(r'^"([^"]+)"\s*(.*)$', t)
    if m:
        t, args = m.group(1), (args or m.group(2))
    elif re.search(r"\.exe\s+\S", t, re.I) and not os.path.exists(t):
        exe, rest = re.split(r"(?<=\.exe)\s+", t, maxsplit=1, flags=re.I)
        t, args = exe, (args or rest)
    low = t.lower()
    if re.match(r"^[a-z]:[\\/]", t, re.I) or t.startswith(("\\\\", "/")):
        return {"type": "exe", "target": t, "args": args or ""} if low.endswith(".exe") else {"type": "open", "target": t}
    if low.startswith("shell:appsfolder\\"):
        return {"type": "appx", "target": t.split("\\", 1)[1]}
    if low.startswith("shell:"):
        return {"type": "open", "target": t}
    if re.match(r"^[a-z][a-z0-9+.\-]*:", t, re.I):
        return {"type": "uri", "target": t}
    return {"type": "exe", "target": t, "args": args or ""} if low.endswith(".exe") else {"type": "open", "target": t}


def describe_launch(spec: dict) -> str:
    kind, target = spec.get("type"), spec.get("target", "")
    if kind == "exe":
        return f'"{target}" {spec.get("args", "")}'.strip()
    if kind == "appx":
        return "shell:AppsFolder\\" + target
    if kind == "launcher":
        return f"Opens {LAUNCHERS.get(target, {}).get('name', target)} (pick the game there)"
    return target


def with_profile(spec: dict, game: dict, profile: dict) -> dict:
    """The launch spec for a launch profile: its own command, or extra options for the usual one."""
    command = str(profile.get("launch") or "").strip()
    args = str(profile.get("args") or "").strip()
    if command:
        return launch_from_target(command, args)
    if not args:
        return dict(spec)
    if spec.get("type") == "exe":
        return {**spec, "args": f"{spec.get('args', '')} {args}".strip()}
    appid = game.get("steam_appid")
    if appid and spec.get("type") == "uri" and str(spec.get("target", "")).startswith("steam://"):
        # Steam passes these on to the game (it asks you to confirm the first time).
        return {"type": "uri", "target": f"steam://run/{appid}//{urllib.parse.quote(args, safe='')}/"}
    raise HubError("This game's launcher can't pass extra options. "
                   "Give the profile a full command instead (for example the game's .exe and its options).")


def run_launch(spec: dict, launchers: dict):
    kind, target = spec.get("type"), spec.get("target", "")
    if kind == "uri":
        open_uri(target)
    elif kind == "exe":
        start_exe(target, spec.get("args", ""), spec.get("cwd"))
    elif kind == "open":
        if not (target.lower().startswith("shell:") or os.path.exists(target)):
            raise HubError(f"Couldn't find {target}. Was it moved or deleted?")
        open_path(target)
    elif kind == "appx":
        open_appx(target)
    elif kind == "launcher":
        open_launcher(target, launchers)
    else:
        raise HubError("Game Hub doesn't know how to start this one.")


# --------------------------------------------------------------------------
# Launchers
# --------------------------------------------------------------------------
def open_launcher(key: str, launchers: dict):
    d = LAUNCHERS.get(key)
    if not d or key == "custom":
        raise HubError("Unknown launcher.")
    exe = (launchers.get(key) or {}).get("exe")
    if exe and os.path.isfile(exe):
        start_exe(exe)
    elif d.get("appx") and IS_WIN:
        open_appx(d["appx"])
    elif d.get("uri"):
        open_uri(d["uri"])
    else:
        raise HubError(f"Couldn't find {d['name']} on this PC.")


def launcher_is_running(key: str, names: set) -> bool:
    for p in LAUNCHERS[key]["procs"]:
        p = p.lower()
        if p in names or (not IS_WIN and p.endswith(".exe") and p[:-4] in names):
            return True
    return False


def close_launcher(key: str, launchers: dict, wait: float = 3.0):
    """Close a launcher: ask it nicely first (like clicking X), then end whatever is left."""
    d = LAUNCHERS.get(key)
    if not d or key == "custom":
        raise HubError("Unknown launcher.")
    exe = (launchers.get(key) or {}).get("exe")
    if d.get("close_args") and exe:
        popen_detached(command_line(exe, d["close_args"]))
        procs.invalidate()
        return
    if not IS_WIN:
        raise HubError("Closing launchers is only supported on Windows.")

    def taskkill(*args):
        subprocess.run(["taskkill", *args], stdout=DEVNULL, stderr=DEVNULL, timeout=15, **NO_WINDOW)

    for proc in d["procs"]:
        taskkill("/IM", proc)
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline and launcher_is_running(key, procs.names(max_age=0)):
        time.sleep(0.5)
    for proc in d["procs"]:
        if proc.lower() in procs.names(max_age=0):
            taskkill("/F", "/IM", proc)
    if d.get("window_title"):
        image, title = d["window_title"]
        taskkill("/F", "/FI", f"IMAGENAME eq {image}", "/FI", f"WINDOWTITLE eq {title}")
    procs.invalidate()


# --------------------------------------------------------------------------
# Before/after scripts
# --------------------------------------------------------------------------
_still_running: list = []   # scripts that outlived their wait (kept so Python doesn't warn about them)


def run_script(command: str, env_extra: dict, log_file: Path | None, wait: float = 15.0) -> dict:
    """Run a command line (cmd.exe on Windows). Waits up to `wait` seconds; a longer-running
    command keeps running on its own (so a script can start a tool that stays open)."""
    env = {**os.environ, **{k: str(v) for k, v in env_extra.items()}}
    started = time.time()
    if IS_WIN:
        comspec = os.environ.get("COMSPEC") or "cmd.exe"
        cmd = f'"{comspec}" /d /s /c "{command}"'
    else:
        cmd = ["/bin/sh", "-c", command]
    out_f = None
    try:
        if log_file:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            out_f = open(log_file, "w", encoding="utf-8", errors="replace")
        p = subprocess.Popen(cmd, env=env, stdin=DEVNULL, stdout=out_f or DEVNULL, stderr=subprocess.STDOUT,
                             creationflags=CREATE_NO_WINDOW if IS_WIN else 0)
    except OSError as e:
        if out_f:
            out_f.close()
        return {"ok": False, "code": None, "output": f"Couldn't run it: {e}", "seconds": 0.0,
                "command": command, "time": started}
    try:
        code = p.wait(timeout=wait)
        still = False
    except subprocess.TimeoutExpired:
        code, still = None, True
        _still_running[:] = [x for x in _still_running if x.poll() is None] + [p]
    finally:
        if out_f:
            out_f.close()
    output = ""
    if log_file:
        try:
            output = log_file.read_text("utf-8", errors="replace")[-800:]
        except OSError:
            pass
    if still:
        output = (output + f"\n(still running after {wait:.0f} s; Game Hub went on without waiting)").strip()
    return {"ok": still or code == 0, "code": code, "output": output.strip(),
            "seconds": round(time.time() - started, 2), "command": command, "time": started}


def run_script_async(command: str, env_extra: dict, log_file: Path | None, done=None, wait: float = 120.0):
    def work():
        res = run_script(command, env_extra, log_file, wait=wait)
        if done:
            done(res)
    threading.Thread(target=work, name="script", daemon=True).start()


def script_env(game: dict, name: str, event: str, profile: str = "", seconds: float | None = None) -> dict:
    env = {"GAMEHUB_EVENT": event, "GAMEHUB_GAME_ID": game["id"], "GAMEHUB_GAME_NAME": name,
           "GAMEHUB_LAUNCHER": game["launcher"], "GAMEHUB_INSTALL_DIR": game.get("install_dir") or "",
           "GAMEHUB_PROFILE": profile}
    if seconds is not None:
        env["GAMEHUB_SESSION_SECONDS"] = str(int(seconds))
    return env
