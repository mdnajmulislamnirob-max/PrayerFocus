@echo off
setlocal
cd /d "%~dp0"
py -3 prayer_focus.py
if errorlevel 1 pause
endlocal
