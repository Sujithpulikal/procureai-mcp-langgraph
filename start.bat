@echo off
cd /d "%~dp0"
py -3.12 -V >nul 2>&1
if not errorlevel 1 (
  py -3.12 start.py
) else (
  python start.py
)
pause
