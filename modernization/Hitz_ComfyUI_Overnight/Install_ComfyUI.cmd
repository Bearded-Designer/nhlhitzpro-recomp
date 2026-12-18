@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I -X utf8 Comfy\install.py %*
  goto done
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3 -I -X utf8 Comfy\install.py %*
  goto done
)
python -I -X utf8 Comfy\install.py %*
:done
if errorlevel 1 echo No further changes will be made. Check COMFY_START.txt.
pause
