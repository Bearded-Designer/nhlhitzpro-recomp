@echo off
setlocal
cd /d "%~dp0"
if exist "Engine\scan_rinks.py" cd /d "Engine"
title Hitz Eras - Map rink graphics
echo This makes a local report in Hitz_Eras. No files are uploaded.
echo If needed, the scanner downloads Pillow locally for texture thumbnails.
echo With no thumbnails it packs the 30 original NHL stadium files locally.
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 scan_rinks.py %*
) else (
  python.exe scan_rinks.py %*
)
pause
