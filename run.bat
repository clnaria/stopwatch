@echo off
rem Runs the app from source (requires the .venv created by build.bat).
cd /d "%~dp0"
start "" .venv\Scripts\pythonw.exe stopwatch.py %*
