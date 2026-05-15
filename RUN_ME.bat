@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=%CD%\src
if not exist logs mkdir logs
if not exist exports mkdir exports
if not exist diagnostics mkdir diagnostics
python -m pdf_corpus_workstation
if errorlevel 1 (
  echo.
  echo The application exited with an error. Run tools\run_diagnostics.py and send the generated report.
  echo.
  pause
)
endlocal
