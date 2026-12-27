@echo off
chcp 65001 >nul
set "PY=C:\Users\19480\.workbuddy\binaries\python\versions\3.13.12\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0fix_vscode.py" %*
echo.
pause
