"""Amazon Games: installed games are rows in the app's own SQLite database."""
from __future__ import annotations

import os
import sqlite3
import urllib.request

from ..common import first_file, join_if, make_game

KEY = "amazon"
INFO = {"name": "Amazon Games", "short": "a", "color": "#ff9900",
        "procs": ["Amazon Games.exe", "Amazon Games UI.exe"], "uri": "amazon-games://"}


def find_client(ctx) -> str | None:
    return first_file(join_if(ctx.localappdata, "Amazon Games", "App", "Amazon Games.exe"))


def db_path(ctx) -> str | None:
    return join_if(ctx.localappdata, "Amazon Games", "Data", "Games", "Sql", "GameInstallInfo.sqlite")


def scan(ctx) -> list:
    db = db_path(ctx)
    if not db or not os.path.isfile(db):
        return []
    con = sqlite3.connect(f"file:{urllib.request.pathname2url(db)}?mode=ro", uri=True, timeout=3)
    try:
        rows = con.execute("SELECT Id, ProductTitle, InstallDirectory FROM DbSet WHERE Installed = 1").fetchall()
    finally:
        con.close()
    return [make_game(KEY, gid, title, {"type": "uri", "target": f"amazon-games://play/{gid}"}, inst or "",
                      source=f"Amazon Games database: {db}")
            for gid, title, inst in rows if gid and title]


def watch(ctx) -> list:
    db = db_path(ctx)
    return [("file", db), ("file", db + "-wal")] if db else []
