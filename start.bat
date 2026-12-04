@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Local Python environment missing. See README.md for offline setup.
    exit /b 1
)
echo Starting OKhe at http://127.0.0.1:8000
".venv\Scripts\python.exe" -m app.main
if errorlevel 1 (
    echo OKhe failed to start. Check the error above.
    pause
    exit /b 1
)
endlocal
