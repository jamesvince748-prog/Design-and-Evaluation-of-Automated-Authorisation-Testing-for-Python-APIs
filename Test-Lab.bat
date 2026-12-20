@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start-Lab.bat once before running these tests.
 pause
 exit /b 1
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pytest -q && "%PY%" -m lab.study --verify evidence && "%PY%" -m lab.study && "%PY%" tools\reconcile.py --repeat
if errorlevel 1 (
 echo A check failed. Read the output above.
 pause
 exit /b 1
)
echo All checks completed. Reload the browser to view the new study.
pause
