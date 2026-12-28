# 大肥鱼 · 蓝鲸幻想馆

《都市：天际线 II》本地建筑模组：8 × 8 旅游地标「大肥鱼 · 蓝鲸幻想馆」与 40 × 40 换乘站模型「蓝色大肥鱼站 · 新春宫城」的合并生成器，v0.2.0。

![蓝鲸幻想馆近景模型在 Blender 中重新导入后的预览](Docs/preview.png)

**当前状态：本机编译检查已通过，游戏内待实测。** 预览图来自打包的 FBX 在 Blender 中的渲染。已完成模型、贴图、C# 语法和包内文件检查；合并且在本机《都市：天际线 II》1.7.0f1 的 `Cities2_Data/Managed` 程序集下用 Roslyn 实际编译通过（`build/build.sh` / `build/build.ps1`，详见下方“本地构建与暂存”）。尚未在游戏里验证导入、放置或游客到访。包内没有预先生成的游戏原生建筑。生成器使用玩家本机的游戏安装和编辑器，首次运行需要打开一次空白编辑器。

## 本地构建与暂存（合并适配）

本模组现由 `deepseekhell`（蓝鲸幻想馆生成器）与 `Deepseek` 的站体资产合并而成，模组 ID `DFY_BlueWhale`，面板名「大肥鱼建筑」，版本 `0.2.0`；一个 DLL 在空白编辑器里先后生成两座本地建筑。站体步道由 `Deepseek/Network/walking_nodes.csv` 与 `walking_links.csv` 生成（`source/BayPaths.cs`，83 节点、45 条 walk/stairs/crossing 边），未改坐标；电梯、空中步道与站台边保留在 CSV 里供编辑器对位。

```bash
# bash / MSYS2 / Git Bash
./build/build.sh "D:/steam/steamapps/common/Cities Skylines II"
```

```powershell
# PowerShel
.\build\build.ps1 -GamePath "D:\steam\steamapps\common\Cities Skylines II"
```

