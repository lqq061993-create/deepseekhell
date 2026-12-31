@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer\Native.ps1" -Action restore
set "result=%errorlevel%"
pause
exit /b %result%
