@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=%CD%\src
if not exist diagnostics mkdir diagnostics
python tools\run_export_layout_stress_test.py
echo.
echo Done. Check the diagnostics folder.
echo.
pause
endlocal
