# 0.3.0 离线验收

基线为 deepseekhell 的 e2eeffb。目标环境为 Windows 下的《都市：天际线 II》1.7.0f1。未启动游戏，未操作城市。

## 验收记录

- Blender 4.3.2 回读 6 个 FBX。车站三档为 798382、290572、61837 个三角面，宽 400 米、深 608 米、高 154.46 米。幻想馆三档为 50634、16301、487 个三角面，宽深各 64 米。移除了原先合并在幻想馆模型中的 12 组树池和车站的程序化树木。GLB 回读 35 个网格，带独立半透明玻璃和参考轨道。
- 三档车站模型沿 8 条铁路、2 条电车轨迹逐三角面检查，轨心两侧各 1.7 米、轨面以上 0.1 至 5 米无建筑网格侵入。地下轨道由游戏生成。接线高度见 Ready-Package.txt。
- 原步道包含平面长度为零的竖向边。新布局按站台和连廊重建，取消横跨水池的整块可步行区。169 条步道使用连续的节点编号，146 个节点从正门可达。9 个候车区分别包含两个停靠点以及至少一个步道节点和接入标记。14 组主换乘扶梯和两座塔楼内的折返梯只表达高差和行走方向。
- 车站原生 Geometry 由 Blender 导出的顶点和索引重新编码，逐数据流解码核对。幻想馆近中景同时过滤 FBX 和游戏索引。原生包沿用旧版内容标识，检查了 58 个资源及其 58 个 CID 文件。新装、重复安装、未知文件拒绝、旧版副本升级与恢复均在隔离目录运行。
- 仍需在测试城市核对菜单、地块上限、临路提示、材质与夜景、站台寻路、实际运行线路和重载。请分别检查两座建筑。公交区和停车区为景观，未新增可运营线路。若已有旧版存档，先另存，勿直接覆盖原存档。

## 开发者复核

使用 Python 3.12、NumPy、Blender 4.3.2、Node 24、meshoptimizer 1.3.0 及 .NET 8。首先保留一份干净工作副本。重建会改写配置、模型及清单。仅检查请直接使用下方最后一组命令。

~~~powershell
$env:PYTHONUTF8='1'
$env:NATIVE_TMP=(New-Item -ItemType Directory -Force dist/streams).FullName
npm install --no-save --ignore-scripts meshoptimizer@1.3.0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/export.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/render.py
py build/geometry.py $env:NATIVE_TMP
node build/geometry.mjs $env:NATIVE_TMP
py build/layout.py
node build/gen-baypaths.cjs
py build/manifest.py
~~~

保留 Native 目录作为网格文件头、材质、图标和本地化模板。以上重建适用于当前图集和游戏版本。更换图集或游戏格式时需要重新导入。编辑器助手只供开发，仍会在检测到导入请求时尝试触发导入，请勿将 dist 中的 DLL 装进日常游戏目录。

~~~powershell
py Tests/preflight.py
py Tests/native.py
node Tests/station_walk_check.cjs
node Tests/station_road_check.cjs
pwsh -NoProfile -File Tests/InstallerSafety.ps1
./build/build.ps1 -GamePath '<游戏安装目录>'
~~~
