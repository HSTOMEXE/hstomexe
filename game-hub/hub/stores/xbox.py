"""Xbox app / PC Game Pass: games are app packages, started through shell:AppsFolder."""
from __future__ import annotations

import json
import os
import re

from ..common import IS_WIN, join_if, make_game, run_powershell

KEY = "xbox"
INFO = {"name": "Xbox", "short": "X", "color": "#2fbf4a", "procs": ["XboxPcApp.exe"],
        "appx": "Microsoft.GamingApp_8wekyb3d8bbwe!Microsoft.Xbox.App"}
PACKAGES_KEY = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion"
                r"\AppModel\Repository\Packages")

SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$out = @()
foreach ($p in Get-AppxPackage) {
  if ($p.IsFramework -or $p.IsResourcePackage -or -not $p.InstallLocation) { continue }
  $loc = $p.InstallLocation
  if (-not (($loc -match '\\XboxGames\\') -or (Test-Path -LiteralPath (Join-Path $loc 'MicrosoftGame.config')))) { continue }
  $m = Get-AppxPackageManifest $p
  $app = @($m.Package.Applications.Application)[0]
  $out += [pscustomobject]@{ Name = [string]$m.Package.Properties.DisplayName; Pkg = $p.Name;
                             Family = $p.PackageFamilyName; AppId = [string]$app.Id; Path = $loc }
}
ConvertTo-Json -InputObject @($out) -Compress
"""


def find_client(ctx) -> str | None:
    return None   # the Xbox app is a store app: it's opened through shell:AppsFolder


def installed(ctx, exe) -> bool:
    pkg = join_if(ctx.localappdata, "Packages", "Microsoft.GamingApp_8wekyb3d8bbwe")
    return bool(pkg and os.path.isdir(pkg))


def display_name(item: dict) -> str:
    name = str(item.get("Name") or "").strip()
    if name and not name.lower().startswith("ms-resource:"):
        return name
    m = re.search(r"[\\/]XboxGames[\\/]([^\\/]+)", str(item.get("Path") or ""), re.I)
    if m:
        return m.group(1)
    pkg = str(item.get("Pkg") or "").split(".")[-1]
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", pkg) or "Xbox game"


def scan(ctx) -> list:
    if not IS_WIN:
        return []
    raw = run_powershell(SCRIPT, timeout=60).strip()
    if not raw:
        return []
    items = json.loads(raw)
    if isinstance(items, dict):
        items = [items]
    games = []
    for it in items:
        fam, app = it.get("Family"), it.get("AppId")
        if fam and app:
            games.append(make_game(KEY, fam, display_name(it), {"type": "appx", "target": f"{fam}!{app}"},
                                   it.get("Path") or "", source=f"App package {it.get('Pkg') or fam}"))
    return games


def watch(ctx) -> list:
    return [("reg", "HKCU", PACKAGES_KEY)] if IS_WIN else []
