param([string]$ProfileRoot=(Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())))
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$engine=if($PSVersionTable.PSEdition -eq 'Core'){Join-Path $PSHOME 'pwsh'}else{Join-Path $PSHOME 'powershell.exe'}
function RunInstall([string]$action,[bool]$success=$true){
    & $engine -NoProfile -ExecutionPolicy Bypass -File "$root/Installer/Native.ps1" -Action $action -ProfileRoot $ProfileRoot
    if (($LASTEXITCODE -eq 0) -ne $success) {throw "unexpected result $action"}
}
if(Test-Path $ProfileRoot){throw "Use a new empty test path"}
New-Item -ItemType Directory $ProfileRoot |Out-Null
RunInstall check
RunInstall install
RunInstall status
RunInstall install
$f=Get-ChildItem "$ProfileRoot/ImportedData/WhaleBayCity" -Filter '*.Prefab'|Select-Object -First 1
$raw=[IO.File]::ReadAllBytes($f.FullName)
Add-Content $f.FullName 'edit'
RunInstall install $false
RunInstall restore $false
[IO.File]::WriteAllBytes($f.FullName,$raw)
RunInstall restore
if(Test-Path $f.FullName){throw 'unexpected file after restore'}
Write-Output 'PASS: isolated install, status, repeat, foreign changes, restore'
