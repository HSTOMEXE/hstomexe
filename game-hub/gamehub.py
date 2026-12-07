#!/usr/bin/env python3
"""
Game Hub - one app for every game launcher on your PC.

Finds the games you have installed in Steam, Epic Games, GOG Galaxy, EA app,
Ubisoft Connect, Battle.net, Riot Client, Rockstar Games Launcher, Amazon Games
and the Xbox app, shows them in one library, and starts them through the right
launcher. It tracks your playtime, lives in the tray, and can close launchers
when you're done playing.

    python gamehub.py              open the app
    python gamehub.py --tray       start in the tray (used by "Start with Windows")
    python gamehub.py --demo       sample library (nothing is launched)
    python gamehub.py --list       print the games found and exit
    python gamehub.py --self-test  check everything works, print a JSON report

Only the Python standard library is used. The code lives in the hub/ folder;
the window is a small local web page (web/) shown in an Edge/Chrome app window.
"""
import sys

from hub.app import main

if __name__ == "__main__":
    sys.exit(main())
