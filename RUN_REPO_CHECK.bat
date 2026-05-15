@echo off
setlocal
cd /d "%~dp0"
python tools\check_repo_readiness.py
pause
