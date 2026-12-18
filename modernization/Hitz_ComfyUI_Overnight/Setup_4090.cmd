@echo off
setlocal
cd /d "%~dp0"
echo Hitz local audio setup. Downloads the models and runtime once.
py -3.12 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3.12 install_local.py %*
  goto done
)
py -3.11 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3.11 install_local.py %*
  goto done
)
python install_local.py %*
:done
if errorlevel 1 (
 echo Setup failed. Check the messages above and START_HERE.txt.
 pause
 exit /b 1
)
pause
