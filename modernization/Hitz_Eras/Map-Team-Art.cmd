@echo off
setlocal
cd /d "%~dp0"
if exist "Engine\team_art.py" cd /d "Engine"
title Hitz Eras - Team artwork inventory
echo This makes a local report in Hitz_Eras. No files are uploaded.
echo If needed, the scanner downloads Pillow locally for texture thumbnails.
echo Only the hi-res logos and jerseys folders are scanned. This does not change game artwork.
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 team_art.py %*
) else (
  python.exe team_art.py %*
)
pause
