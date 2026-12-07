# Game Hub: the plan

**The idea:** one fast, good-looking app that holds every game from every launcher. You open it, pick a
game, play. It remembers what you play and how long, tidies up the launchers afterwards, and stays out of
the way the rest of the time.

## Principles

**Fast**
- Show the saved library at once, then check the launchers in the background and update quietly.
- Load pictures lazily, and keep them on disk so they only download once.
- Stay in the tray so reopening is instant. A hidden window stops checking for updates.
- React to a click straight away ("Starting…"), even before the launcher wakes up.
- Notice new games by watching the launchers' own files, not by rescanning everything.
- Skip the launcher when a game doesn't need it (DRM-free GOG games).

**Good-looking**
- Dark and minimal, with the game art doing the talking: 2:3 covers, 16:9 backgrounds, logos, icons.
- Grid, list and a page per game, with a "Jump back in" row at the top.
- Each game page is tinted with its cover's main color.
- Short animations (under 200 ms), Segoe UI Variable, themes and accent colors.
- Works with a controller, with optional sounds.

**Safe**
- Never ask for or store launcher passwords.
- Playtime comes only from the list of running programs: never touch a game's files or memory.
- Only the PC itself can talk to the app (local address, secret token, strict page policy).
- Your data is plain JSON you can read, copy, back up, or sync with OneDrive.

## Milestones

| # | Milestone | Status |
|---|---|---|
| 1 | Find games in every launcher, one library, launch them | ✅ v1 |
| 2 | Saved library for instant start, cover art (Steam + SteamGridDB), pictures cached on disk | ✅ v2 |
| 3 | Playtime, tray, close launchers after playing | ✅ v2 |
| 4 | Animations, controller, themes | ✅ v2 |

## What's in version 2

- [x] Code split into a `hub/` package: one file per launcher, the server, library, tracker, artwork, data
- [x] Instant start from the saved game list, a scan in the background, and the window updates by itself
- [x] Launchers watched for changes every 15 s, so new and removed games show up without Rescan
- [x] Tray icon with recent games, Ctrl+Alt+G from anywhere, Start with Windows, single running copy
- [x] Playtime for every game, even ones started outside Game Hub; sessions and history per game
- [x] Close launchers after playing: only those Game Hub opened, after a wait for cloud saves
- [x] Artwork: your picture → Steam (local cache, then Steam's servers) → SteamGridDB; 4 slots per game;
      remembers misses for two weeks; skips an unreachable server for a minute instead of hanging
- [x] Game page with background, logo, tinted Play button, stats, recent sessions and details
- [x] List view, sorting, cover size slider, Jump back in, Hidden list, Surprise me
- [x] Launch profiles (extra options or a whole command) and "Start directly" for GOG games
- [x] Scripts before and after playing, for all games or one game, with the game's details passed along
- [x] Inspect panel: how a game starts, how playtime is detected, where pictures came from, script output
- [x] Data folder you can move (e.g. into OneDrive), with daily backups for two weeks
- [x] Themes (Midnight, OLED black, Slate), accent colors, optional sounds
- [x] Controller: d-pad/stick, A open, B back, X play, Y favorite, LB/RB lists, Menu, View
- [x] Keyboard: `/` search, Enter plays the top result, arrows move, Esc goes back
- [x] Tests (45), `--self-test`, and a Windows build on GitHub that checks the finished `GameHub.exe`

## Ideas for later

Not built yet. Pick any of these when the PC is up and running.

- **TV mode**: full screen, bigger covers, made for the couch and a controller.
- **Collections**: your own shelves like "Co-op with friends", "Backlog" or "Finished".
- **Playtime charts**: hours per week, most played this month.
- **Import Steam playtime**: bring in the hours Steam already counted (needs a free Steam Web API key).
- **More launchers**: itch.io, Humble App, Legacy Games, emulators such as RetroArch.
- **Instant change notices**: let Windows tell Game Hub the moment a launcher's folder changes, instead of
  checking every 15 seconds.
- **Updates from inside the app**: check the GitHub release for a newer `GameHub.exe`.
- **A signed exe**, so Windows stops warning on the first start. This needs a paid code-signing certificate.

## When the PC is working

1. Ask Claude to upload the code to GitHub. The workflow then tests it on a real Windows machine and builds
   `GameHub.exe`.
2. Download `GameHub.exe` (see the README), run it, and check that every launcher's games show up.
3. Optional: add a SteamGridDB key in Settings → Artwork for more pictures.
4. Tell Claude about anything that's missing, slow or wrong, and pick the next idea from the list above.
