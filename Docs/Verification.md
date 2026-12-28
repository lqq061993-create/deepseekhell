# 蓝鲸幻想馆 v0.2.0 验收记录

## 离线检查

使用 Blender 4.3.2 逐份回读 FBX，检查全局单位、原始坐标、材质、几何及贴图坐标。通过 Python 3 的独立读取程序复核 FBX 7.4 二进制结构。图标和预览均由近景 FBX 渲染。

| 文件 | 三角面 | 原始顶点包围盒，厘米，Y 向上 | 零面积三角面 / UV |
| --- | ---: | --- | --- |
| DFY_BlueWhalePavilion.fbx | 57,474 | 6,400 × 4,000 × 6,400 | 0 / 0 |
| DFY_BlueWhalePavilion_LOD1.fbx | 17,165 | 6,400 × 4,000 × 6,400 | 0 / 0 |
| DFY_BlueWhalePavilion_LOD2.fbx | 487 | 6,400 × 4,000 × 6,400 | 0 / 0 |

- 三档网格共用原点和材质名称。基础色包含脸部、头发渐变及馆名。法线图为中性法线。UV 在色板上有意复用。
- 图集、图标格式和 PNG 分块完整性通过检查。按 FBX 实际坐标测量地块为 64 × 64 米。原始草案曾使用米坐标，本版本将厘米缩放烘焙进顶点。
- 以游戏地块正面为 +Z，入口在 (0, 32)，分叉点在 (0, 12.7)，主门在 (0, 9.2)。横向支路至 (±15, 12.7)。中轴在两池之间，支路避开了水池平面包围范围。该检查不模拟路网。
- 使用 ANTLR 4.13.2 和 grammars-v4 的 C# 语法解析器检查了安装器与游戏端源码。当前验证环境为 Linux，未执行 Windows 批处理、游戏程序集类型检查或编辑器导入。

从项目根目录运行 `python Tests/preflight.py` 即可重做离线模型、路径和完整性检查。Windows 下 `0-CheckOnly.cmd` 只在临时目录中尝试编译，不安装模组。手动修改打包输入后须重新生成 `payload.sha256`，保持源码为 UTF-8、LF 换行。

## 游戏内仍待复测

| 项目 | 通过条件 |
| --- | --- |
| 本机编译 | 记录游戏构建号。编译无错误，生成器记录实际 Game.dll 的 MVID。 |
| 空白编辑器 | 只生成一个独立地标。图标、贴图和三档模型完整。原模板未改变。 |
| 重启游戏 | 进入测试城市可找到地标，价格正确，8 × 8 地块和菜单项未重复。 |
| 放置与路网 | 可沿街放置，正门朝外。地坪不漂浮，没有持续断路提示。 |
| 游客 | 在已有旅游需求和交通的测试城市运行模拟，检查来访者目的地和进出口。仅有道路引用不足以确认到访。 |
| 唯一性 | 已建一座后，无法在同一城市放置第二座。 |
| 外观 | 近看脸部及馆名无杂色。拉远观察模型切换，夜间观察灯带、窗户和水池。 |
| 持久化 | 测试存档另存后重启。移除助手，保留本地生成资产，再次加载，确认没有丢失引用。 |

## 参考资料

- [Paradox 与 Colossal Order 的建筑导入流程](https://www.paradoxinteractive.com/games/cities-skylines-ii/news/adding-custom-assets)
- [AssetImportPanel 接口资料](https://ps1ke.github.io/Cities-Skylines-2-Modding-Guide/Game/UI/Editor/AssetImportPanel/)
- [CS2 MCP 的资产导入实测与单位说明](https://github.com/nachocheesedog/cs2-mcp/blob/main/docs/ASSET_PIPELINE.md)
- [CS2 MCP 的编辑器导入和本地化接口示例](https://github.com/nachocheesedog/cs2-mcp/blob/main/mod/AssetImport.cs)
- [Placemaker 对公园和地标数值的整理](https://github.com/jackwrichards/placemaker/blob/master/docs/PARK-STATS.md)

参考实现的许可见 [第三方许可](ThirdParty.txt)。本项目不包含游戏 DLL、原版建筑网格、外部模组服务或监听端口。

## 本地合并编译检查（2026-12-28）

- 模组 `DFY_BlueWhale` 版本 `0.2.0`：`mod.json` / `DFY_BlueWhale.mjs` / `source/Mod.cs` 的 `AssemblyVersion("0.2.0.0")` 三处一致（`build/versions.cjs` 核对通过）。
- `build/build.sh` 与 `build/build.ps1` 均在本机以 Roslyn `csc` + `Cities2_Data/Managed` 全部程序集实际编译通过，产出 `dist/DFY_BlueWhale/DFY_BlueWhale.dll`（36,864 字节）；编译前修复了旧接口 `builtin` → 本机程序集实际的 `isBuiltin`（4 处）。
- 合并后 `source/Mod.cs` 一次编辑器流程先后生成 `DFY_BlueWhalePavilion`（8×8 旅游地标）与 `DFY_WhaleBay`（40×40 站体模型）；站体步道由 `Network/walking_nodes.csv` 与 `walking_links.csv` 生成 45 条子步道（`source/BayPaths.cs`，83 个原始节点）。站体未包含原生交通网络、站点与寻路组件。
- 以上只证明本机编译与离线结构检查；编辑器导入、两座建筑的重启载入、放置、游客、存档重载仍未实测。
