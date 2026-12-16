@echo off
setlocal
REM ==========================================
REM    MOTO-RATER DASHBOARD - DESKTOP WINDOW
REM    Opens the dashboard in its own window (desktop.py) instead of the browser.
REM    Uses venv\ or the portable python_env\ that Launch_Dashboard.bat installs.
REM ==========================================
pushd "%~dp0"

set "PY="
if exist "python_env\.installed" set "PY=python_env"
if exist "venv\Scripts\python.exe" set "PY=venv\Scripts"
if not defined PY (
    echo Python is not installed for the dashboard yet.
    echo Run Launch_Dashboard.bat once, then start this file again.
    goto :fail
)

REM --- Install dependencies when an update changed them or the desktop packages are missing ---
set "INSTALL=0"
if exist ".deps_outdated" set "INSTALL=1"
"%PY%\python.exe" -c "import webview, psutil" >nul 2>nul || set "INSTALL=1"
if "%INSTALL%"=="1" (
    echo [System] Installing dependencies, please wait...
    "%PY%\python.exe" -m pip install -r requirements.txt --no-warn-script-location --quiet || goto :fail
    if exist ".deps_outdated" del ".deps_outdated"
)

start "" "%PY%\pythonw.exe" desktop.py
popd
exit /b 0

:fail
echo.
echo [ERROR] The desktop window was not started.
pause
popd
exit /b 1
