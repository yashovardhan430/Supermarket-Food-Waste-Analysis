@echo off
setlocal
cd /d "%~dp0"
if not exist "private" mkdir private
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>&1
if errorlevel 1 (
 python -m venv .venv
) else (
 py -3 -m venv .venv
)
if errorlevel 1 goto failed
:deps
".venv\Scripts\python.exe" -c "import pandas" >nul 2>&1
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r analysis/requirements.txt
if errorlevel 1 goto failed
if exist "private\inventory.csv" (
 ".venv\Scripts\python.exe" analysis/run.py private\inventory.csv
 if errorlevel 1 goto failed
 start "" "private\index.html"
) else (
 ".venv\Scripts\python.exe" analysis/run.py
 if errorlevel 1 goto failed
 start "" "index.html"
)
pause
exit /b 0
:failed
echo Refresh failed. Check the message above. Previous results may be stale.
pause
exit /b 1
