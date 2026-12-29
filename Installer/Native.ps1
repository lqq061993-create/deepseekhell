param([ValidateSet('check','install','status','restore')]$Action='check',
      [string]$ProfileRoot=(Join-Path $env:USERPROFILE 'AppData\LocalLow\Colossal Order\Cities Skylines II'))
$ErrorActionPreference='Stop'
Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
$root=Split-Path $PSScriptRoot
$ProfileRoot=[IO.Path]::GetFullPath($ProfileRoot)
$target=Join-Path $ProfileRoot 'ImportedData'
$state=Join-Path $ProfileRoot 'ModBackups\DFY-native-050'
$journal=Join-Path $state 'active.json'
function AssertIdle {
    if(Get-Process -Name Cities2 -ErrorAction SilentlyContinue){throw '请先退出游戏。'}
}
function Digest($path){
    if(Test-Path -LiteralPath $path -PathType Leaf){
        $stream=[IO.File]::OpenRead($path)
        try {
            $sha=[Security.Cryptography.SHA256]::Create()
            try {return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','')}
            finally {$sha.Dispose()}
        } finally {$stream.Dispose()}
    }
    if(Test-Path -LiteralPath $path){throw "路径冲突 $path"}
    return ''
}
function CheckPath($path){
    for($p=$path; $p -and $p -ne $ProfileRoot; $p=Split-Path -Parent $p){
        if((Test-Path -LiteralPath $p) -and ((Get-Item -Force -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "链接路径 $p"}
    }
}
function UndoChanges {
    $plan=Get-Content -LiteralPath $journal -Raw -Encoding UTF8 |ConvertFrom-Json
    if($plan.id -notmatch '^[0-9a-f]{32}$'){throw '备份标识无效'}
    $backup=Join-Path $state $plan.id
    foreach($row in $plan.files){
        if(!$known.ContainsKey($row.path)){throw '备份路径无效'}
        $path=Join-Path $ProfileRoot $row.path
        $saved=Join-Path $backup ($row.path+".dfybak")
        CheckPath $path
        CheckPath $saved
        $now=Digest $path
        if($now -and $now -ne $row.before -and $now -ne $known[$row.path]){throw "检测到手动修改，保留原文件 $path"}
        if($row.before -and (Digest $saved) -ne $row.before){throw "备份损坏 $saved"}
    }
    foreach($row in $plan.files){
        AssertIdle
        $path=Join-Path $ProfileRoot $row.path
        if($row.before){Copy-Item -LiteralPath (Join-Path $backup ($row.path+".dfybak")) -Destination $path -Force}
        elseif(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}
        if((Digest $path) -ne $row.before){throw "恢复失败 $path"}
    }
    Move-Item -LiteralPath $journal -Destination (Join-Path $backup 'restored.json')
    Write-Host "已恢复到安装前，备份保留在 $backup"
}
$manifest=Join-Path $PSScriptRoot 'native.json'
if((Digest $manifest) -ne '1151d6dde94214052ca143bc8f743a7db8d4a082777a87ba1999f304f0b0c8b5'){throw '安装清单不完整，请重新解压。'}
$data=Get-Content -LiteralPath $manifest -Raw -Encoding UTF8|ConvertFrom-Json
$known=@{}
foreach($item in $data){$known[$item.path]=$item.after}
CheckPath $journal
if($Action -eq 'restore'){
    AssertIdle
    if(!(Test-Path $journal)){throw '没有可恢复的安装记录。'}
    UndoChanges
    exit 0
}
$changes=@()
foreach($item in $data){
    $path=Join-Path $ProfileRoot $item.path
    CheckPath $path
    if($item.after){
        $src=Join-Path $root ('Native/'+$item.path.Substring(13))
        if((Digest $src) -ne $item.after){throw "安装包校验失败 $src"}
    }
    $now=Digest $path
    if($now -eq $item.after){continue}
    if($now -and $now -ne $item.before -and $now -ne $item.previous -and $now -ne $item.previous031 -and $now -ne $item.previous032 -and $now -ne $item.previous033 -and $now -ne $item.previous034 -and $now -ne $item.previous040){throw "同名文件与已知版本不符，已保留 $path"}
    $changes+=@{path=$item.path;before=$now}
}
foreach($name in 'BlueWhalePavilionPark','WhaleBayCity'){
    $dir=Join-Path $target $name
    if(Test-Path $dir){
        foreach($file in Get-ChildItem -LiteralPath $dir -Filter '*.Prefab'){
            if(!$known.ContainsKey("ImportedData/$name/"+$file.Name)){throw "发现其他版本，请先备份并移出 $($file.FullName)"}
        }
    }
}
if(!$changes.Count){Write-Host '两座原生资产已安装，文件校验通过。';exit 0}
if($Action -eq 'status'){throw "尚有 $($changes.Count) 个文件待安装或恢复。"}
if($Action -eq 'check'){Write-Host "安装包完整，可安装。待处理 $($changes.Count) 个文件。";exit 0}
AssertIdle
if(Test-Path $journal){throw '上次安装尚有记录，请先运行 3-Restore.cmd。'}
$id=[guid]::NewGuid().ToString('N')
$backup=Join-Path $state $id
New-Item -ItemType Directory -Force -Path $backup|Out-Null
foreach($row in $changes){
    if(!$row.before){continue}
    $saved=Join-Path $backup ($row.path+".dfybak")
    New-Item -ItemType Directory -Path (Split-Path $saved) -Force|Out-Null
    Copy-Item -LiteralPath (Join-Path $ProfileRoot $row.path) -Destination $saved
    if((Digest $saved) -ne $row.before){throw "备份失败 $saved"}
}
@{id=$id;files=$changes}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath "$journal.tmp" -Encoding UTF8
Move-Item -LiteralPath "$journal.tmp" -Destination $journal
try {
    foreach($row in $changes){
        AssertIdle
        $path=Join-Path $ProfileRoot $row.path
        if((Digest $path) -ne $row.before){throw "文件在安装时发生变化 $path"}
        $hash=$known[$row.path]
        if($hash){
            New-Item -ItemType Directory -Force -Path (Split-Path $path)|Out-Null
            $temp=Join-Path $backup 'pending'
            Copy-Item -LiteralPath (Join-Path $root ('Native/'+$row.path.Substring(13))) -Destination $temp
            if((Digest $temp) -ne $hash){throw '复制校验失败'}
            if($row.before){[IO.File]::Replace($temp,$path,(Join-Path $backup ([guid]::NewGuid().ToString())))}
            else{[IO.File]::Move($temp,$path)}
        } else {Remove-Item -LiteralPath $path}
        if((Digest $path) -ne $hash){throw "安装校验失败 $path"}
    }
} catch {
    Write-Warning "安装中断，可通过 3-Restore.cmd 恢复。备份位于 $backup"
    UndoChanges
    throw
}
Write-Host "安装完成。直接进入城市即可。备份位于 $backup"
