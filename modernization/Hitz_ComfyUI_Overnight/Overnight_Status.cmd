@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I -X utf8 Comfy\status.py
  goto done
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3 -I -X utf8 Comfy\status.py
  goto done
)
python -I -X utf8 Comfy\status.py
:done
if not errorlevel 1 exit /b 0
if errorlevel 1 echo See OVERNIGHT.txt for instructions.
pause
