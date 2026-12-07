"""EA app (and old Origin installs): games are found through their 'Apps & features' entries."""
from __future__ import annotations

import glob
import os
import re
import urllib.parse
from pathlib import Path

from ..common import first_file, join_if, make_game, norm_path, pick, read_text

KEY = "ea"
INFO = {"name": "EA app", "short": "EA", "color": "#ff6b4a", "procs": ["EADesktop.exe", "Origin.exe"]}


def find_client(ctx) -> str | None:
    r, pf, pf86 = ctx.reg, ctx.pf, ctx.pf86
    ea_key = r"SOFTWARE\Electronic Arts\EA Desktop"
    ea_dir = r.value("HKLM", ea_key, "InstallLocation")
    return first_file(r.value("HKLM", ea_key, "DesktopAppPath"),
                      r.value("HKLM", ea_key, "LauncherAppPath"),
                      join_if(ea_dir, "EA Desktop", "EADesktop.exe"), join_if(ea_dir, "EADesktop.exe"),
                      join_if(pf, "Electronic Arts", "EA Desktop", "EA Desktop", "EADesktop.exe"),
                      join_if(pf86, "Origin", "Origin.exe"))


def resolve_path(file_path: str, install_dir: str, reg) -> str:
    """installerdata.xml paths look like '[HKEY_LOCAL_MACHINE\\SOFTWARE\\Respawn\\Apex\\Install Dir]r5apex.exe'."""
    m = re.match(r"\[(HKEY_[A-Z_]+)\\(.+)\\([^\\\]]*)\](.*)$", file_path.strip())
    if not m:
        return os.path.join(install_dir, file_path.strip().lstrip("\\/"))
    root = {"HKEY_LOCAL_MACHINE": "HKLM", "HKEY_CURRENT_USER": "HKCU"}.get(m.group(1), "HKLM")
    key, name, rest = m.group(2), m.group(3), m.group(4)
    base = reg.value(root, key, name)
    if not base and key.upper().startswith("SOFTWARE\\"):
        base = reg.value(root, "SOFTWARE\\WOW6432Node\\" + key[9:], name)
    return os.path.join(base or install_dir, rest.lstrip("\\/"))


def exe_from_installerdata(xml_path: str, install_dir: str, reg) -> str | None:
    try:
        text = read_text(xml_path)
    except OSError:
        return None
    for block in re.findall(r"<launcher\b.*?</launcher>", text, re.S | re.I):
        if re.search(r"<trial>\s*1\s*</trial>", block, re.I):
            continue
        fp = re.search(r"<filePath>\s*(.*?)\s*</filePath>", block, re.S | re.I)
        if fp:
            exe = resolve_path(fp.group(1), install_dir, reg)
            if os.path.isfile(exe):
                return os.path.normpath(exe)
    return None


def local_content(ctx) -> str | None:
    return join_if(ctx.programdata, "Origin", "LocalContent")


def offers(ctx) -> dict:
    """{install dir: offer id} from the LocalContent manifests EA keeps for installed games."""
    out = {}
    lc = local_content(ctx)
    if not lc or not os.path.isdir(lc):
        return out
    for f in glob.glob(os.path.join(glob.escape(lc), "**", "*.mfst"), recursive=True):
        try:
            q = urllib.parse.parse_qs(read_text(f).strip().lstrip("?"))
        except OSError:
            continue
        oid = (q.get("id") or [Path(f).stem])[0].split("@")[0]
        inst = (q.get("dipinstallpath") or [""])[0]
        if oid and inst:
            out[norm_path(inst)] = oid
    return out


def scan(ctx) -> list:
    found = offers(ctx)
    games = []
    for e in ctx.uninstall:
        loc = pick(e, "InstallLocation", default="")
        us = str(pick(e, "UninstallString", default="")).lower()
        if not loc or not os.path.isdir(loc):
            continue
        xml = os.path.join(loc, "__Installer", "installerdata.xml")
        if not (os.path.isfile(xml) or ("eainstaller" in us and "cleanup" in us)):
            continue
        oid = found.get(norm_path(loc))
        exe = exe_from_installerdata(xml, loc, ctx.reg)
        if oid:
            launch = {"type": "uri", "target": f"origin2://game/launch?offerIds={urllib.parse.quote(oid)}"}
        elif exe:
            launch = {"type": "exe", "target": exe, "args": ""}
        else:
            launch = {"type": "launcher", "target": KEY}
        gid = oid or re.sub(r"[^\w.]+", "-", e["_key"]).strip("-").lower()
        g = make_game(KEY, gid, pick(e, "DisplayName") or os.path.basename(loc), launch, loc,
                      source=f"Apps & features entry “{e['_key']}” + {xml}")
        games.append(g)
    return games


def watch(ctx) -> list:
    lc = local_content(ctx)
    return [("uninstall",)] + ([("dir", lc)] if lc else [])