- 构建产物：`dist/DFY_BlueWhale/`（`mod.json`、`DFY_BlueWhale.mjs`、`DFY_BlueWhale.dll`）→ 复制到 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\Mods\DFY_BlueWhale\`。
- 暂存目录：`dist/DFY.PavilionSetup/`（两套 `Art`、两枚图标、`install.request`、`helper.sha256`）→ 复制到 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\ModsData\DFY.PavilionSetup\`。
- 版本号三处一致：`mod.json` 的 `version`、`DFY_BlueWhale.mjs` 头部的 `Version:`、`source/Mod.cs` 的 `AssemblyVersion`（`0.2.0` 对应 `0.2.0.0`）。`build/versions.cjs` 在每次构建前核对。
- 用户可见文本走 `Mod.Text(中文, English)`；`source/BayPaths.cs` 由仓库节点表生成，不手改。
- 旧 `Installer/Setup.cs` 流程已同步新路径与 20 项 `payload.sha256`，但本机优先用上面的 `build/` 脚本；`0-CheckOnly.cmd` 等仅作旧流程保留。
- 模组 ID `DFY_BlueWhale` 与合并后的版本号沿用 `0.2.0` 属本次适配约定，待仓库所有者确认（见交接说明）。

## 本地适配：交通车站（2026-12-28）

- 游戏版本：本机实测 **Cities: Skylines II 1.7.0f1**；模组以该版本 `Cities2_Data/Managed` 程序集编译。
- 站体 `WhaleBayCity` 现按原版 **`TrainStation01`**（备选 `TrainStation03`）模板生成，保留原版 `TransportStation` 交通车站玩法；地块 40×40。
- 轨道：由 `Network/tracks.csv` 生成 **18 条**内置轨网——L3 南北铁路 y=24（x=−52、−40、40、52）、L2 东西铁路 y=12（z=−44、−56、−106、−118）、B1 东西地铁 y=−12（z=120、108、56、44）、B2 南北地铁 y=−24（x=84、96、126、138）、L1 东西有轨电车 y=0.18（z=−75、−87，若本机能找到原版 Tram 轨网）。铁路用 `Twoway Train Track`，地铁用 `Twoway Subway Track`。
- 停靠点：按 `cs2-mcp` 车站配方，岛式站台每侧一条股道一个停靠点——列车 `Integrated Passenger Train Stop`（距轨心 2.5 m、轨顶 −0.2 m）、地铁 `Integrated Subway Stop - Middle`（距轨心 1.5 m、轨顶 +1.0 m），并在每个停靠点 1.8 m 处放 `Pedestrian Spawn Location`。
- 站台区：9 座岛式站台的 `Hangaround Area` 矩形（宽 9 m，高度 = 轨顶 +0.85 m，`m_ParentMesh` 0 保留层高），节点坐标为 `Network/tracks.csv` 停靠段起止；站内步道继续使用 `Network/walking_nodes.csv` / `walking_links.csv` 的 45 条原节点边（`ObjectSubLanes`），并在站前沿放 `Pedestrian Access Location`。
- 景观：树木 `TreeCityRandom01`、灌木 `BushCityRandom01`、座椅 `GardenBench03`、路灯 `LightpolePark03`、售亭 `Kiosk01`、垃圾箱 `Trashbin01` 及其备选名——只在游戏原版 prefab 存在时放到 CSV 步行节点上；一个都不存在时跳过并记录。
- 站体经济字段（本次决定）：建造费 **2,500,000**、维护费 **80,000**、经验值 **5,000**（`PlaceableObject` / `ServiceConsumption` 存在时设置）；吸引力/休闲效率仍不设置，站体不是旅游地标。
- 运行时若缺原版模板、轨网、停靠点或站台区名称，会写 `ModsData\DFY.PavilionSetup\status.txt` 的 `SAVED`/`FAILED` 说明并把全部候选 prefab 名写入 `prefab-dump.txt`，便于继续适配。
- 以上仅完成了编译与静态数据生成；游戏内导入、轨道连接、停靠与乘客换乘仍需实机检查。

## 当前安全测试说明

v0.2.0 仅建议运行 `0-CheckOnly.cmd`。该命令仅进行本机编译检查，不部署助手。当前代码在任意已加载 Editor 模式中可能自动触发导入，尚未区分空白工程与已有地图。请等待 NEXT.md 的 P1-01 双重防护（空白工作区 + 本次手动触发）及回归通过，再安装并打开编辑器。下方步骤保留作为修复后的验收流程，当前不要按步骤 2–7 启动助手。

## 在 Windows 上生成（P1-01 门槛通过后）

1. 先正常启动过一次游戏，再退出游戏。完整解压项目，保留文件夹结构。若从 GitHub 下载，先点 **Code → Download ZIP**。
2. 双击 `1-Install.cmd`。生成器尝试定位 Steam 游戏目录。若出现选择框，选中安装目录里的 `Cities2.exe`。本机编译失败时不会把 DLL 放入游戏。只想检查兼容性可以先运行 `0-CheckOnly.cmd`。
3. 用允许本地模组的方式启动游戏，进入**空白编辑器**。不要载入原有地图项目、不要手动点导入。生成器开始工作后，请保持编辑器打开。稍等片刻，切回桌面双击 `2-Status.cmd` 读取进度，再次双击可刷新。
4. 读到 **[BUILT]** 后正常退出游戏，重新启动，进一座测试城市。再次检查状态。**[RELOADED]** 表示它在城市的预制件列表里找到了带有旅游组件的建筑。
5. 在公园和娱乐的地标或广场分类查找 **大肥鱼 · 蓝鲸幻想馆**。实际菜单分组由原版模板决定，状态窗口会显示内部组名。先找一块临直路的平地，预留 8 × 8 格。馆名和两座鲸尾水池朝向道路。若图标仍锁定，用全解锁测试城排查分类解锁条件。
6. 手动放置后等待约 10 秒，再双击 `2-Status.cmd`。**[PLACED]** 表示已读到这栋建筑和它关联的道路实体。检查窗从进入城市后持续约 20 分钟，之后可重启游戏再次检查。请额外观察游客进出和昼夜外观，用另存的测试城市核对重载。
7. 确认能在测试城市使用后，退出游戏，运行 `3-RemoveHelper.cmd` 移除导入助手。助手只删除自己安装且校验一致的 DLL。请保留游戏生成的本地建筑文件，以便已有存档继续引用。

## 建筑参数

| 属性 | 配置 |
| --- | --- |
| 内部名 | `BlueWhalePavilionPark` |
| 类型 | 旅游地标，每城限建一座 |
| 地块 / 总高 | 64 × 64 米 / 40 米 |
| 屋顶雕像 | 高 32 米，抬头 8° |
| 建造费 / 维护费字段 | 800,000 / 40,000 |
| 基础吸引力 / 休闲效率 | 75 / 30 |
| 经验值 | 1,000 |
| 入口 | 正面临街、两段中轴步道、左右观景支路 |
| 网格 | 近景 57,474、中景 17,165、远景 487 个三角面 |
| 材质 | 一套共享图集，5 张 2048 × 2048 RGBA 贴图 |
| 图标与文本 | 透明背景 512 × 512 图标，简体中文、繁体中文和英文 |

数值是预设的游戏字段，实际面板、服务预算与游客数量以游戏模拟为准。景观包含静态花树、座椅、庭灯、鲸尾和水池。树木不会随季节变化，水面没有动态喷流。窗带和灯光使用静态材质。近景保留全部景观，缩远时逐级减少细节。

## 安装范围与诊断

生成器按 Windows 默认用户数据目录设计，启动器使用 .NET Framework 4.x 自带的编译器。生成游戏助手时优先使用已安装的 .NET SDK 编译器，未找到时使用系统编译器。两种方式都引用本机 `Cities2_Data/Managed` 的程序集。非 Steam 安装可手选游戏程序，或设置环境变量 `CS2_GAME_DIR` 指向游戏根目录。自定义用户数据重定向、云游戏和主机环境未经验证。工具不上传日志或存档，不发布到 Paradox Mods。

- 默认用户目录为 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II`。
- 安装助手在 `Mods\DFY.PavilionSetup`。材料、状态和检查记录在 `ModsData\DFY.PavilionSetup`。
- 安装器检查 10 个文件的 SHA-256，编译时直接使用游戏的本地引用。游戏自带程序集不会复制到项目中。
- 本机编辑器通过自身的资产导入器和本地资产数据库生成建筑。工具只在编辑器里发起导入。进入城市后只读检查，不代为放置、删除或保存。
- 遇到同名预制件、不可用模板、陌生接口或未能独立复制的组件，生成器会停止。游戏导入器有可能已产生部分文件，工具不会自动删除这些文件或覆盖同名内容。

