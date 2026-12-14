# 🎮 Game Hub

**One app for every game launcher on your PC.** Game Hub finds the games you have
installed in all your launchers, shows them in one library, and starts any of them
with one click. It counts your playtime, shows which of your Steam friends are playing what,
waits in the tray so it opens instantly, and can close the launchers for you when you're done playing.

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

The plan behind the app, and ideas for later, are in [ROADMAP.md](ROADMAP.md).

## What you can do

**Play**
- **Home is the game you're playing** (or played last), full screen: its artwork fills the window,
  with a big **Play** button, **Favorite**, and what it is (store, genres, your playtime).
- **Switch games from the top bar**: round icons of what you play lately. Click one and the artwork fades
  over to that game.
- **One click to play**: hover a game and press ▶, or type a few letters in search and press <kbd>Enter</kbd>.
- **"Starting…" shows at once**, and the game gets a green *Playing* badge as soon as it's running.
- **Launch profiles**: give a game extra ways to start, like *Windowed* (`-windowed`) or a mod loader.
  They appear next to its Play button.
- **GOG games can start directly**, skipping GOG Galaxy, from the same Play menu.

**Your library**
- **Posters for every game**, with the store in the corner and a ⭐ for favorites. One row of buttons
  shows each launcher with how many games it has: click one to see just those (they glide into place).
- **Show**: all games, **Favorites**, **Recently played**, **Friends are playing**, and **Hidden** for DLC,
  tools and test servers.
- **Grid or list view**, a size slider for the posters, and sorting A–Z, by recently played,
  by most played, or by launcher.
