@echo off
setlocal
cd /d "%~dp0"
echo NHL Hitz Pro   2026-27    Exhibition test 02
echo Close the game first. This creates a new game folder with separate saves.
echo You will need about 2 GB per lineup plus about 5 GB if you copy the full texture pack.
echo.
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 install.py
) else (
  powershell.exe -NoLogo -NoProfile -File "%~dp0Setup.ps1"
)
if errorlevel 1 echo If Windows blocks PowerShell, run python install.py from this folder.
pause
