@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer\Native.ps1" -Action status
set "result=%errorlevel%"
pause
exit /b %result%
