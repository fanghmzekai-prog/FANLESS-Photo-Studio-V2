@echo off
setlocal
set PYTHONUTF8=1
set PYTHONDONTWRITEBYTECODE=1
"%~dp0.venv\Scripts\python.exe" "%~dp0.agents\skills\fanless-photo-studio-v3\scripts\studio.py" %*
exit /b %errorlevel%
