# 鲸湾邮政中心离线验收

分支起点为 `ad3cdd8f3df35d900aff931dac704bc95c9ce793`。改动限于 `PostOffice/`，不改主线版本。基线顶层的 `Tests/preflight.py` 由于 `WhaleBayCityHD` 目录只有两份 FBX 而中止。基线原生清单实际包含车站和幻想馆。本目录采用自己的校验与独立安装流程，未改动或重新发布其他建筑。

## 证据与限制

- 使用 Blender 5.3.1 后台导入用户提供的 FBX，原始网格 1,971,592 面，含四张 8192² 贴图。仅保留经简化的角色和重排的贴图。原文件 SHA-256 为 `9a7d1fb6a752e29688647ecf3875169180ff02d9f5b3549e9d987167862cbfd7`。
- 六份导出 FBX 均在新进程中重新导入。核对米制尺寸、正面、UV 范围、材质、LOD 顺序及退化三角面。原生坐标采用 +Z 临街，Blender 采用 −Y 临街。每份网格只有一个材质。
- 六组原生几何编码后逐项解码，检查位置、法线、切线、UV 字节及索引三角形循环顺序。两个建筑的 28 个 CID 互不重复，与分支起点已有原生 CID 无交集。全部 56 个安装文件均有 SHA-256 校验。
- 每版分别校验 11 段步行路径、7 段单向车道、两个临街人行入口、四个行人生成点和两个车辆生成点。道路控制点及节点连通只作静态检查。
- Blender 高模通用网格检查仍报告 55 对近共面三角形及 314 个分离部件，集中在角色小片、绿化、屋顶设备、地面标线、标牌和中庭交界。贴图色块、窗格和灯带有意复用 UV。已检查正、侧、背、斜视和 Cycles 渲染，未发现明显大面积缺面。通用检查未全通过，仍需进游戏观察近看或移动镜头时的局部闪烁及小件悬空。
- Windows PowerShell 在全新临时用户目录中实测检查、安装、状态、重复安装、恢复、同名冲突和损坏拦截。测试使用独立目录中的占位文件确认无关内容未被改写。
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
blender -b --factory-startup --python-exit-code 1 -P Tests/reimport.py
python Tests/installer.py
```

默认使用已交付的图集和四档简化角色。若从原始 FBX 重新制作，在建模前执行以下两步。图集生成使用 Windows 的微软雅黑粗体。

```powershell
blender -b --factory-startup --python-exit-code 1 -P build/post/reduce.py -- "20261231161903_3d9d3a98.fbx" .cache
python build/post/atlas.py .cache
```
