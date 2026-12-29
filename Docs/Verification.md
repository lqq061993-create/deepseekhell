# 0.6.0 离线验收

测试基线为 PR #1 的 `109caa7`，目标版本为《都市：天际线 II》1.7.0f1。使用 Linux、Blender 4.3.2、Python 3.12、Node 24、meshoptimizer 1.3.0 和 PowerShell 7.4.13。命令见 [工程指南](../AI_REVIEW_GUIDE.md#5-一键复现与验收命令)，机器可读记录见 [QA/status.json](QA/status.json)。

## 审查结论与修复

| 复现问题 | 修复和证据 |
| --- | --- |
| 旧福牌的两根支架连接躯干，原测试仅检查模型最前端坐标。设计草案的直杆位置也够不到掌心。 | 改用回弯卷轴。用 BVH 检查原始角色三角面与新增网格，三档均在两只手掌范围内相交，躯干无穿插。[手部侧视](MascotHandsSide.png) |
| 锚固石块突出钟面，钟圈与牌匾重叠，表盘和圆环朝内。 | 锚固前沿退至 -117.2 米，盘心升至 99.02 米。三档检查圆盘投影内的遮挡、十二个刻度和前向法线。[正面](ClockCloseUp.png) |
| 老地铁亭顶高 18.99 米。 | 三层八角塔顶高 36.8 米。检查三层檐口、四面朝外 M 标志、周边入口和交通净空。[塔楼](MetroTower.png) |
| 临街与截图测试有时读取 LOD 网格。另两项测试将树木当成额外主网格，或按旧版本数量判错。 | 明确选择唯一建筑预制件，按 CID 识别主网格。逐边检查 CSV 与生成代码的端点和类型。两轮布局重建的建筑预制件、路网 CSV 和 C# 生成文件一致。 |
| 车站图标沿用旧钟柱版本，图标渲染还会继承上一张剖视图的隐藏状态。 | 恢复地上组与屋顶，固定输出 512 × 512 RGBA，重绘[车站图标](../Menu/WhaleBayCity_Icon.png)。 |

## 本次结果

- `preflight.py` 校验 6 份 FBX、30 张贴图、2 枚图标和 42 个清单哈希。基线副本单字节损坏被拦截。车站三角面数为 786,012 / 292,460 / 51,283，预算为 800,000 / 300,000 / 65,000，外包尺寸为 400 × 608 × 154.46 米。
- `geometry_audit.py`、`clearance.py` 与 `reimport.py` 通过。重新打开 .blend 和导入 GLB 均核对 44 个分组，检查工程内嵌贴图并重导三档 FBX 核对尺寸与面数。FBX 的 Y 轴朝上，重导尺寸按物体变换后的世界坐标计算。
- `native.py`、`tracks.py`、`frontage.py`、`screens.py`、`gardens.py`、`ponds.py` 以及两个 Node 路网检查通过。按隔离目录中升级后的文件复核 82 个 CID、27 处入口、282 个人行节点和 23 个停靠点。316 条人行边与 CSV 一致，静态坡度均不超过 25%。
- 以旧包安装到独立目录，再升级到 0.6.0。更新三档车站几何、三份 Mesh 预制件和一张车站菜单图标，恢复后全部 164 个文件与 v0.5.0 逐字节一致。可用 `git archive 109caa7 Native Installer` 生成旧版测试输入，在全新的临时目录用 `-ProfileRoot` 隔离操作。先用旧版安装，再用本版运行 install、status、restore，最后用旧版运行 status 并比较目录。
- 67 个直接 UnityGUID 与旧版一致，其中 4 个是建筑的服务和菜单分组。当前环境没有本机 `resources.assets`，未重跑 `Tests/content.py`。没有 Windows 游戏、正式程序集编译、实际放置、客流、换乘或保存重载证据。保留正常碰撞进行测试城市验收。

---

## 0.3.4 临街入口测试（历史记录）

0.3.3 玩家报告两座建筑均有大量人行道未连接警告。旧测试只验证了内部坐标图连通。对照原版车站和公园，0.3.4 把入口和临街步行区的父网格改成 -1，临街面标高改为 0 米。蓝鲸馆增设宽 5.2 米的步行区，避开双池。车站改为宽 8 米的正门步行区。新增 Tests/frontage.py 检查入口、步行区和步道端点。该检查无法验证道路生成后是否形成可通行的外部连接。

## 0.3.3 离线验收

目标版本为《都市：天际线 II》1.7.0f1。0.3.0 的实机测试曾出现同名资产重复注册，用 .dfybak 保存旧文件后已恢复为单一车站和 50 × 76 格用地。但正常碰撞下放置未通过。0.3.1 在玩家启动时报告 ParkReflectionPond01 不可用。0.3.2 的玩家截图显示车站无效形状、蓝鲸馆步行连接警告，迁移时电车道有高差。0.3.3 实测情况见上。

