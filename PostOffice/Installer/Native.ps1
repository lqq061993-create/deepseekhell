param([ValidateSet('check','install','status','restore')]$Action='check',
      [string]$ProfileRoot=(Join-Path $env:USERPROFILE 'AppData\LocalLow\Colossal Order\Cities Skylines II'))
$ErrorActionPreference='Stop'
Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
$root=Split-Path $PSScriptRoot
$ProfileRoot=[IO.Path]::GetFullPath($ProfileRoot)
$target=Join-Path $ProfileRoot 'ImportedData'
$state=Join-Path $ProfileRoot 'ModBackups\DFY-WhaleBayPost-r2'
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
    if(!$plan.files -or $plan.id -notmatch '^[0-9a-f]{32}$'){throw '备份标识无效'}
    $backup=Join-Path $state $plan.id
    foreach($row in $plan.files){
        if(!$known.ContainsKey($row.path) -or ($row.before -and $row.before -ne $prior[$row.path])){throw '备份路径无效'}
        if($row.before){
            $saved=Join-Path $backup ($row.before+'.bak')
            CheckPath $saved
            if((Digest $saved) -ne $row.before){throw "备份不完整，停止恢复 $saved"}
        }
        $path=Join-Path $ProfileRoot $row.path
        CheckPath $path
        $now=Digest $path
        if($now -and $now -ne $known[$row.path] -and $now -ne $row.before){throw "检测到手动修改，保留原文件 $path"}
    }
    foreach($row in $plan.files){
        AssertIdle
        $path=Join-Path $ProfileRoot $row.path
        CheckPath $path
        $now=Digest $path
        if($now -eq $row.before){continue}
        if($now -and $now -ne $known[$row.path]){throw "文件已变化，停止恢复 $path"}
        if($row.before){
            $saved=Join-Path $backup ($row.before+'.bak')
            $temp=Join-Path $backup ([guid]::NewGuid().ToString('N'))
            [IO.File]::Copy($saved,$temp)
            if((Digest $temp) -ne $row.before){throw '还原副本校验失败'}
            if($now){[IO.File]::Replace($temp,$path,[System.Management.Automation.Language.NullString]::Value)}
            else{[IO.File]::Move($temp,$path)}
        } elseif($now){Remove-Item -LiteralPath $path}
        if((Digest $path) -ne $row.before){throw "恢复失败 $path"}
    }
    Move-Item -LiteralPath $journal -Destination (Join-Path $backup 'restored.json')
    Write-Host "已恢复到安装前，记录保留在 $backup"
}
$manifest=Join-Path $PSScriptRoot 'native.json'
if((Digest $manifest) -ne 'adab03243bcd549cf91b192faaf8e3782fb5954dbf290af8c37465eff0447a8f'){throw '安装清单不完整，请重新解压。'}
$data=Get-Content -LiteralPath $manifest -Raw -Encoding UTF8|ConvertFrom-Json
$known=@{}
$prior=@{}
foreach($item in $data){
    $known[$item.path]=$item.after
    $prior[$item.path]=$item.before
}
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
    if($now -and $now -ne $item.before){throw "同名文件与已知版本不符，已保留 $path"}
    $changes+=@{path=$item.path;before=$now}
}
foreach($name in 'WhaleBayPost','WhaleBayPostHD'){
    $dir=Join-Path $target $name
    if(Test-Path $dir){
        foreach($file in Get-ChildItem -LiteralPath $dir -Filter '*.Prefab'){
            if(!$known.ContainsKey("ImportedData/$name/"+$file.Name)){throw "发现其他版本，请先备份并移出 $($file.FullName)"}
        }
    }
}
if(!$changes.Count){Write-Host '鲸湾邮政中心的流畅版与高模版已安装，文件校验通过。';exit 0}
if($Action -eq 'status'){throw "尚有 $($changes.Count) 个文件待安装或恢复。"}
if($Action -eq 'check'){Write-Host "安装包完整，可安装。待处理 $($changes.Count) 个文件。";exit 0}
AssertIdle
if(Test-Path $journal){throw '上次安装尚有记录，请先运行 3-Restore.cmd。'}
$id=[guid]::NewGuid().ToString('N')
$backup=Join-Path $state $id
New-Item -ItemType Directory -Force -Path $backup|Out-Null
# Validate and preserve every old byte before enabling the recovery journal.
foreach($row in $changes){
    if(!$row.before){continue}
    $path=Join-Path $ProfileRoot $row.path
    $saved=Join-Path $backup ($row.before+'.bak')
    CheckPath $path
    if(!(Test-Path -LiteralPath $saved)){[IO.File]::Copy($path,$saved)}
    if((Digest $saved) -ne $row.before){throw "备份校验失败 $path"}
}
CheckPath "$journal.tmp"
@{id=$id;files=$changes}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath "$journal.tmp" -Encoding UTF8
Move-Item -LiteralPath "$journal.tmp" -Destination $journal
try {
    foreach($row in $changes){
        AssertIdle
        $path=Join-Path $ProfileRoot $row.path
        CheckPath $path
        if((Digest $path) -ne $row.before){throw "文件在安装时发生变化 $path"}
        $hash=$known[$row.path]
        if(!$hash){throw "安装清单缺少文件哈希"}
        if($hash){
            New-Item -ItemType Directory -Force -Path (Split-Path $path)|Out-Null
            $temp=Join-Path $backup 'pending'
            Copy-Item -LiteralPath (Join-Path $root ('Native/'+$row.path.Substring(13))) -Destination $temp
            if((Digest $temp) -ne $hash){throw '复制校验失败'}
            if($row.before){[IO.File]::Replace($temp,$path,[System.Management.Automation.Language.NullString]::Value)}
            else{[IO.File]::Move($temp,$path)}
        }
        if((Digest $path) -ne $hash){throw "安装校验失败 $path"}
    }
} catch {
    Write-Warning "安装中断，可通过 3-Restore.cmd 恢复。记录位于 $backup"
    UndoChanges
    throw
}
Write-Host "安装完成。请在测试城市的通信与邮政菜单中检查。记录位于 $backup"
