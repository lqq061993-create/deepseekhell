param([Parameter(Mandatory=$true)][string]$LegacyDll)
$ErrorActionPreference='Stop'
$base=Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N'))
$folder=Join-Path $base 'Mods/DFY_BlueWhale'
New-Item -ItemType Directory -Path $folder|Out-Null
$dest=Join-Path $folder 'DFY_BlueWhale.dll'
Copy-Item -LiteralPath $LegacyDll -Destination $dest
function RunAction($action){
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot/../Installer/Native.ps1" -Action $action -ProfileRoot $base
    if($LASTEXITCODE){throw "Failed $action"}
}
RunAction install
if(Get-ChildItem $base -Filter '*.dll' -Recurse){throw 'Game can still discover a legacy DLL'}
RunAction restore
if((Get-FileHash $dest).Hash -ne (Get-FileHash $LegacyDll).Hash){throw 'Legacy DLL not restored'}
Write-Output 'PASS: no loadable backup, legacy DLL restored byte for byte'
