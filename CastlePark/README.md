# 苍隼堡 · 星芒商业公园 V2（非对称路网版）

**40×40 格 / 320×320 米。** 原生候选资产 ID 仍为 `CangsunCastlePark`，保留之前模型及资产 ID，旧版提交仍可下载。此次移除两条自制商业街，不占用商业预留地。

![非对称总体效果 · Blender 设计预览](Docs/Overview.png)

## 平面设计
- **西停车、东商业、中央星芒、北城堡**。西侧停车庭院约 101×91 米，四条石材车行道、8 排停车位，共 136 个设计车位。原生单向隐形道路沿蛇形连续路线连接中轴公共道路，入口与出口分开。树阵排水绿岛、花坛和独立人行走道采用原生资产。
- 东侧预留 4 组 8 米规划格，共 **84 格**（5,376 m² 规划净地），公共双向道路取自仓库已有原版 `Small Road` GUID。预留区域内无自制建筑、无覆盖网格、无任何原生道具或 Park/Walking Area，允许玩家自己决定区划；图中淡绿色网格只用于规划预览，不写入游戏材质或预先设商业区。
- 中央 *横贯公共道路* 接西停车、东商业区和南端外接道路，中轴过街到古堡石桥。公园主堡保留原始形态和 1.8 倍尺度，最高 70.97 米。星芒使用 [R3 常规版原模型](https://github.com/lqq061993-create/deepseekhell/blob/e5f6ccef7a3bdc296dd1dd3ff6fd74fca72e0be6/Docs/Four-Character-Assets.md)，由 21 米放大为 **31 米**，坐在 3.45 米石台上，星芒金属环也加大并落地。
- 北西侧疏密林地与咖啡休闲庭院、北东侧不对称花园与躺椅区。游戏原生 `Kiosk01/Kiosk03`、`TableCommercial01`、`ChairCommercial01`、`Parasol01`、`DeckChair01`、喷泉、乔木、灌木、花坛、路灯、长椅等通过 `Network/vanilla.json` 已有 GUID 直接引用，不移植其他模组资源。预览中的示意树木、家具、道路与规划网格全在不导出的集合中。护城河仍为静态造型水面，喷泉为原生对象。
- 起始模拟参数：造价 2,100,000、维护字段 36,000、吸引力 140、访客容量 400、休闲效率 35、服务半径 1,800m；尚需实测平衡。

[完整平面](Docs/Plan.png) · [带坐标规划图](Docs/ZonePlan.svg) · [东侧空白商业道路](Docs/Market.png) · [136 车位停车区](Docs/Parking.png) · [31 米星芒](Docs/Starlight.png) · [原生园林布置](Docs/Garden.png)

## Windows 独立包
下载 `Package/CangsunCastlePark-Windows.zip`，完整解压到较短的本地目录。无需常驻 DLL，不用主仓库旧 installer。
- 如果已安装 V1，先退出游戏，使用 V1 **原安装包**的 `3-Restore.cmd` 清理 V1，再安装 V2。原 ID 保持不变，V2 不覆盖不认识的旧文件。由于道路布局已变，勿直接替换已放置资产，先测试新城市。
- 退出游戏；依次运行 `0-CheckOnly.cmd`、`1-Install.cmd`、`2-Status.cmd`，到公园分类搜索「苍隼堡 · 星芒商业公园」。连接正面临街端点原生坐标 (-40,0,+160)，还保留横贯道路两侧端点。测试完毕可退出游戏，运行 V2 自带 `3-Restore.cmd` 回退本次新增的文件。
- **真实游戏区划是待验收项**：原生 `Small Road` 引用和完整道路图已生成，商业地块完全留空；然而建筑地块边界仍是 40×40 格，游戏是否允许在单一建筑地块内生成可刷的商业网格及真实停车寻路尚未验证。如果游戏阻止在 40×40 地块内刷区，需要将公园/停车与商业路网拆为独立地块，而不是在模型里烘焙假区划。没有生成任何商业企业，也未自动划商业区。
- **尚未实际进入游戏验证**道路连接、停车 AI、区划、访客、存档重载。原生包是离线编译与隔离安装通过的候选版，不是实机联调完成的正式发布。

## 文件
- `Model/CangsunCastlePark.blend`: 原城堡分件、R3 星芒、停车、园林及预览；`Model/CangsunCastlePark.glb`: 中档网格，不含原生道路、道具及规划格。
- `Art/CangsunCastlePark/`: 三档 FBX 及五通道贴图。 `Native/`: 17 个 CID、34 个原生资源文件（BuildingPrefab、LOD 网格、BC7 纹理、材质、图标、语言）。
- `Docs/layout.json`: 本地设计坐标（Blender X、Y、Z，原生坐标转换 (-X,Z,-Y)）；`Docs/Roads.csv`、`Docs/CommercialPlan.csv`、`Docs/ParkingBays.csv`: 原生道路及区划坐标。
- `Docs/mesh.json`、`Docs/native_validation.json`、`Docs/reimport.json`、`Docs/InstallerQA.txt`: 离线导出、原生拓扑、几何回读、隔离安装记录。
- `SourceAsset/StarlightMuse/`: R3 固定提交原始 FBX 与贴图。用用户提供的苍隼堡原始 Blend 运行 `create.py`，从生成的新 Blend 运行 `export.py`，之后用 Python NumPy/Pillow 和 Node/meshoptimizer 1.3.0 运行 `native_build.py`、`verify_reimport.py`、`package.py`。原始文件不覆盖。
- V1 旧包留在 [992c492](https://github.com/lqq061993-create/deepseekhell/tree/992c49283f751aa4df776a8cff35177955cf63f6/CastlePark)。

本分支不修改蓝鲸站、其他雕像或全局原生安装器。
