# 苍隼堡 · 星芒商业公园（独立原生资产候选）

**占地 40×40 格，即 320×320 米。** 资产 ID 为 `CangsunCastlePark`；以已提交的蓝鲸幻想馆原生公园为模板构建全新的资源标识，原有资产、主分支安装器和用户城堡源文件均不改动。

![整体鸟瞰，Blender 设计预览](Docs/Overview.png)

## 设计
- 苍隼堡保留原始模块化石墙、塔楼、主堡、钟楼、城门和石桥，整体按 1.8 倍缩放；最高处约 71 米。
- 星芒选用用户指定 [四角色资产 R3 分支](https://github.com/lqq061993-create/deepseekhell/blob/e5f6ccef7a3bdc296dd1dd3ff6fd74fca72e0be6/Docs/Four-Character-Assets.md) 中常规版 `StarlightMuse` 的 FBX 与原始贴图，21 米雕像架在三米多层台座上，背后有接地金属星芒日轮。不是蓝鲸角色，也没有重新绘制人物外观。
- 中轴广场、护城河、石桥，东西两条半木构商业步行街，8 间主题商铺、4 个游戏原生 Kiosk 引用、遮阳棚及桌椅；东西两座花园停车庭院各 24 个设计车位，车行 U 形单向通道与步行通道分开。
- 公园调用仓库 `Network/vanilla.json` 中已有的原生树木、花坛、灌木、喷泉、长椅、路灯、咖啡桌椅、停车标记和路径资源；护城河及两座环形池为静态造型水面，喷泉引用原生对象。Blender 中的树木和喷泉为预览占位，不导出进游戏网格。
- 公园参数起始值：造价 1,900,000，维护字段 32,000，吸引力 120，访问容量 300，休闲效率 35，服务半径 1,800m；实际游戏平衡尚未测定。

[入口及城堡](Docs/Entrance.png) · [星芒特写](Docs/Starlight.png) · [商业街](Docs/Market.png) · [停车区](Docs/Parking.png) · [平面布局](Docs/Plan.png)

## 独立 Windows 安装包
下载 `Package/CangsunCastlePark-Windows.zip` 并完整解压。**这是原生资产候选，不需要常驻 DLL，也不依赖其他自行制作的资产。** 不从 GitHub 源码 ZIP 运行旧的根目录安装脚本。

1. 退出游戏；运行 `0-CheckOnly.cmd` 检查资产 SHA-256 和同名冲突。
2. 运行 `1-Install.cmd`，它只新增本公园的资源；遇到未知同名文件拒绝覆盖。运行 `2-Status.cmd` 检查文件。
3. 在公园分类搜索「苍隼堡 · 星芒商业公园」，用独立测试城市、平坦地面连接南侧道路。内部坐标采用 Blender X/Y；原生坐标为 (-X, Z, -Y)，临路正面为原生 +Z=160。
4. 退回安装前状态时，退出游戏后运行本包 `3-Restore.cmd`，只移除本次新增且哈希匹配的文件，不移除原有模组，不改存档。
5. **尚未进行实际游戏放置、停车车辆寻路、游客消费、存档重载或 DLC 依赖实测**。主题商铺和 Kiosk 为公园内的商业场景，不是独立可分区、计税的商业企业；48 个停车标记加原生单向车行路径为候选，不能据此断言车位可被 AI 使用。原生水体是喷泉引用，护城河只是静态水面。

## 文件和复建
- `Model/CangsunCastlePark.blend` 是独立可编辑场景，保留原城堡分件、原星芒、景观及预览集合；`Model/CangsunCastlePark.glb` 是中景单材质网格预览。
- `Art/CangsunCastlePark/` 三档 FBX 与对应五张纹理，适合另一个空白资产编辑器试导；`Native/` 已生成独立的 BuildingPrefab、网格、BC7 材质、贴图、图标和多语言信息。
- `SourceAsset/StarlightMuse/` 来自 R3 固定提交，源 FBX/贴图保留；`create.py` 输入用户提供的原始苍隼堡 Blender 文件（不需要覆盖原文件），`export.py` 从本工程导出。 `native_build.py` 使用父仓库已有原生模板和 BC7 算法。
- 使用 Blender 5.3、Python（NumPy/Pillow）、Node 26/meshoptimizer 1.3.0。在独立目录运行 `npm install --prefix CastlePark/work --no-save --ignore-scripts meshoptimizer@1.3.0` 后运行导出与原生编译。
- `Docs/layout.json` 是本地坐标表；`Docs/mesh.json` 是离线导出面数及包围盒；`Docs/native_validation.json` 记录原生编译和拓扑验证；`Docs/reimport.json` 记录 FBX/GLB 回读；`Docs/InstallerQA.txt` 是隔离测试目录安装/恢复检查。
- 正式上线前使用实际游戏 1.7.0f1 或安装版本试验证以上功能，不把离线数据当作游戏实际效果。

素材制作人维护的 R3 分支没有被修改。仅在独立功能分支交付此工程。
