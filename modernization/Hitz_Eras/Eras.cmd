@echo off
setlocal
cd /d "%~dp0"
if exist "Engine\play_eras.py" cd /d "Engine"
title Hitz Eras - Exhibition
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 play_eras.py %*
) else (
  python.exe play_eras.py %*
)
if errorlevel 1 (
  echo.
  echo For a missing Python command, install Python 3.9 or newer for Windows.
  echo Keep the entire ZIP extracted and select your original US game folder.
  pause
)
