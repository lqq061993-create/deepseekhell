param([ValidateSet('Check','Install','Status','Restore')][string]$Action='Check',
      [string]$ProfileRoot=(Join-Path $env:USERPROFILE 'AppData\LocalLow\Colossal Order\Cities Skylines II'))
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$profile=[IO.Path]::GetFullPath($ProfileRoot)
if(-not (Test-Path -LiteralPath $profile -PathType Container)){throw "游戏用户目录尚不存在：$profile"}
$target=Join-Path $profile 'ImportedData'
$state=Join-Path $profile 'ModBackups\DFY-CangsunCastlePark-100'
$journal=Join-Path $state 'installed.json'
function Digest([string]$p) {
  if(Test-Path -LiteralPath $p -PathType Leaf){return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
  if(Test-Path -LiteralPath $p){throw "路径冲突：$p"}
  return ''
}
function AssertIdle {
  if(Get-Process -Name Cities2 -ErrorAction SilentlyContinue){throw '请先退出游戏。'}
}
function SafePath([string]$base,[string]$rel) {
  if($rel -notmatch '^CangsunCastlePark(?:/CangsunCastlePark)?[^\\:]*$' -or $rel.Contains('..') -or $rel.Contains('\')){throw "非法相对路径 $rel"}
  $p=[IO.Path]::GetFullPath((Join-Path $base $rel))
  if(-not $p.StartsWith($base.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw "越界路径 $p"}
  for($n=$p;$n;$n=Split-Path -Parent $n){
    if((Test-Path -LiteralPath $n) -and ((Get-Item -LiteralPath $n -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "不允许写入重解析点 $n"}
    if($n -eq $base){break}
    if((Split-Path -Parent $n) -eq $n){break}
  }
  return $p
}
$manifest=Get-Content -LiteralPath (Join-Path $root 'manifest.json') -Raw -Encoding UTF8| ConvertFrom-Json
$known=@{};$missing=@()
foreach($m in $manifest){
  if($known.ContainsKey($m.path) -or $m.sha256 -notmatch '^[a-f0-9]{64}$'){throw '清单无效'}
  $known[$m.path]=$m.sha256
  $src=SafePath (Join-Path $root 'Native') $m.path
  $dst=SafePath $target $m.path
  if((Digest $src) -ne $m.sha256){throw "安装包校验失败 $($m.path)"}
  $current=Digest $dst
  if($current -and $current -ne $m.sha256){throw "检测到未知同名文件，未覆盖：$($m.path)"}
  if(!$current){$missing+=@($m.path)}
}
if($Action -eq 'Check'){Write-Host "CheckOnly: $($manifest.Count) 个文件完整；尚需复制 $($missing.Count) 个。";exit 0}
if($Action -eq 'Status'){if($missing.Count){throw "缺失 $($missing.Count) 个文件"};Write-Host "Status: $($manifest.Count) 个文件哈希匹配。";exit 0}
AssertIdle
if($Action -eq 'Restore'){
  if(-not(Test-Path -LiteralPath $journal -PathType Leaf)){throw '没有本安装器生成的回退记录。'}
  $record=Get-Content -LiteralPath $journal -Raw -Encoding UTF8|ConvertFrom-Json
  $paths=@($record.paths)
  foreach($rel in $paths){if(!$known.ContainsKey($rel)){throw "未知回退条目 $rel"};$dst=SafePath $target $rel;$current=Digest $dst;if($current -and $current -ne $known[$rel]){throw "保留修改过的文件 $dst"}}
  foreach($rel in $paths){AssertIdle;$dst=SafePath $target $rel;if(Test-Path -LiteralPath $dst -PathType Leaf){if((Digest $dst) -ne $known[$rel]){throw "文件在恢复时修改：$dst"};Remove-Item -LiteralPath $dst}}
  Move-Item -LiteralPath $journal -Destination (Join-Path $state ("restored-"+[guid]::NewGuid().ToString('N')+".json"))
  Write-Host "Restore: 仅移除本次安装生成的文件；保留安装前的文件。";exit 0
}
if(!$missing.Count){Write-Host 'Install: 已经安装，未写入。';exit 0}
if(Test-Path -LiteralPath $journal){throw '上次安装未回退，请先 Restore。'}
New-Item -ItemType Directory -Force -Path $state|Out-Null
if((Get-Item -Force -LiteralPath $state).Attributes -band [IO.FileAttributes]::ReparsePoint){throw '回退目录为链接'}
# The journal is written before any copy so failures can be restored.
@{paths=@($missing);version='1.0-candidate'}|ConvertTo-Json -Depth 3|Set-Content -LiteralPath "$journal.tmp" -Encoding UTF8
Move-Item -LiteralPath "$journal.tmp" -Destination $journal
foreach($rel in $missing){
  AssertIdle
  $src=SafePath (Join-Path $root 'Native') $rel;$dst=SafePath $target $rel
  if(Test-Path -LiteralPath $dst){throw "发现新的冲突 $dst，请恢复本次安装。"}
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst)|Out-Null
  $tmp=Join-Path $state ([guid]::NewGuid().ToString('N')+'.tmp')
  Copy-Item -LiteralPath $src -Destination $tmp
  if((Digest $tmp) -ne $known[$rel]){throw "复制错误 $rel"}
  Move-Item -LiteralPath $tmp -Destination $dst
  if((Digest $dst) -ne $known[$rel]){throw "安装后校验失败 $rel"}
}
Write-Host "Install: 新增 $($missing.Count) 个文件，尚需游戏内实测；未删除/覆盖其他资产。"
