@echo off
rem Builds dist\GameHub.exe (needs Python 3.10+ from python.org).
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython

echo Installing PyInstaller...
%PY% -m pip install --upgrade pyinstaller || goto failed
echo Building GameHub.exe...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name GameHub --icon assets\icon.ico --add-data "web;web" --add-data "assets;assets" gamehub.py || goto failed
echo.
echo  Done! Your app is here: %~dp0dist\GameHub.exe
echo.
pause
exit /b 0

:nopython
echo Python is not installed. Get it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" during setup.
pause
exit /b 1

:failed
echo.
echo  The build failed. Scroll up to see why.
pause
exit /b 1
