@echo off
rem Starts Game Hub from source (needs Python 3.10+ from python.org).
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 gamehub.py & exit /b 0)
where pythonw >nul 2>nul && (start "" pythonw gamehub.py & exit /b 0)
where py >nul 2>nul && (start "" py -3 gamehub.py & exit /b 0)
echo.
echo  Python is not installed.
echo.
echo  Either download the ready-made GameHub.exe (see README.md),
echo  or install Python from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH" during setup.
echo.
pause
