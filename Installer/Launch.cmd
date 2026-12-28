@echo off
setlocal DisableDelayedExpansion
set "csc=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%csc%" set "csc=%SystemRoot%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%csc%" (
 echo Microsoft .NET Framework 4.x compiler missing.
 exit /b 2
)
set "work=%TEMP%\DFY_Launch_%RANDOM%_%RANDOM%_%RANDOM%"
mkdir "%work%" || exit /b 3
"%csc%" /nologo /noconfig /target:exe /platform:anycpu /optimize+ /codepage:65001 /r:System.dll /r:System.Core.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /out:"%work%\PavilionSetup.exe" "Installer\Setup.cs"
if errorlevel 1 (
 rmdir "%work%"
 exit /b 4
)
"%work%\PavilionSetup.exe" %1
set "result=%errorlevel%"
del "%work%\PavilionSetup.exe"
rmdir "%work%"
exit /b %result%
