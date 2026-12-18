@echo off
setlocal
cd /d "%~dp0"
if exist "Engine\play_eras.py" cd /d "Engine"
title Hitz Eras - Optional native Windows build
echo This builds and runs the optional in-game F1 menu using your USA copy.
echo First build requires Git, Python 3.12, CMake, Visual Studio 2022 C++ and internet.
echo For the standard recomp and the pregame picker, run Eras.cmd instead.
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3.12 play_eras.py --native %*
) else (
  python.exe play_eras.py --native %*
)
if errorlevel 1 pause
