@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Restore-FBX.ps1"
if errorlevel 1 echo RESTORE FAILED
pause
