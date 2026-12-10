@echo off
rem Nest Deck - first run sets up Python packages, then starts the server.
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
if not exist ".venv\Scripts\python.exe" (
  echo [Nest Deck] Setting up for the first time...
  where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
  if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Python 3.10+ is not installed. Get it from https://www.python.org/downloads/
    echo  - tick "Add python.exe to PATH" during install, then run start.bat again.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
".venv\Scripts\python.exe" nestdeck.py %*
pause
