# AI 审查与工程索引指南（AI Review & Architecture Guide）

> 当前版本为 v0.6.0。优先查阅 [本次修复和验收记录](Docs/Verification.md) 和 [设计与最终坐标差异](Docs/v0.6.0-Plan.md)。下文第 3 节保留旧版基线数据。

---

## 1. 快速阅读地图（AI 审查必读 vs 可跳过目录）

### 建议优先读取的源码与测试（纯文本）
| 路径 | 职责 | 关键审查点 |
| :--- | :--- | :--- |
| [SourceModel/architecture.py](SourceModel/architecture.py) | 建筑构件库：`cloud_column`（圆柱浮雕云耳柱）、`roof`、`pagoda_storey`、`imperial_clock`、`palace` | 柱式几何、LOD 细分、时钟尺寸、三角面预算 |
| [SourceModel/station.py](SourceModel/station.py) | `WhaleBayCity` 主建筑全量程序化建模（32+ 分组） | 水平错开 L2/L3 轨廊、L1/L2 道路、四座地铁开口建筑、落地基座、正门牌坊、吉祥物福字 |
| [SourceModel/export.py](SourceModel/export.py) | Blender 4.3 导出 FBX（三套 LOD）、GLB、`.blend` 与原生几何中间数据 | 坐标系转换、LOD 导出、UV/法线/切线校验 |
| [SourceModel/render.py](SourceModel/render.py) | 10 视角 Cycles 预览渲染脚本 | `StationFront`、`GrandStation`、`ClockCloseUp`、`MascotHandsSide`、`MetroTower`、`MascotFu`、`MainPaifang`、`MetroGates`、`Platform`、`RearStair` |
| [build/layout.py](build/layout.py) | 生成 `WhaleBayCity` 与 `BlueWhalePavilionPark` 原生 Prefab、`Network/*.csv`、`source/StationData.cs` | 轨道/道路节点拓扑、人行坡度 `<= 25%`、`Pedestrian Access Location` 落区、左右差异化原版造景 |
| [build/gardens.py](build/gardens.py) | 四座月庭（银杏/玉兰/红梅/石松）原版 0-DLC 植物与小品配置 | 严格仅引用 `Network/vanilla.json` 已验 0-DLC 预制件 |
| [Network/vanilla.json](Network/vanilla.json) | 全部原版资产 GUID 白名单（67 项均已实测 0 DLC 锁） | 严禁新增未验证 `ContentPrerequisite` 的 GUID |
| [Installer/Native.ps1](Installer/Native.ps1) & [build/manifest.py](build/manifest.py) | 原生资产安全安装/回退与 SHA256 清单生成 | 版本白名单（支持 `previous050` 无损升级）、`DFY-native-060` 备份 |
| [Tests/](Tests/) | 离线测试与游戏资源检查 | `preflight`、`clearance`、`geometry_audit`、`native`、`tracks`、`frontage`、`screens`、`gardens`、`ponds`、`content`、`InstallerSafety.ps1` |
| [Docs/v0.6.0-Plan.md](Docs/v0.6.0-Plan.md) | v0.6.0 调整记录与原始设计 | 手持福字、大理石钟半截遮挡、地铁主建筑改三层塔楼 |

### 可跳过的大型生成产物（无需逐字节阅读）
- `Art/`：导出的二进制 FBX 与 PNG 贴图（由 `SourceModel/export.py` 生成，由 `Tests/preflight.py` 校验）
- `Model/`：导出的 `WhaleBayCity.blend` 与 `WhaleBayCity.glb`
- `Native/`：由 `build/geometry.py`、`build/geometry.mjs`、`build/layout.py` 生成的 CS2 原生 `.Geometry` / `.Prefab` / `.Surface` / `.cid`（由 `Tests/native.py` 与 `Tests/content.py` 自动校验）
- `Docs/*.png`：Blender 渲染的视觉验收预览图

---

## 2. 坐标系与高程栈（核心防错表）

