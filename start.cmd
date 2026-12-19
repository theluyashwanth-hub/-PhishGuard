@echo off
setlocal
cd /d "%~dp0"
title PhishGuard local server
echo Starting PhishGuard in %CD%
set "PY=%LocalAppData%\Programs\Python\Python311\python.exe"
if not exist "%PY%" set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -u launch.py %*
if not errorlevel 1 exit /b 0
echo PhishGuard could not start. See the error below.
if exist startup.log type startup.log
echo If a module is missing, run "%PY%" -m pip install -r requirements.txt
pause
exit /b 1