- **A page for every game**: scroll down from the artwork for **About** (the game's description),
  **Details** (developer, publisher, genre, release date, rating, your playtime), **Screenshots**
  (click one to see it big), your recent sessions, and where it's installed. A small bar with Play
  follows you down the page.
- **Customize wallpaper**: use one of the game's screenshots, or any picture of your own, as the
  game's background. *Default* goes back to the usual one.
- **Surprise me** picks a random game when you can't decide.
- **New games appear by themselves**: Game Hub notices when a launcher installs or removes a game.

**Steam friends**
- **Who's online, in a bar on the right**: your friends' profile pictures, the ones playing first,
  with a small picture of the game they're in.
- **On your games**: a game a friend is playing shows their picture on its poster and on its page
  ("Nyx and Kairo are playing now"). *Show → Friends are playing* lists just those games.
- Click a friend to open the game they're playing, or their Steam profile if you don't have it.
- Needs a free Steam Web API key (see below). Game Hub only reads what your friends' profiles show publicly.

**Playtime**
- Counted automatically, **even for games you start from Steam or a desktop shortcut**.
- Game Hub only looks at the list of running programs, the same list Task Manager shows. It never
  touches a game's files or memory, so anti-cheat has nothing to complain about.

**Launchers**
- See which launchers are running, open or close any of them, or close them all at once.
- **Close launchers after playing** (off until you turn it on): when you quit a game, Game Hub closes
  the launcher it opened for it. It waits a minute first so your saves can sync to the cloud, and leaves
  launchers alone while you're still playing something else.

**Always there**
- **Lives in the tray**: closing the window keeps Game Hub running by the clock, so it opens instantly
  and keeps counting playtime. Right-click the tray icon for your recent games.
- **<kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>G</kbd> opens it from anywhere**, even from inside a game.
- **Start with Windows** if you like (Settings → General).

**Artwork**
- **Automatic** for Steam games, and for most other games too (Game Hub finds them on the Steam store by name).
- Add a free **SteamGridDB key** (see below) to get pictures for almost everything else.
- Four pictures per game: **cover** (tall), **background** (wide), **logo** and **icon**.
  Set your own in *Edit*: a file on your PC or a web link.

**Make it yours**
- Three themes: **Midnight**, **OLED black** and **Slate**, plus accent colors.
- **Controller support**: move around with the d-pad or stick, A to open, X to play (see the controls below).
- Optional soft **sounds** when you move around and start a game (off by default, switch them on in Settings).
- **Scripts**: run a program or `.bat` file before a game starts and after you stop playing
  (switch HDR on and off, close a chat app, start a recorder…). For every game, or just one (Edit → Advanced).

**Your data, everywhere**
- Favorites, playtime, edits and settings live in one folder. **Move it into OneDrive** (Settings → Your data)
  and every PC with Game Hub shares the same library.
- Game Hub keeps a **daily backup** of your library for the last two weeks.
- **Inspect** (any game's ⋯ menu) shows exactly how Game Hub starts the game, how it spots that you're
  playing, where its pictures came from, and what your scripts printed. Handy when something's off.

## Controls

| Keyboard | |
|---|---|
| <kbd>/</kbd> or <kbd>Ctrl</kbd>+<kbd>F</kbd> | Search |
| <kbd>Enter</kbd> in search | Play the first result |
| Arrow keys | Move around |
| <kbd>Enter</kbd> on a game | Open its page |
| <kbd>Space</kbd> on a game | Play it |
| <kbd>[</kbd> / <kbd>]</kbd> | Previous / next game (on a game's page) or launcher (in the library) |
| <kbd>Esc</kbd> or <kbd>Backspace</kbd> | Back |
| Right-click a game | More options |

| Controller | |
|---|---|
| D-pad or left stick | Move around |
| **A** | Open / choose |
| **B** | Back |
| **X** | Play the selected game |
| **Y** | Favorite |
| **LB / RB** | Previous / next game (on a game's page) or launcher (in the library) |
| **Menu** (☰) | The selected game's options |
| **View** (⧉) | Search |

## Get it

### Option A: download the ready-made app (easiest)

1. On GitHub, open this repository's **Releases** (right side of the main page) and download
   **`GameHub.exe`** from the **Game Hub** release.
   *(Before this folder is merged into `main`, the build is under **Actions → Game Hub (Windows build)**
   → latest run → **Artifacts → GameHub-windows**.)*
2. Double-click `GameHub.exe`. Put it anywhere, e.g. your Desktop. Nothing else needs installing.

> Windows may say **"Windows protected your PC"** because the app isn't signed by a company.
> Click **More info → Run anyway**. This only happens the first time.

**Updating:** download the new `GameHub.exe` and double-click it, even while the old one is running.
It closes the old Game Hub, copies itself over the old `GameHub.exe` (so your shortcuts and *Start with
Windows* open the new version) and says so in the window. Your games, favorites, settings and playtime
stay as they are. Afterwards you can delete the file you downloaded.

### Option B: run it with Python

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/)
   and tick **"Add python.exe to PATH"** during setup.
2. Double-click **`Start Game Hub.bat`** in this folder.

To make your own `GameHub.exe`, double-click **`build_exe.bat`**; it ends up in `dist\`.

### Optional: a SteamGridDB key for more artwork

1. Sign in at [steamgriddb.com](https://www.steamgriddb.com/) (it's free).
2. Open **Preferences → API** and click **Generate API key**.
3. Paste the key into Game Hub: **Settings → Artwork → SteamGridDB key → Save**.

The key stays in Game Hub's settings on your PC. Never paste it into a chat or send it to anyone.

### Optional: see your Steam friends

1. Open [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey) and sign in to Steam.
   For *Domain Name* type anything, like `localhost`, tick the box and click **Register**.
2. Copy the key and paste it into Game Hub: **Settings → Steam friends → Steam Web API key → Save**.
3. Game Hub uses the Steam account last signed in on this PC. For another one, paste its profile link
   under **Your Steam profile**.
4. Steam only shares a friends list that is **public**: in Steam, *Edit Profile → Privacy Settings →
   Friends List → Public*. Settings → Steam friends → **Status** says if something's missing.

Like the SteamGridDB key, this key stays on your PC: don't paste it into a chat or send it to anyone.

## Good to know

- **Windows 10/11.** The window opens in Microsoft Edge's app mode (Edge comes with Windows), so it
  looks like a normal app with no tabs or address bar. Chrome works too.
- **Closing the window** keeps Game Hub in the tray (you can turn that off in Settings; it then closes
  a few seconds after its window). To quit completely, right-click the tray icon → **Quit Game Hub**.
  Opening Game Hub again while it's running just brings the window back.
- **Game Hub never asks for your launcher passwords** and doesn't log in anywhere. Launchers stay signed in
  on their own, as usual.
- **What leaves your PC:** to find artwork and game info, Game Hub looks up game *names* on the Steam store
  and loads pictures, descriptions and screenshots from Steam's servers, and pictures from SteamGridDB if
  you added a key. With a Steam Web API key, it asks Steam for your friends list and who's playing what,
  about once a minute while the window is open. Nothing else. *Game info from the Steam store* and
  *Show your Steam friends* can be switched off in Settings.
- **Closing a launcher** can also close a game you started from it, so Game Hub asks first.
- **Where your things are saved:**
  - Library and settings: `%APPDATA%\GameHub` (or the folder you picked in Settings → Your data),
    with daily backups in its `backups` folder.
  - Pictures, the saved game list and the log: `%LOCALAPPDATA%\GameHub`. If something goes wrong,
    `gamehub.log` there says what happened (Settings → About → Open log).

### If a game doesn't show up or doesn't start

- Make sure it's fully installed in its launcher. Game Hub notices new games within about 15 seconds;
  **Rescan** (the ↻ button) makes it look everywhere again right away.
- Open the game's ⋯ menu → **Inspect** to see how Game Hub starts it and what it found.
- Some EA, Battle.net and Rockstar games only open their launcher instead of starting directly.
  Click Play there once, or open the game in Game Hub → **Edit** → **Start with** and pick the game's `.exe`.
- Playtime not counted? In **Edit → Advanced**, tell Game Hub which program to look for
  (for example `GameName.exe`).
- Still missing? Use **Add game** and pick its `.exe` or shortcut.

## For developers

```
python gamehub.py              # open the app
python gamehub.py --tray       # start in the tray (what "Start with Windows" uses)
python gamehub.py --demo       # sample library, nothing is launched
python gamehub.py --list       # print the games found and exit
python gamehub.py --self-test  # check everything works, print a JSON report
python -m unittest discover tests
```

Only the Python standard library is used. The code is in `hub/`:

| File | What it does |
|---|---|
| `app.py` | Starts everything: command line, logging, the background threads |
| `stores/` | One file per launcher: finds its games and says how to start them |
| `scan.py`, `library.py` | Runs the launcher files, merges the results with your edits and stats, notices changes |
| `tracker.py`, `procs.py` | Playtime: matches running programs to games, ends sessions, closes launchers afterwards |
| `launch.py` | Starting games and launchers, launch profiles, scripts |
| `art.py` | Artwork: your pictures → Steam → SteamGridDB, cached on disk |
| `meta.py` | Game info from the Steam store: description, details, screenshots (kept for a month) |
| `friends.py` | Steam friends through the Steam Web API: who's online and what they're playing |
| `data.py` | `library.json` and `settings.json`: safe saving, backups, moving the data folder |
| `server.py` | The local server for the window |
| `tray.py`, `window.py`, `system.py` | Windows bits: tray icon and hotkey, the app window, Start with Windows |
| `upgrade.py` | Updating by double-click: a newer GameHub.exe closes an older running one and replaces its file |
| `selftest.py`, `demo.py` | `--self-test` and the `--demo` library |

Each launcher is read from its own records: Steam's `libraryfolders.vdf` and app manifests, Epic's `.item`
manifests, the Windows registry (GOG, Ubisoft, Rockstar), *Apps & features* entries (Battle.net, Riot, EA),
Amazon's SQLite database and `Get-AppxPackage` (Xbox). The game list is saved, so the window shows your
library at once while a fresh scan runs in the background; after that, Game Hub only re-reads a launcher
when its files change.

The window is a plain HTML/CSS/JS page (`web/`) served on `127.0.0.1`. The server only answers requests
to `127.0.0.1`/`localhost` that carry a secret token generated at each start, and the page's Content
Security Policy only allows its own scripts, so websites you visit can't control Game Hub. The GitHub
Actions workflow runs the tests on Windows, then builds and self-tests `GameHub.exe` on every change.