## 变更和复核

- 对照原版预制件，取消 62 个矩形区域的重复末点，同时调整顶点顺序和父网格数组。原先每个区域都会形成一条零长度边。这是无效形状的一个可能原因。
- 电车轨面和停靠点为 0 米，站台为 0.33 米。两侧入口已留空。按导出模型逐个检查三档网格，8 股铁路与 2 股电车的轨道中心左右各 1.7 米、轨面以上 0.01 至 5 米范围未发现建筑三角面。该检测不模拟游戏地形或外部轨道。
- 蓝鲸馆 18 段人行道通过静态连通性检查，避开前方双池。后殿经两侧楼梯接通 23 米连廊和花园红廊。地铁四入口新增 24 棵原版树，廊外增设 38 个花篮和 76 块景石。
- 预览图未加载原版道具。另见 [地铁和蓝鲸馆示意图](Courts.png)。

- 0.3.1 预制件包含四处 ParkReflectionPond01。该预设在游戏文件内存在，但有 ContentPrerequisite。0.3.2 改用 LargeFountain01，保留六处水景。按本机资源表检查两座建筑直接引用的 48 个内置预设，未发现同类要求。这项检查不验证间接依赖、运行时注册或已购内容。

- 0.3.0 的铁路、地铁和电车单段为 400 或 608 米。根据本机版本的网络长度校验，分为 62 段，共用 80 个轨道节点。18 条轨迹逐条核对方向、外接点和连续性，最大段长 192 米，停靠中心距接缝至少 50 米。仍可能存在其他影响放置的条件。
- 206 个人行节点、237 段步道、9 个站台候车区与 18 个停靠点通过静态检查。四条绕树步道都连到正门。静态检查无法证明游戏能放置或模拟乘客换乘。
- 车站三档网格为 778364、291324、60163 个三角面。三棵来自素材分支的树分别有 16868、17657、17120 个三角面，单独引用渲染网格。树木尺寸和贴图通道已核对。52 块铺地由 28 块草地和 24 块路面构成。主树与外围树干均通过地面步道间距检查。
- 已检查 82 个资源及其标识，解码校验重建的几何数据，编译开发代码。安装测试仅在工作区副本进行，测试脚本用固定的隔离目录断言代替进程查询，发行脚本保留运行中禁止安装的检查。全新安装、重复安装、从 0.3.2 升级和恢复、旧版 DLL 备份与恢复通过。
- 下一次实机检查请记录正常碰撞下的选址提示、临路状态、站台接轨、线路车辆和乘客行为。检查银杏、玉兰与红梅的透明裁切，六座喷泉池的显示，草地与地面高差，保存后重载。平面图是坐标示意，Blender 预览只包含上游树木和主体建筑。

## 开发者复核

使用 Python 3.12、NumPy、Blender 4.3.2、Node 24、meshoptimizer 1.3.0 及 .NET 8。首先保留一份干净工作副本。重建会改写配置、模型及清单。仅检查请直接使用下方最后一组命令。

~~~powershell
$env:PYTHONUTF8='1'
$env:NATIVE_TMP=(New-Item -ItemType Directory -Force dist/streams).FullName
npm install --no-save --ignore-scripts meshoptimizer@1.3.0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/export.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/render.py
py -m pip install numpy pillow texture2ddecoder ispc_texcomp
py build/trees.py
py build/geometry.py $env:NATIVE_TMP
node build/geometry.mjs $env:NATIVE_TMP
py build/layout.py
node build/gen-baypaths.cjs
py build/manifest.py
~~~

保留 Native 目录作为网格文件头、材质、图标和本地化模板。以上重建适用于当前图集和游戏版本。更换图集或游戏格式时需要重新导入。编辑器助手只供开发，仍会在检测到导入请求时尝试触发导入，请勿将 dist 中的 DLL 装进日常游戏目录。

~~~powershell
py Tests/preflight.py
py Tests/screens.py
py Tests/frontage.py
py Tests/clearance.py
py Tests/native.py
py Tests/gardens.py
py Tests/ponds.py
# 使用 UnityPy 和本机 1.7.0f1 资源表复核
py Tests/content.py "<游戏安装目录>/Cities2_Data/resources.assets"
py build/plan.py
py build/courts.py
node Tests/station_walk_check.cjs
node Tests/station_road_check.cjs
pwsh -NoProfile -File Tests/InstallerSafety.ps1
./build/build.ps1 -GamePath '<游戏安装目录>'
~~~
