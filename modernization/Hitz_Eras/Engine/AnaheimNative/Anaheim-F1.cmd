@echo off
setlocal
cd /d "%~dp0"
title Hitz Eras - Anaheim lighting test
echo Offline Exhibition. Choose modern Anaheim at home in the Eras picker.
echo An initial source build needs Git, 64-bit Python 3.12, CMake and Visual Studio 2022 C++.
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3.12 launch.py %*
) else (
  python.exe launch.py %*
)
if errorlevel 1 pause
