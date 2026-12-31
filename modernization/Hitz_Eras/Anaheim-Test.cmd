@echo off
setlocal
title Hitz Eras - Anaheim test
set "TEST=%~dp0Engine\AnaheimNative\tonight.py"
if not exist "%TEST%" goto incomplete
py.exe -3.12 -c "import sys;sys.exit(sys.maxsize < 2**32)" >nul 2>&1
if not errorlevel 1 goto pinned
python.exe -c "import sys;sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto fallback
py.exe -3 -c "import sys;sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto other
echo Install 64-bit Python 3.12 with the Python launcher, then reopen this file.
goto failed
:incomplete
echo Extract the entire ZIP to a short writable folder such as C:\Games\Eras06.
goto failed
:pinned
py.exe -3.12 -B "%TEST%" %*
goto done
:fallback
python.exe -B "%TEST%" %*
goto done
:other
py.exe -3 -B "%TEST%" %*
:done
if not errorlevel 1 exit /b 0
:failed
if "%~1"=="" pause
exit /b 1
