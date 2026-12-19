@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set PYTHONUTF8=1
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
  if not errorlevel 1 (
    py -3 app.py %*
    exit /b
  )
)
where python >nul 2>&1
if not errorlevel 1 (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
  if not errorlevel 1 (
    python app.py %*
    exit /b
  )
)
echo MinuteTrace requires Python 3.11 or later.
echo O MinuteTrace precisa do Python 3.11 ou mais recente.
echo MinuteTrace necesita Python 3.11 o una version posterior.
exit /b 2
