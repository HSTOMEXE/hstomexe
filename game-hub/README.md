# 🎮 Game Hub

**One app for every game launcher on your PC.** Game Hub finds the games you have
installed in all your launchers, shows them in one library, and starts any of them
with one click. It also opens and closes the launchers themselves.

| Launcher | Finds your games | Starts them through |
|---|---|---|
| Steam | ✅ every library folder | Steam |
| Epic Games | ✅ | Epic Games Launcher |
| GOG Galaxy | ✅ (also GOG games installed without Galaxy) | GOG Galaxy, or the game directly |
| EA app / Origin | ✅ | EA app |
| Ubisoft Connect | ✅ | Ubisoft Connect |
| Battle.net | ✅ Overwatch, Diablo, CoD, WoW, Hearthstone… | Battle.net |
| Riot Client | ✅ VALORANT, League of Legends… | Riot Client |
| Rockstar Games Launcher | ✅ GTA V, Red Dead 2… | Rockstar Games Launcher |
| Amazon Games | ✅ | Amazon Games |
| Xbox app / PC Game Pass | ✅ | Xbox app |
| Anything else | ➕ add it yourself (an `.exe`, a shortcut, or a link) | the game directly |

## What you can do

- **Play anything with one click**: click a game, or search and press <kbd>Enter</kbd>.
- **Search** across every launcher at once (press <kbd>/</kbd> to jump to search).
- **Favorites** ⭐, **Recently played**, and **Jump back in** for your latest games.
- **Filter by launcher**, and sort A–Z, by recently played, by most played, or by launcher.
- **Manage launchers**: see which ones are running, then open or close them (or close all at once).
- **Cover art is automatic** for most games, even ones not bought on Steam. Set your own picture with *Edit*.
- **Edit** any game: rename it, change its cover, or give it a custom launch command.
- **Hide** games you don't want to see (DLC, tools, test servers…).
- **Surprise me** picks a random game when you can't decide.
- Right-click any game for more options.

## Get it

### Option A: download the ready-made app (easiest)

1. On GitHub, open this repository's **Releases** (right side of the main page) and download
   **`GameHub.exe`** from the **Game Hub** release.
   *(Before this folder is merged into `main`, the build is under **Actions → Game Hub (Windows build)**
   → latest run → **Artifacts → GameHub-windows**.)*
2. Double-click `GameHub.exe`. Put it anywhere, e.g. your Desktop. Nothing else needs installing.

> Windows may say **"Windows protected your PC"** because the app isn't signed by a company.
> Click **More info → Run anyway**. This only happens the first time.

### Option B: run it with Python

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/)
   and tick **"Add python.exe to PATH"** during setup.
2. Double-click **`Start Game Hub.bat`** in this folder.

To make your own `GameHub.exe`, double-click **`build_exe.bat`**; it ends up in `dist\`.

## Good to know

- **Windows 10/11.** The window opens in Microsoft Edge's app mode (Edge comes with Windows), so it
  looks like a normal app with no tabs or address bar. Chrome works too.
- **Game Hub closes itself** a few seconds after you close its window. Opening it again while it's
  running just brings the window back.
- **New game installed?** Press **Rescan**.
- **Nothing leaves your PC** except one thing: to find cover art, Game Hub looks up game *names*
  on the Steam store and loads the pictures from Steam. No account or login is needed.
- **Closing a launcher** can also close a game you started from it, so Game Hub asks before it does.
- Your favorites, hidden games, added games and edits are saved in `%APPDATA%\GameHub\library.json`.
  If something goes wrong, `%APPDATA%\GameHub\gamehub.log` says what happened.

### If a game doesn't show up or doesn't start

- Make sure it's fully installed in its launcher, then press **Rescan**.
- Some EA, Battle.net and Rockstar games only open their launcher instead of starting directly.
  Click Play there once, or right-click the game in Game Hub → **Edit** → **Custom launch** and pick the game's `.exe`.
- Still missing? Use **Add game** and pick its `.exe` or shortcut.

## For developers

```
python gamehub.py              # open the app
python gamehub.py --demo       # sample library, nothing is launched
python gamehub.py --list       # print the games found and exit
python gamehub.py --self-test  # check everything works, print a JSON report
python -m unittest discover tests
```

`gamehub.py` uses only the Python standard library. It reads each launcher's own records:
Steam's `libraryfolders.vdf` and app manifests, Epic's `.item` manifests, the Windows registry
(GOG, Ubisoft, Rockstar), *Apps & features* entries (Battle.net, Riot, EA), Amazon's SQLite
database and `Get-AppxPackage` (Xbox). It then serves the UI in `web/` on `127.0.0.1`. The local
server only answers requests to `127.0.0.1`/`localhost` that carry a secret token generated at
each start, so websites you visit can't control it. The GitHub Actions workflow runs the tests
and builds and self-tests `GameHub.exe` on Windows on every change.
