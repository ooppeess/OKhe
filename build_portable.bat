@echo off
setlocal
cd /d "%~dp0"
echo Build on an authorized Windows x64 development PC only.
echo No real data is included. Internet is needed for build dependencies.
py -3.12 -m venv .venv-build
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
if exist "dist\OKhe" (
    echo Move the previous dist\OKhe folder elsewhere before building.
    goto fail
)
".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --console --name OKhe --add-data "static;static" --add-data "templates;templates" --collect-submodules uvicorn portable_entry.py
if errorlevel 1 goto fail
mkdir "dist\OKhe\samples"
if errorlevel 1 goto fail
copy /y "tests\fixtures\synthetic_tenpay.tsv" "dist\OKhe\samples\synthetic_tenpay.tsv" >nul
if errorlevel 1 goto fail
copy /y "PORTABLE.md" "dist\OKhe\PORTABLE.md" >nul
if errorlevel 1 goto fail
echo Candidate package in dist\OKhe. Test before distribution.
pause
exit /b 0
:fail
echo Build failed. Do not distribute an incomplete package.
pause
exit /b 1
