@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" play.py %*
  goto done
)
if not exist "PLAYBACK.txt" (
  echo Run Setup_4090.cmd on the rendering computer first.
  pause
  exit /b 1
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3 play.py %*
  goto done
)
python play.py %*
:done
pause
