@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=%CD%\src
if not exist diagnostics mkdir diagnostics
python tools\run_diagnostics.py
echo.
echo Done. Check the diagnostics folder.
echo.
pause
endlocal