| 状态 | 含义及处理 |
| --- | --- |
| STAGED | 安装助手已部署。若打开编辑器仍没有变化，检查本地模组是否启用以及游戏数据目录是否重定向。 |
| WAIT_EDITOR | 等待进入空白编辑器。 |
| IMPORTING / IMPORT_API / CONFIGURING / SAVED | 正在调用游戏导入器、设置或保存。请保持编辑器打开。 |
| BUILT / WAIT_CITY | 编辑器内已注册并调用保存。重启游戏后，进入测试城市。 |
| RELOADED | 在城市里回读到了建筑预制件，仍须手动检查图标与放置。 |
| NO_ROAD | 已检测到建筑，尚未读取到连接的道路。检查临街位置和地势。 |
| PLACED | 已读取建筑实例和有效的道路引用。此项不测量游客数量。 |
| FAILED | 查看 `progress.txt` 的错误信息，以及游戏 `Logs` 中的 `AssetPipeline.log` 和 `Editor.log`。若编译阶段失败，保留安装器显示的 CS 编号。 |

详细检查见 [验收记录与复测项目](Docs/Verification.md)。

## 下一步开发（AI 执行入口）

- [分阶段开发方案及验收门槛](NEXT.md)
- [机器可读任务清单（JSON）](Docs/DevelopmentPlan.json)
- [AI 开发约束与交接](AGENTS.md)

当前优先完成 P0 安全安装与兼容验证；离线通过不代表游戏可用。
