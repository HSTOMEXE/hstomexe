"""The app window: an Edge/Chrome "app" window (no tabs or address bar) showing the local page."""
from __future__ import annotations

import os
import shutil
import webbrowser
from pathlib import Path

from .common import IS_MAC, IS_WIN, first_file, log, run_powershell

WINDOW_TITLE = "Game Hub"


def find_app_browser() -> str | None:
    """Edge or Chrome can show a page as a plain app window."""
    if IS_WIN:
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        return first_file(os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
                          local and os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(pf, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"))
    if IS_MAC:
        return first_file("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def open_app_window(url: str, profile: Path):
    from .launch import popen_detached
    browser = find_app_browser()
    if browser:
        try:
            popen_detached([browser, f"--app={url}", f"--user-data-dir={profile}", "--window-size=1320,860",
                            "--no-first-run", "--no-default-browser-check", "--disable-sync",
                            "--hide-crash-restore-bubble", "--disable-features=Translate",
                            "--autoplay-policy=no-user-gesture-required"])
            return
        except OSError:
            log.exception("Couldn't open %s", browser)
    webbrowser.open(url)


_U = None


def _user32():
    global _U
    if _U is None:
        import ctypes
        from ctypes import wintypes
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u = ctypes.WinDLL("user32", use_last_error=True)
        u.EnumWindows.argtypes = [enum_proc, wintypes.LPARAM]
        u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.IsIconic.argtypes = [wintypes.HWND]
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.SetForegroundWindow.restype = wintypes.BOOL
        u.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
        u.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
        _U = (ctypes, wintypes, u, enum_proc)
    return _U


def find_windows() -> list:
    """Handles of open Game Hub windows (Windows only)."""
    if not IS_WIN:
        return []
    ctypes, wintypes, u, enum_proc = _user32()
    found = []

    def each(hwnd, _):
        buf = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(hwnd, buf, 256)
        if buf.value == "Chrome_WidgetWin_1" and u.IsWindowVisible(hwnd):
            u.GetWindowTextW(hwnd, buf, 256)
            if buf.value == WINDOW_TITLE:
                found.append(hwnd)
        return True

    u.EnumWindows(enum_proc(each), 0)
    return found


def focus_existing() -> bool:
    """Bring an open Game Hub window to the front. False if there is none."""
    hwnds = find_windows()
    if not hwnds:
        return False
    u = _user32()[2]
    hwnd = hwnds[0]
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)            # SW_RESTORE
    if not u.SetForegroundWindow(hwnd):
        # Windows only lets the active program take the foreground. A tap of Alt makes it allow it.
        u.keybd_event(0x12, 0, 0x1, 0)
        u.keybd_event(0x12, 0, 0x1 | 0x2, 0)
        u.SetForegroundWindow(hwnd)
    return True


def _command_lines(pids) -> dict:
    """{pid: command line} for these processes (only your own programs can be read)."""
    ids = " OR ".join(f"ProcessId={int(p)}" for p in pids)
    script = ("Get-CimInstance Win32_Process -Filter '" + ids + "' | "
              "ForEach-Object { [string]$_.ProcessId + [char]9 + $_.CommandLine }")
    out = {}
    for line in run_powershell(script, timeout=20).splitlines():
        pid, _, cmd = line.partition("\t")
        if pid.strip().isdigit():
            out[int(pid)] = cmd
    return out


def close_windows(hwnds: list, profile: Path) -> int:
    """Close windows left by a Game Hub that has quit (they'd only say it has stopped). Only
    windows of the browser started with Game Hub's own profile folder, never your other ones."""
    if not IS_WIN or not hwnds:
        return 0
    ctypes, wintypes, u, _ = _user32()
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.GetWindowThreadProcessId.restype = wintypes.DWORD
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.PostMessageW.restype = wintypes.BOOL
    u.IsWindow.argtypes = [wintypes.HWND]
    owners = {}
    for hwnd in hwnds:
        pid = wintypes.DWORD(0)
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value:
            owners[hwnd] = pid.value
    if not owners:
        return 0
    lines = _command_lines(set(owners.values()))
    mark = f"--user-data-dir={profile}".lower()
    closed = 0
    for hwnd, pid in owners.items():
        if mark in lines.get(pid, "").lower() and u.IsWindow(hwnd):
            u.PostMessageW(hwnd, 0x0010, 0, 0)      # WM_CLOSE: the same as clicking its X
            closed += 1
    return closed


def allow_foreground():
    """Called by a second Game Hub start: lets the running one bring its window forward."""
    if IS_WIN:
        try:
            _user32()[2].AllowSetForegroundWindow(0xFFFFFFFF)   # ASFW_ANY
        except Exception:
            pass
