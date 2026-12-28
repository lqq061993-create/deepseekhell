@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 2
call "Installer\Launch.cmd" check
set "result=%errorlevel%"
popd
pause
exit /b %result%
