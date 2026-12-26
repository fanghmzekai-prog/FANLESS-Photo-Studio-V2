@echo off
setlocal
set PYTHONUTF8=1
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
 echo Please install the project environment first. See README.md.
 pause
 exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0.agents\skills\fanless-photo-studio-v3\scripts\desktop.py" %*
