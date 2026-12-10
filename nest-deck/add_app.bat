@echo off
rem Drag app shortcuts / .exe files onto this file to add them as buttons.
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
if not exist ".venv\Scripts\python.exe" (
  echo Run start.bat once first.
  pause
  exit /b 1
)
if "%~1"=="" (
  echo Drag app icons onto add_app.bat to add them.
  pause
  exit /b 0
)
".venv\Scripts\python.exe" nestdeck.py --add %*
timeout /t 3 >nul
