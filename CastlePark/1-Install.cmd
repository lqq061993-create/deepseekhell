@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Cangsun.ps1" -Action Install
if errorlevel 1 echo FAILED
pause
