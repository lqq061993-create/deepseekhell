param([string]$DestinationDirectory = $PSScriptRoot, [string]$FileName)
$ErrorActionPreference = 'Stop'
$m = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$files = @($m.files | Where-Object { $_.format -eq 'FBX' -and (!$FileName -or $_.name -eq $FileName) })
if ($files.Count -lt 1) { throw 'No matching FBX in manifest.' }
foreach ($f in $files) {
if (-not (Test-Path -LiteralPath $DestinationDirectory -PathType Container)) { throw 'Destination folder must exist.' }
if ($f.name -notmatch '^[a-zA-Z0-9_.-]+\.fbx$') { throw 'Invalid output filename.' }
$out = Join-Path $DestinationDirectory $f.name
if (Test-Path -LiteralPath $out) {
    if ((Get-Item -LiteralPath $out).Length -eq $f.bytes -and (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant() -eq $f.sha256) {
        Write-Host "Original file already verified: $out"
        continue
    }
    throw "Refusing to overwrite existing file: $out"
}
$tmp = Join-Path $DestinationDirectory ('.' + $f.name + '.' + [guid]::NewGuid().ToString('N') + '.tmp')
try {
    foreach ($part in $f.parts) {
        if ($part.name -notmatch '^[a-zA-Z0-9_.-]+\.fbx\.part[0-9]{3}$') { throw 'Invalid part filename.' }
        $src = Join-Path $PSScriptRoot $part.name
        if (-not (Test-Path -LiteralPath $src -PathType Leaf) -or (Get-Item -LiteralPath $src).Length -ne $part.bytes) { throw "Missing or truncated part: $src" }
        if ((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -ne $part.sha256) { throw "Part checksum failed: $src" }
    }
    $stream = [IO.File]::Open($tmp, [IO.FileMode]::CreateNew)
    try {
        foreach ($part in $f.parts) {
            $input = [IO.File]::OpenRead((Join-Path $PSScriptRoot $part.name))
            try { $input.CopyTo($stream) } finally { $input.Dispose() }
        }
    } finally { $stream.Dispose() }
    if ((Get-Item -LiteralPath $tmp).Length -ne $f.bytes -or (Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash.ToLowerInvariant() -ne $f.sha256) { throw 'Restored original checksum failed.' }
    [IO.File]::Move($tmp, $out)
    Write-Host "PASS: $out ($($f.bytes) bytes, SHA-256 $($f.sha256))"
} finally {
    if (Test-Path -LiteralPath $tmp -PathType Leaf) { Remove-Item -LiteralPath $tmp }
}
}
