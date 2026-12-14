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
- Dark first, with the game art doing the talking: 16:9 backgrounds that fill the window, 2:3 posters,
  logos, round icons. Glass panels float over the art.
- Four zones: a slim rail on the left, a quick switcher and status at the top, the page in the middle,
  and friends on the right.
- Each game page is tinted with its cover's main color.
- Short animations (under 400 ms, none if Windows asks for less motion), Segoe UI Variable, themes and accent colors.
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
| 5 | New look: full-screen game pages, quick switcher, posters with store filters | ✅ v3 |
| 6 | Game info and screenshots from the Steam store, wallpapers, Steam friends | ✅ v3 |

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

## What's in version 3

- [x] New layout: floating rail (Home, Library, Launchers, Settings), a top bar with the quick switcher,
      what's running, search and you, and a friends bar on the right
- [x] Home is a full-screen game page: the background fills the window with layered shading, pills for
      store, genres and playtime, the logo or a big title, Play, Favorite, Edit and ⋯
- [x] Quick switcher: round icons of what you play lately; the open game grows and shows its name, and
      the background fades over (the next picture is loaded before it shows)
- [x] Below the artwork: About, a Details grid, Screenshots (full-size viewer with arrows), Customize
      wallpaper (Default, any screenshot, or your own picture), sessions and install details
- [x] A compact bar with Play, Open folder and ⋯ follows you down a game page
- [x] Library: count badge, a button per launcher with live counts, Show and Sort menus, 2:3 posters with
      the store and favorite badges, hover lift, and posters that glide into place when a filter changes
- [x] Game info from the Steam store (no key needed): description, developer, publisher, genres, release
      date, rating and up to 8 screenshots; kept for a month; other launchers' games matched by name
- [x] Steam friends (free Steam Web API key): who's online and playing what, profile pictures on the
      games they play, a friends list, and "Friends are playing" in the library
- [x] Keyboard `[` `]` and controller LB/RB switch games on a game page and launchers in the library
- [x] Tests (71), `--self-test` checks the new parts too
- [x] 3.0.1: updating by double-click. A newer `GameHub.exe` closes an older one that's running, copies
      itself over the old file and keeps Start with Windows pointing there; the Windows build tests it
      against the real 2.0.0 exe (93 tests)

## Ideas for later

Not built yet. Pick any of these when the PC is up and running.

- **TV mode**: full screen, bigger covers, made for the couch and a controller.
- **Collections**: your own shelves like "Co-op with friends", "Backlog" or "Finished".
- **Playtime charts**: hours per week, most played this month.
- **Import Steam playtime**: bring in the hours Steam already counted (uses the same Steam Web API key as friends).
- **Join a friend**: a button that starts the game a friend is playing and opens their Steam profile.
- **More launchers**: itch.io, Humble App, Legacy Games, emulators such as RetroArch.
- **Instant change notices**: let Windows tell Game Hub the moment a launcher's folder changes, instead of
  checking every 15 seconds.
- **Updates from inside the app**: check the GitHub release for a newer `GameHub.exe`.
- **A signed exe**, so Windows stops warning on the first start. This needs a paid code-signing certificate.

## When the PC is working

1. Ask Claude to upload the code to GitHub. The workflow then tests it on a real Windows machine and builds
   `GameHub.exe`.
2. Download `GameHub.exe` (see the README), run it, and check that every launcher's games show up.
3. Optional: add a SteamGridDB key in Settings → Artwork for more pictures, and a Steam Web API key
   in Settings → Steam friends to see your friends.
4. Tell Claude about anything that's missing, slow or wrong, and pick the next idea from the list above.
