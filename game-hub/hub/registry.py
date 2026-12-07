"""Reading the Windows registry. Tests swap in a fake with the same methods."""
from __future__ import annotations

from .common import IS_WIN

if IS_WIN:
    import winreg


class Registry:
    """No registry (macOS/Linux). Roots are 'HKLM', 'HKCU' or 'HKCR'."""

    def value(self, root, path, name="", default=None):
        return default

    def values(self, root, path) -> dict:
        return {}

    def subkeys(self, root, path) -> list:
        return []

    def stamp(self, root, path):
        """Something that changes when the key, or the list of its subkeys, changes."""
        return None


class WinRegistry(Registry):
    ROOTS = {"HKLM": "HKEY_LOCAL_MACHINE", "HKCU": "HKEY_CURRENT_USER", "HKCR": "HKEY_CLASSES_ROOT"}

    def _open(self, root, path):
        return winreg.OpenKey(getattr(winreg, self.ROOTS[root]), path, 0,
                              winreg.KEY_READ | winreg.KEY_WOW64_64KEY)

    def value(self, root, path, name="", default=None):
        try:
            with self._open(root, path) as k:
                return winreg.QueryValueEx(k, name)[0]
        except OSError:
            return default

    def values(self, root, path):
        out = {}
        try:
            with self._open(root, path) as k:
                i = 0
                while True:
                    try:
                        name, data, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    out[name] = data
                    i += 1
        except OSError:
            pass
        return out

    def subkeys(self, root, path):
        out = []
        try:
            with self._open(root, path) as k:
                i = 0
                while True:
                    try:
                        out.append(winreg.EnumKey(k, i))
                    except OSError:
                        break
                    i += 1
        except OSError:
            pass
        return out

    def stamp(self, root, path):
        try:
            with self._open(root, path) as k:
                return list(winreg.QueryInfoKey(k))   # [subkeys, values, last written]
        except OSError:
            return None


def default_registry() -> Registry:
    return WinRegistry() if IS_WIN else Registry()


UNINSTALL_KEYS = [
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
]


def read_uninstall_entries(reg: Registry) -> list:
    """Every 'Apps & features' entry. Many launchers register their games here."""
    out = []
    for root, base in UNINSTALL_KEYS:
        for sub in reg.subkeys(root, base):
            vals = reg.values(root, base + "\\" + sub)
            if vals:
                vals = dict(vals)
                vals["_key"] = sub
                out.append(vals)
    return out
