@echo off
setlocal
cd /d "%~dp0"
echo Personal PC synthetic test setup. Requires internet and Python 3.12.
echo Do not use this script on restricted networks or with real case data.
pause
py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
echo Tests passed. Run start.bat and visit http://127.0.0.1:8000
pause
exit /b 0
:fail
echo Setup or tests failed. Copy the error text without any personal data.
pause
exit /b 1
