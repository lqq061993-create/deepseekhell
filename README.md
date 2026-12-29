# 大肥鱼建筑 v0.5.0（DFY_BlueWhale）

> **AI 审查与工程导航**：[AI_REVIEW_GUIDE.md](AI_REVIEW_GUIDE.md) · **下一版 v0.6.0 详细改进方案（待实施）**：[Docs/v0.6.0-Plan.md](Docs/v0.6.0-Plan.md)  
> [安装和恢复说明](Docs/Ready-Package.txt) · [模型与离线验收](Docs/Verification.md)

![新版车站正面总览，Blender 渲染](Docs/StationFront.png)

## v0.5.0 核心更新

1. **双建筑人行道寻路全闭环修复**：`WhaleBayCity`（50 × 76 格）与 `BlueWhalePavilionPark`（8 × 8 格）全部临街入口与步行区采用贴地挂载（`m_ParentMesh = -1`），26 + 1 处 `Pedestrian Access Location` 100% 落于 `Walking Area` / `Hangaround Area` 内，车站 282 节点 / 316 条人行边全线坡度 `<= 25%`。
2. **水平错开二三层铁路 + 双独立玻璃连廊**：四座铁路站台改为 L2（+12 m，`z = -208, -256`）与 L3（+24 m，`z = -232, -280`）交替水平错开，分别配备独立 L2（`X = ±38`）与 L3（`X = ±60`）玻璃换乘连廊。
3. **二层高速 + 一层公交专用道直连左侧公交站**：保留 L2（+12 m）双向高架路，底层改为 L1（0 m）`Double Public Transport Lane` 公交专用道，经西侧下沉通道穿越电车轨直连左侧 4 条公交车道与 3 座原版 `Integrated Bus Stop` 候车岛。
4. **全站圆柱浮雕云耳柱式 + 消除悬空与穿模**：替换核心方柱为 `cloud_column` 圆柱浮雕云耳样式，补齐后宫落地基座与重檐亭托台，修复 15 处扶梯/立柱/围墙/连廊穿模。
5. **钟表上主建筑 + 嵌入式五间六柱大门牌坊**：拆除 104 m 独立钟柱，将大钟与牌匾直接锚固于主殿立面；正门增设嵌入前院石围墙的五间六柱朱红鎏金牌坊。
6. **四座独立带开口、风格各异地铁建筑 + 大飞鱼手持「福」字**：月洞门楼、鲸鳍玻璃弧顶亭、重檐四角飞檐阁、八角攒尖玉雕亭；大飞鱼前加挂红金菱形「福」字。
7. **外形中轴对称、内部左右各有千秋**：全部 67 项原版预制件均通过本机 CS2 1.7.0f1 `resources.assets` 实测校验，**0 DLC 依赖锁**。

> **已知待改项（已出详细方案、本版暂未修改代码）**：见 [Docs/v0.6.0-Plan.md](Docs/v0.6.0-Plan.md)（含①大飞鱼双手持「福」字优化、②大理石大钟下半圆被锚固石块遮挡修复、③地铁中心主建筑升级为三层塔楼）。

## Windows 安装与回退

完整解压后**退出游戏**，双击根目录 `1-Install.cmd`（或运行 `Installer/Native.ps1 -Action install`），成功后直接进城即可。支持从 v0.3.x / v0.4.0 无损升级并自动备份至 `ModBackups\DFY-native-050`；回退请退出游戏运行 `3-Restore.cmd`。

**旧城请先另存并重新放置。** 新春宫城占地 `50 × 76` 格（`400 × 608 m`），内置 18 条轨道、L2 高架、L1 公交网及 23 处原版停靠站（含 5 处公交站）。

## 渲染预览

![全景鸟瞰](Docs/GrandStation.png)

![水平错开 L2/L3 火车站台与双独立连廊](Docs/Platform.png)

![四座风格各异带开口地铁建筑](Docs/MetroGates.png)

![后宫落地柱廊与防穿模后楼梯](Docs/RearStair.png)

![正门五间六柱牌坊](Docs/MainPaifang.png)

![大飞鱼吉祥物与菱形福字](Docs/MascotFu.png)
