# Build DFY_BlueWhale.dll against a local Cities: Skylines II install.
#
# One mod carries both local buildings: BlueWhalePavilionPark (8x8 landmark) and
# WhaleBayCity (50x76 station model). The game ships its own Mono profile in
# Cities2_Data/Managed, so the mod is compiled with the SDK's Roslyn csc against
# those assemblies instead of a .NET targeting pack.
#
# Usage: .\build\build.ps1 ["D:\steam\steamapps\common\Cities Skylines II"]
param([string]$GamePath = "D:\steam\steamapps\common\Cities Skylines II")
$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent
$managed = Join-Path $GamePath "Cities2_Data\Managed"
if (-not (Test-Path $managed)) { throw "Managed folder not found: $managed" }

$sdkRoot = Join-Path (Split-Path (Get-Command dotnet).Source -Parent) "sdk"
$csc = Get-ChildItem (Join-Path $sdkRoot "*\Roslyn\bincore\csc.dll") | Sort-Object FullName | Select-Object -Last 1
if (-not $csc) { throw "csc.dll not found under $sdkRoot" }

node (Join-Path $root "build\versions.cjs") $root
if ($LASTEXITCODE -ne 0) { throw "Version consistency check failed" }

$out = Join-Path $root "dist\DFY_BlueWhale"
$stage = Join-Path $root "dist\DFY.PavilionSetup"
New-Item -ItemType Directory -Force -Path $out, (Join-Path $root "build\obj"), (Join-Path $stage "Art\BlueWhalePavilionPark"), (Join-Path $stage "Art\WhaleBayCity"), (Join-Path $stage "Art\DroolingDragonStatue") | Out-Null
$rsp = Join-Path $root "build\obj\DFY_BlueWhale.rsp"

$lines = @(
  "-nologo", "-nostdlib+", "-target:library", "-langversion:latest", "-unsafe+",
  "-optimize+", "-deterministic+", "-debug:portable",
  "-out:`"$(Join-Path $out 'DFY_BlueWhale.dll')`""
)
$lines += Get-ChildItem $managed -Filter *.dll | ForEach-Object { "-r:`"$($_.FullName)`"" }
$lines += Get-ChildItem (Join-Path $root "source") -Filter *.cs | ForEach-Object { "`"$($_.FullName)`"" }

[System.IO.File]::WriteAllLines($rsp, $lines, (New-Object System.Text.UTF8Encoding($false)))
dotnet exec $csc.FullName "@$rsp"
if ($LASTEXITCODE -ne 0) { throw "Compilation failed with exit code $LASTEXITCODE" }

Copy-Item (Join-Path $root "mod.json"), (Join-Path $root "DFY_BlueWhale.mjs"), (Join-Path $root "payload.sha256") $out -Force
Copy-Item (Join-Path $root "Art\BlueWhalePavilionPark\*") (Join-Path $stage "Art\BlueWhalePavilionPark") -Force
Copy-Item (Join-Path $root "Art\WhaleBayCity\*") (Join-Path $stage "Art\WhaleBayCity") -Force
Copy-Item (Join-Path $root "Art\DroolingDragonStatue\*") (Join-Path $stage "Art\DroolingDragonStatue") -Force
Copy-Item (Join-Path $root "Menu\BlueWhalePavilionPark_Icon.png"), (Join-Path $root "Menu\WhaleBayCity_Icon.png"), (Join-Path $root "Menu\DroolingDragonStatue_Icon.png") $stage -Force
node (Join-Path $root "build\package.cjs") $root $out
if ($LASTEXITCODE -ne 0) { throw "Staging package failed" }

Write-Host "Built: $out\DFY_BlueWhale.dll"
Write-Host "Mod folder: $out"
Write-Host "Staging data: $stage"
