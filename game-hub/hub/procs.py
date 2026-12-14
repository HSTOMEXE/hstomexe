"""Which programs are running, and from where.

Passive only, the same way Task Manager or Discord sees running games: list the
processes, and ask Windows for each one's file path with the most limited access
right there is. Game Hub never injects anything into a game or reads its memory,
so anti-cheat systems have nothing to object to.
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from collections import namedtuple

from .common import IS_MAC, IS_WIN, NO_WINDOW, log

Proc = namedtuple("Proc", "pid name path")

_lock = threading.Lock()
_cache = {"t": 0.0, "procs": []}
_paths: dict = {}          # (pid, name) -> path, so each process is only opened once
_win = None


def _win_api():
    global _win
    if _win is None:
        import ctypes
        from ctypes import wintypes

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k32.Process32FirstW.restype = wintypes.BOOL
        k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k32.Process32NextW.restype = wintypes.BOOL
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                   ctypes.POINTER(wintypes.DWORD)]
        k32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.CloseHandle.restype = wintypes.BOOL
        _win = (ctypes, wintypes, k32, PROCESSENTRY32W)
    return _win


def _win_path(pid: int) -> str | None:
    ctypes, wintypes, k32, _ = _win_api()
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None   # system and protected processes: that's fine
    try:
        size = wintypes.DWORD(1024)
        buf = ctypes.create_unicode_buffer(size.value)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
        return None
    finally:
        k32.CloseHandle(h)


def _win_snapshot() -> list:
    ctypes, wintypes, k32, PROCESSENTRY32W = _win_api()
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)   # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        raise OSError(ctypes.get_last_error(), "CreateToolhelp32Snapshot failed")
    out, seen = [], {}
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            pid, name = int(entry.th32ProcessID), entry.szExeFile
            if pid > 4:
                key = (pid, name)
                path = _paths[key] if key in _paths else _win_path(pid)
                seen[key] = path
                out.append(Proc(pid, name, path))
            ok = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    _paths.clear()
    _paths.update(seen)
    return out


def _proc_fs_snapshot() -> list:
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            path = os.readlink(f"/proc/{pid}/exe")
        except OSError:
            path = None
        if path:
            name = os.path.basename(path)
        else:
            try:
                with open(f"/proc/{pid}/comm", encoding="utf-8", errors="replace") as f:
                    name = f.read().strip()
            except OSError:
                continue
        out.append(Proc(int(pid), name, path))
    return out


def _tool_snapshot() -> list:
    """Fallback without paths: tasklist on Windows, ps elsewhere."""
    out = []
    if IS_WIN:
        text = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                              errors="replace", timeout=15, **NO_WINDOW).stdout
        for line in text.splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) > 1 and parts[1].isdigit():
                out.append(Proc(int(parts[1]), parts[0], None))
    else:
        text = subprocess.run(["ps", "-A", "-o", "pid=,comm="], capture_output=True, text=True,
                              errors="replace", timeout=15, **NO_WINDOW).stdout
        for line in text.splitlines():
            pid, _, comm = line.strip().partition(" ")
            if pid.isdigit() and comm.strip():
                comm = comm.strip()
                out.append(Proc(int(pid), os.path.basename(comm), comm if comm.startswith("/") else None))
    return out


def snapshot(max_age: float = 2.0) -> list:
    """Running processes as [Proc(pid, name, path or None)], cached for `max_age` seconds."""
    with _lock:
        now = time.monotonic()
        if _cache["t"] and now - _cache["t"] < max_age:
            return _cache["procs"]
        procs = []
        try:
            if IS_WIN:
                procs = _win_snapshot()
            elif os.path.isdir("/proc") and not IS_MAC:
                procs = _proc_fs_snapshot()
            else:
                procs = _tool_snapshot()
        except Exception as e:
            log.warning("Process list failed (%s), using the fallback", e)
            try:
                procs = _tool_snapshot()
            except (OSError, subprocess.SubprocessError) as e2:
                log.warning("Couldn't list processes: %s", e2)
        _cache.update(t=now, procs=procs)
        return procs


def names(max_age: float = 2.0) -> set:
    return {p.name.lower() for p in snapshot(max_age)}


def invalidate():
    with _lock:
        _cache["t"] = 0.0


def exe_path(pid: int) -> str | None:
    """The program file a process runs from, or None if Windows won't say."""
    try:
        if IS_WIN:
            return _win_path(int(pid))
        return os.readlink(f"/proc/{int(pid)}/exe")
    except (OSError, ValueError):
        return None


def alive(pid: int) -> bool:
    """Is this process still running?"""
    pid = int(pid or 0)
    if pid <= 0:
        return False
    if IS_WIN:
        ctypes, wintypes, k32, _ = _win_api()
        k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k32.WaitForSingleObject.restype = wintypes.DWORD
        h = k32.OpenProcess(0x00100000 | 0x1000, False, pid)   # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            return k32.WaitForSingleObject(h, 0) == 0x102       # WAIT_TIMEOUT: it hasn't ended
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:   # an ended child that nobody has collected yet still shows up; it isn't running
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as f:
            return f.read().rpartition(")")[2].split()[0] != "Z"
    except (OSError, IndexError):
        return True
