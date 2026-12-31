# 鲸湾邮政中心离线验收

分支起点为 `ad3cdd8f3df35d900aff931dac704bc95c9ce793`。修复基线为 b7e695263edd502c4e9db5532561178b5ab94667。改动限于 `PostOffice/`，不改主线版本。基线顶层的 `Tests/preflight.py` 由于 `WhaleBayCityHD` 目录只有两份 FBX 而中止。基线原生清单实际包含车站和幻想馆。本目录采用自己的校验与独立安装流程，未改动或重新发布其他建筑。

## 证据与限制

- 使用 Blender 5.3.1 后台导入用户提供的 FBX，原始网格 1,971,592 面，含四张 8192² 贴图。仅保留经简化的角色和重排的贴图。原文件 SHA-256 为 `9a7d1fb6a752e29688647ecf3875169180ff02d9f5b3549e9d987167862cbfd7`。
- 六份导出 FBX 均在新进程中重新导入。核对米制尺寸、正面、UV 范围、材质、LOD 顺序及退化三角面。原生坐标采用 +Z 临街，Blender 采用 −Y 临街。每份网格只有一个材质。
- 六组原生几何编码后逐项解码，检查位置、法线、切线、UV 字节及索引三角形循环顺序。两个建筑的 28 个 CID 互不重复，与分支起点已有原生 CID 无交集。全部 56 个安装文件均有 SHA-256 校验。
- 每版分别校验 11 段步行路径、7 段单向车道、两个临街人行入口、四个行人生成点和两个车辆生成点。道路控制点及节点连通只作静态检查。
- 修复前高模通用检查报告 55 对近共面三角形和 314 个分离部件。修复中把地面标线嵌入铺装，补齐光伏支座、招牌背板和门厅连接；修正醒狮封闭岛法线并以原始纹理重新生成中远景闭合壳，保留角色外观、原春联和贴图坐标。最终保存的 Blend 用通用游戏资产检查复验，171,362 三角面、错误 0、自动跳过 0、近共面/悬空/背靠背/内嵌检测均为 0。仍有复用 UV 图集及个别边界重复顶点警告，完整记录在 Docs/QA/status.json；不是无警告的全局拓扑认证。
- 六份最终 FBX 导回 Blender 后，以 1 mm 容差执行 contacts.audit（含反向近共面检测与几何接触簇检查）：各档均 0 重叠对、0 分离簇；边界尺寸 96×80×24.28 m，单材质、UV 有效。面数：Lite 69,186 / 22,234 / 7,336；HD 171,362 / 69,186 / 22,234。
- 邮车离线验证：7 段单向连续 Bezier 道路，原生入口 (-43.4,0,+40)、出口 (+43.4,0,+40)；两邮车生成点位于 (±21,0.05,-33)，以原版 PostOffice01 的相对车道朝向配置，位于直道内部。六档各采样 473 个沿路车体姿态，另测试两个生成点；5.8×2.6×3.2 m 的保守测试体积、离地 0.18 m，均未碰到导出的建筑三角面。该体积不是已验证的游戏车辆实测尺寸，采样不是实际导航。
- PostOffice01 参考为旧版 1.1.7f1 的公开数据。逐项验证两版 PostFacility、CityServiceBuilding、ServiceObject、岗位与服务区组件、40 辆投递车、30 万邮件存储、1,500 信箱容量和 80 岗位；与普通地方邮局分工一致，邮政卡车容量和专用分拣率设为 0。对每版故意破坏容量、服务引用、道路节点和生成点等 12 种配置，检查均拒绝。没有模拟出车、收取/投递或邮件真实吞吐。
- Windows PowerShell 在全新临时用户目录中实测检查、安装、状态、重复安装、恢复、同名冲突和损坏拦截。测试使用独立目录中的占位文件确认无关内容未被改写。另从 b7e6952 原安装包升级到本修复包，确认未知冲突、文件篡改、损坏备份均被拒绝，回退先恢复旧版，再用旧包回退至初装前，旧安装记录和占位文件哈希保持一致。
- 尚未在真实游戏中导入、放置、运行、存读档或测试性能。建议在测试城市检查邮政菜单、入口吸附、车辆绕行、职员到岗、邮件收发、夜间照明和切换远近景时的表现。截图都是 Blender 渲染。

## 资源约定

沿用仓库幻想馆的原生渲染结构和车站的坐标变换、索引压缩方式。新的建筑自行设置服务、岗位、车辆和步行路径。邮政服务和菜单引用比对了 [PrefabDumpMax 的 PostOffice01 与 PostOffice02 数据](https://github.com/CitiesSkylinesModding/PrefabDumpMax/tree/main/Dumps)（1.1.7f1）。字段含义参阅 [PostFacility 组件文档](https://ps1ke.github.io/Cities-Skylines-2-Modding-Guide/Game/Prefabs/PostFacility/)。游戏更新后仍需验证这些引用。仓库不含游戏 DLL、存档或整份外部数据集。

## 复现步骤

在完整分支的 `PostOffice` 中执行。需要 Blender 5.3、Python 3.12、NumPy、Pillow、Node.js 26 与 meshoptimizer 1.3.0。原生编译会只读使用同一提交中上一级 `Native/BlueWhalePavilionPark` 的模板及其 Surface、Geometry 文件。建议在新的工作副本内构建，避免覆盖修改中的导出文件。

```powershell
New-Item -ItemType Directory -Force .cache
Copy-Item Model/Source/* .cache
npm install --prefix .cache meshoptimizer@1.3.0
blender -b --factory-startup --python-exit-code 1 -P build/post/model.py -- .cache
python build/post/portable.py
blender -b --factory-startup Model/WhaleBayPost.blend --python-exit-code 1 -P build/post/render.py
python build/post/native.py .cache
python build/post/manifest.py
python Tests/postoffice.py
python Tests/postal_service.py
blender -b --factory-startup --python-exit-code 1 -P Tests/reimport.py
python Tests/installer.py
# 从 b7e6952 归档的 PostOffice 目录验证升级与两步恢复：
# python Tests/upgrade.py <旧版PostOffice目录>
python build/post/package.py
```

默认使用已交付的图集和四档简化角色。若从原始 FBX 重新制作，在建模前执行以下两步。图集生成使用 Windows 的微软雅黑粗体。

```powershell
blender -b --factory-startup --python-exit-code 1 -P build/post/reduce.py -- "20261231161903_3d9d3a98.fbx" .cache
python build/post/atlas.py .cache
```

## 建议实际游戏验收（未执行）

在另一台装有游戏的电脑，用复制的测试城市和匹配的游戏版本，先选择普通原版邮局做对照，再单独放置流畅版鲸湾邮政中心。接好平直临街道路，确认通信服务菜单、职员到岗、邮件仓储变化、邮车从入口绕后场驶出、执行收取和投递任务后返回；记录车辆统计和邮件量。最后保存并完全退出重载，再测试昼夜光照和 LOD 切换。不要以配置的车容量或静态净空代替实测结果。