本工程存在三套坐标表示，**审查位置与限界时务必先对齐符号**（源码见 [SourceModel/export.py](SourceModel/export.py#L77-L100)）：

| 语义方向 | Blender (`station.py` / `architecture.py`) | 导出 FBX (`Tests/clearance.py`) | CS2 游戏内 (`build/layout.py` / `Native/`) |
| :--- | :--- | :--- | :--- |
| 东西向（宽 400 m） | `X ∈ [-200, +200]`（西公交 `< 0`，东地铁 `> 0`） | `FBX X = +Blender X` | **`Game X = -Blender X`**（西公交 `> 0`，东地铁 `< 0`） |
| 垂直高度（高 154.46 m） | `Z ∈ [-24, +154.46]` | `FBX Y = +Blender Z` | **`Game Y = +Blender Z`** |
| 南北向（深 608 m） | `Y ∈ [-304, +304]`（临街前门 `-304`，后铁路 `+304`） | `FBX Z = -Blender Y` | **`Game Z = -Blender Y`**（临街前门 `+304`，后铁路 `-304`） |

### 垂直分层与水平错开布局（`WhaleBayCity`，50 × 76 格）
| 层级 | 高程 `Game Y` | 核心设施与坐标（`Game Z` / `Blender Y`） |
| :--- | :--- | :--- |
| **B2 地下二层** | `-24.0 m`（站台 `-23.13 m`） | 2 条南北向地铁（`Game X = -90, -132`），4 处地铁站台 |
| **B1 地下一层** | `-12.0 m`（站台 `-11.13 m`） | 2 条东西向地铁（`Game Z = +194, +258`），4 处地铁站台 |
| **L1 地面层** | `0.0 m`（电车站台 `+0.33 m`，公交岛 `+0.39 m`） | 前部电车（`Game Z = +62`）；后部东西向 **L1 公交专用道**（`Game Z = -188`）经西侧 `Game X = +184`（`y = -7.5 m` 下沉穿电车）直连左侧 4 条公交车道（`Game X = +100/+88/+76/+64`）与 3 座原版公交候车岛 |
| **L2 二层** | `+12.0 m`（火车站台 `+12.87 m`，连廊 `+17.6 m`） | **L2 高架双向高速路**（`Small Road`, `Game Z = -188`）+ 水平错开 **L2 铁路岛台 1/3**（`Game Z = -208, -256`）+ **L2 独立玻璃连廊**（`X = ±38, Y = 17.6 m`） |
| **L3 三层** | `+24.0 m`（火车站台 `+24.87 m`，连廊 `+32.0 m`） | 水平错开 **L3 铁路岛台 2/4**（`Game Z = -232, -280`）+ **L3 独立玻璃连廊**（`X = ±60, Y = 32.0 m`） |
| **主宫殿 & 空中连廊** | `+23.0 m` / `+63.42 m` / `+154.46 m` | 23 m 主空中连廊（`X = ±60` 开放峡谷内）；63.42 m 后宫殿群（含全落地基座与云耳柱廊）；154.46 m 翡翠大穹顶 |

---

## 3. 历史基线 v0.5.0（数据来自原提交）

### 已完成架构升级
1. **双建筑人行寻路全修复**：全部 26 + 1 处 `Pedestrian Access Location` 100% 位于 `Walking Area` / `Hangaround Area` 内；临街入口与前端步行区采用 `m_ParentMesh = -1` 贴地挂载；车站 282 节点 / 316 条人行边全线满足 `slope <= 25%`。
2. **水平错开二三层铁路 + 双独立连廊**：由垂直叠层改为 `L2(-208) / L3(-232) / L2(-256) / L3(-280)` 交替错开，配独立 L2 (`X=±38`) 与 L3 (`X=±60`) 玻璃连廊。
3. **高速路改二层 + 一层公交专用道连左侧公交站**：移除 L3 道路，底层部署 `Double Public Transport Lane` 东西向主道 + 西侧下沉联络道 + 4 条公交站道 + 5 处原版 `Integrated Bus Stop`。
4. **全站圆柱浮雕云耳柱式（`cloud_column`）**：覆盖穹顶、后宫柱廊、铁路/高架桥墩、连廊桥墩、地铁亭与主门牌坊。
5. **消除悬空建筑与多处结构穿模**：补齐后宫三殿及重檐亭落地基座/托台，修正扶梯穿门楼、换乘折返穿顶棚、换乘塔柱穿连廊、围墙挡公交道、园廊穿侧殿、穹顶柱占西公交道等 15 处几何问题。
6. **钟表上建筑 + 嵌入式五间六柱大门牌坊**：移除 104 m 独立钟柱及前院孤立双柱门，牌坊通过实心石返墙锚固于前院石围墙。
7. **四座风格各异、带真实开口与下沉楼梯的地铁建筑**：月洞门楼、蓝白鲸鳍玻璃弧顶亭、重檐四角飞檐阁、八角攒尖玉雕亭。
8. **大飞鱼吉祥物「福」字牌** + **外形中轴对称、内部左右差异化 0-DLC 原版造景**。

### v0.5.0 离线验收实测结果（12/12 PASS）
| 检查脚本 | 关键实测指标 | 结果 |
| :--- | :--- | :--- |
| `Tests/preflight.py` | `WhaleBayCity` 三套 LOD：`792,536 / 287,672 / 50,059`（预算 `800k / 300k / 65k`），尺寸 `400.0 × 608.0 × 154.46 m`；`BlueWhalePavilionPark`：`50,634 / 16,301 / 487`；42 项 `payload.sha256` 一致 | PASS |
| `Tests/clearance.py` | 三套 LOD 电车 / 错开 L2 & L3 火车 / L1 公交道 / L2 高架 / 西公交联络道 / 4 条公交站道限界 0 侵入 | PASS |
| `Tests/geometry_audit.py` | 10 组主结构落地、钟表无独立地柱、换乘塔位于开放峡谷、福字网格存在 | PASS |
| `Tests/native.py` | 82 项 CID 与几何/贴图完整；26 + 1 `Pedestrian Access Location` 全在步行区；282 节点坡度全 `<= 25%`；23 个原版站点（含 5 个公交站）；67 个区域；左右景观道具差异化 | PASS |
| `Tests/tracks.py` | 18 条错开轨道 + L2 高架 + 连通 L1 公交网（107 节点） | PASS |
| `Tests/frontage.py` | 双建筑临街入口与 `Walking Area` 贴地挂载（`m_ParentMesh = -1`） | PASS |
| `Tests/screens.py` | 6 项历史截图回归断言 | PASS |
| `Tests/gardens.py` | 4 座月庭、东西外廊差异化密植、全部树木距路网 `>= 4 m` | PASS |
| `Tests/ponds.py` | 喷泉水池齐备、禁用依赖零残留 | PASS |
| `Tests/content.py` | 对照 CS2 1.7.0f1 `resources.assets` 验证 67 个原版预制件 **0 DLC 锁定** | PASS |
| `Tests/InstallerSafety.ps1` | 隔离目录安装、状态校验、重复安装、防覆盖保护与完整回滚 | PASS |

---

## 4. v0.6.0 代码审查重点

- `SourceModel/station.py` 的 `girl()` 以手套表面为准，握把和中央横杆采用不同深度。塔楼由 `metro_tower()` 生成。围墙铜嵌饰使用朝外单面片。
- `SourceModel/architecture.py` 的 `imperial_clock()` 直接在 XZ 平面画刻度与指针。检查 `20 • Clock portal` 和 `20 • Clock masonry` 两个分组。
- `Tests/landmarks.py` 检查三档手掌接触、钟面射线、飞檐和标识。另用 `Tests/reimport.py` 读回真实交付文件。
- 对照 `Installer/native.json` 与 v0.5.0，七个更新的文件均保留 `previous050`。本版使用单独的恢复记录。

## 5. 一键复现与验收命令

```powershell
# 1. 导出 FBX / GLB / .blend 并编码 CS2 原生几何
$env:NATIVE_TMP = (New-Item -ItemType Directory -Force dist/streams).FullName
npm install --no-save --ignore-scripts meshoptimizer@1.3.0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel\export.py
python build\geometry.py $env:NATIVE_TMP
node build\geometry.mjs $env:NATIVE_TMP   # 需要 meshoptimizer

# 2. 重新生成 Prefab、CSV 路网、C# 路径与 SHA256 清单
python build\layout.py
node build\gen-baypaths.cjs
python build\manifest.py

# 3. 运行离线全量验收
python Tests\preflight.py
python Tests\clearance.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests\geometry_audit.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests\reimport.py
python Tests\native.py
python Tests\tracks.py
python Tests\frontage.py
python Tests\screens.py
python Tests\gardens.py
python Tests\ponds.py
node Tests\station_walk_check.cjs
node Tests\station_road_check.cjs
node build\versions.cjs
pwsh -NoProfile -File Tests\InstallerSafety.ps1
# 下面一项另需 UnityPy 和本机 CS2 游戏资源
python Tests\content.py "<CS2_DIR>\Cities2_Data\resources.assets"

# 单独重绘车站菜单图标时，在生成清单之前运行以下三行
# $env:VIEWS = 'WhaleBayCity_Icon'
# blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel\render.py
# Remove-Item Env:VIEWS

# 4. 渲染 10 张预览图
$env:PREVIEW_ONLY = '1'; $env:SIZE = '65'
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel\render.py
```
