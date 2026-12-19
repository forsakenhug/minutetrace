@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (runtime\python.exe -X utf8 app.py) else (python -X utf8 app.py)
if errorlevel 1 pause
