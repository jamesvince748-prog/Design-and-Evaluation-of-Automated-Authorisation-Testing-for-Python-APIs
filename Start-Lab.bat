@echo off
setlocal
cd /d "%~dp0"
title Authorisation Lab - Shane Driushan Gomez
if exist ".venv\Scripts\python.exe" goto setup
py -3.12 -m venv .venv 2>nul
if errorlevel 1 python -m venv .venv
if errorlevel 1 goto failed
:setup
if exist ".venv\ready-v1" goto run
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-lock.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
echo Ready> ".venv\ready-v1"
:run
".venv\Scripts\python.exe" -m lab --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup failed. Check Python 3.12, internet access and the message above.
pause
exit /b 1
