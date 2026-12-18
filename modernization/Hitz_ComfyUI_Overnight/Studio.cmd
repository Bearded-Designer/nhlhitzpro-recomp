@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run Setup_4090.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio.py %*
pause
