"""Windows integration: start with Windows, and the file/folder pickers."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from .common import IS_WIN, HubError, log, ps_quote, run_powershell

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
RUN_NAME = "GameHub"


def start_command(exe: str | None = None) -> str:
    """What Windows runs when you sign in: Game Hub in the tray, without opening a window."""
    if exe:
        return f'"{exe}" --tray'
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --tray'
    exe = Path(sys.executable)
    if exe.with_name("pythonw.exe").is_file():
        exe = exe.with_name("pythonw.exe")   # no console window
    script = Path(__file__).resolve().parent.parent / "gamehub.py"
    return f'"{exe}" "{script}" --tray'


def _run_value(name: str):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def _disabled_in_settings(name: str) -> bool:
    """Task Manager / Settings > Startup apps can switch an entry off without removing it."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY) as k:
            data = winreg.QueryValueEx(k, name)[0]
        return bool(data) and data[0] % 2 == 1
    except OSError:
        return False


def autostart_enabled(name: str = RUN_NAME) -> bool:
    if not IS_WIN:
        return False
    return bool(_run_value(name)) and not _disabled_in_settings(name)


def set_autostart(on: bool, name: str = RUN_NAME, command: str | None = None):
    if not IS_WIN:
        raise HubError("Starting with Windows only works on Windows.")
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, command or start_command())
        else:
            try:
                winreg.DeleteValue(k, name)
            except FileNotFoundError:
                pass
    try:   # forget an old "disabled" switch, so turning it on here really turns it on
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def _rewrite_run(command: str, name: str = RUN_NAME):
    """Change what an existing start-with-Windows entry runs. Unlike set_autostart, this keeps it
    switched off if you turned it off in Task Manager."""
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, command)


def refresh_autostart():
    """If Game Hub starts with Windows but was moved, point Windows at the new place."""
    if not IS_WIN:
        return
    try:
        current = _run_value(RUN_NAME)
        if current and current != start_command():
            _rewrite_run(start_command())
            log.info("Updated the start-with-Windows entry to %s", start_command())
    except OSError:
        log.exception("Couldn't update the start-with-Windows entry")


def point_autostart_at(exe: str):
    """After an update replaced the old GameHub.exe, start with Windows from there again (and not
    from the new download, which you may delete)."""
    if IS_WIN and _run_value(RUN_NAME):
        _rewrite_run(start_command(exe))
        log.info("Start with Windows opens %s", exe)


FILTERS = {
    "game": ("Choose a game", "Games and shortcuts|*.exe;*.lnk;*.url;*.bat;*.cmd|All files|*.*"),
    "image": ("Choose a picture", "Pictures|*.jpg;*.jpeg;*.png;*.webp;*.gif;*.bmp;*.ico|All files|*.*"),
    "script": ("Choose a script or program", "Programs and scripts|*.exe;*.bat;*.cmd;*.ps1;*.lnk|All files|*.*"),
}


def browse_file(kind: str) -> dict:
    """Show the Windows file picker and return the chosen path."""
    if not IS_WIN:
        raise HubError("The file picker only works on Windows. Paste the path instead.")
    title, filt = FILTERS.get(kind, FILTERS["game"])
    script = ("Add-Type -AssemblyName System.Windows.Forms;"
              "$d=New-Object System.Windows.Forms.OpenFileDialog;"
              f"$d.Title={ps_quote(title)};$d.Filter={ps_quote(filt)};$d.DereferenceLinks=$false;"
              "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
              "if($d.ShowDialog($o) -eq [System.Windows.Forms.DialogResult]::OK){$d.FileName}")
    lines = [x.strip() for x in run_powershell(script, timeout=900).splitlines() if x.strip()]
    return {"path": lines[-1] if lines else None}


def browse_folder(title: str) -> dict:
    if not IS_WIN:
        raise HubError("The folder picker only works on Windows. Paste the path instead.")
    start = os.environ.get("OneDrive") or ""
    script = ("Add-Type -AssemblyName System.Windows.Forms;"
              "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
              f"$d.Description={ps_quote(title)};$d.ShowNewFolderButton=$true;"
              + (f"$d.SelectedPath={ps_quote(start)};" if start else "") +
              "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
              "if($d.ShowDialog($o) -eq [System.Windows.Forms.DialogResult]::OK){$d.SelectedPath}")
    lines = [x.strip() for x in run_powershell(script, timeout=900).splitlines() if x.strip()]
    return {"path": lines[-1] if lines else None}
