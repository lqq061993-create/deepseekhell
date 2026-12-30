# 星芒双像 · 百万面高模与三档游戏模型

每款高模有 **1,000,000 个三角面、27 个可编辑网格**。Q 版保留饱满的脸颊和短弧嘴，常规版下颌更尖，眼尾较长，抬手食指靠近脸颊。两套都调整了鼻梁、嘴角、眼窝深度和脸侧刘海。虹膜、腮红和高光画在图集上，眼睛表面、上眼睑、睫毛和嘴线另有几何。高模还保留细发、耳内绒毛、盘发绕线和腰间链环。

![初版正面与本版高模的正面、斜侧面和侧面](Starlight-Faces.jpg)

[两款高模的转面预览](Starlight-Portraits.mp4) · [Q 版面部大图](StarlightChibi-Portrait.jpg) · [常规版面部大图](StarlightMuse-Portrait.jpg)

第一列用最初的角色工程 `a564694` 重渲染，后三列用本版高模。特写调平了头部，方便对照五官。全身图保留原始站姿和头部角度。预览使用 Blender 棚拍光照，尚未在游戏中实测。

## 选文件

| 用途 | Q 版 | 常规版 |
| --- | --- | --- |
| 继续精修 | `Model/StarlightChibi_Master.blend` | `Model/StarlightMuse_Master.blend` |
| 近景分件 | [Blender](../../Model/StarlightChibi.blend) · [GLB](../../Model/StarlightChibi.glb) | [Blender](../../Model/StarlightMuse.blend) · [GLB](../../Model/StarlightMuse.glb) |
| 编辑器试导 | [StarlightChibi](../../Art/StarlightChibi/) | [StarlightMuse](../../Art/StarlightMuse/) |
| 全身三视图 | [双脚落地](StarlightChibi.jpg) | [歪头抬手](StarlightMuse.jpg) |

**完整下载包**内有两份已合并的高模，解压后直接打开 `Model` 中以 `_Master.blend` 结尾的文件。每份工程内嵌四张贴图。选中 01 可修脸型，22 可调整眼睛曲面，23 可调整眼睑、眉和睫毛，24 可调整嘴线。近景工程保留 24 个分件。模型为静态造型，未绑定骨骼和表情控制器。

**从 GitHub 下载**时，高模按 [编号分卷](../../Model/StarlightMasters/) 存储。完整下载此分支后，从项目根目录运行 `python Model/StarlightMasters/restore.py`。需 Python 3.9 以上，无第三方依赖。脚本先核对两份工程的 SHA-256，再写入 `Model`，遇到内容不同的同名文件会停止。分卷只用于存储，导入编辑器时只选下方的 Art 子目录。

![近景 GLB 重导后的全身对照](Starlight.jpg)

## 面数和距离层级

| 造型 | 高模 | 近景 | 中景 LOD1 | 远景 LOD2 |
| --- | ---: | ---: | ---: | ---: |
| StarlightChibi | 1,000,000 | 116,960 | 39,490 | 9,462 |
| StarlightMuse | 1,000,000 | 116,754 | 39,540 | 9,436 |

高模先保存到磁盘，再由 [减面脚本](../../SourceModel/Starlight/reduce.py) 读回。脸部和具有相同结构的部件沿原曲面采样，简化后无法逐一对应的发束、袖口和小件投影到同名高模表面。距离或变形超出阈值的点保留设计位置，避免细小部件贴到相邻曲面上。鞋底和最高点固定在相同高度。每档的采样数、保留点数、高模校验值和各组面数见 [geometry.json](geometry.json)。

近景保留嘴线和独立睫毛，中景减少细发、手指细分和饰件，远景将五官细节主要交给脸部贴图。远景贴近观察时可见轮廓棱角和饰品省略。贴图分辨率为近景 2048 × 2048、中远景 512 × 512。FBX 每档均为单网格、单材质、一套 UV。BaseColor 保存原配色，Normal 是切线法线，MaskMap 保存金属度、涂层、预留黑通道和光滑度，ControlMask 为黑色，Emissive 用于眼部与星饰等局部亮色。

![六份 FBX 重导，按近、中、远从左至右排列](LOD.jpg)

## 导入《都市：天际线 II》

1. 解压后将编辑器 Asset Importer 的 Project Root 指向 `Art`。在 Assets Folder 中选一个角色子目录，以 Static Object 试导。另一个角色单独试导。
2. 保留每个角色文件夹内三份 FBX 和十五张 PNG 的文件名。Blender 使用米制、Z 向上、正面朝 −Y。FBX 为二进制 7.4，厘米制、Y 向上、正面朝 +Z。暂用项目现有的 32 米高度，含头顶翘发。近景外包尺寸按宽、深、高分别约为 18.54 × 13.16 × 32 米和 16.56 × 13.01 × 32 米。
3. 实机检查朝向、双脚或支撑脚落地、刘海与睫毛遮挡、各档轮廓切换和夜间亮度，保存后重载。具体建筑确定后再调整比例、占地、入口和碰撞。

目前只制作角色。未改动原有两座建筑、资产 ID、安装器或存档。未生成游戏预制件，未配置建筑模拟功能，未发布到 Paradox Mods。发束、衣片和金属件按分件造型嵌合，局部仍可能穿插。

## 离线验证与重建

先准备完整高模，再在项目根目录运行。验证工具复用项目原有的 `Tests/preflight.py`。测试检查高模完整性、三角面、贴图、UV、法线、切线、落地和高度，并抽查常规版手指与脸颊距离、近景裙摆对大腿的遮挡。

```sh
python3 Tests/starlight.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_master.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_reimport.py
```

下列重建命令会覆盖同名生成物。先备份手改工程，再在独立工作副本中运行。使用 Blender 4.3.2、Node.js 24、Inkscape、ImageMagick 和可选的 zstd。新增或删除控制曲线时需重新分配高模面数，并保持几何采样布局与原拓扑一致。高模改点后可单独运行 build.py 重新采样，手工改拓扑则需同步修改生成脚本。重新导出后要更新分卷和校验清单。

```sh
node SourceModel/Starlight/atlas.cjs
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/master.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/build.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/heads.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/studio.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/lod.py
```

[离线记录](../QA/Starlight.json) · [校验清单](SHA256SUMS) · [编辑器参考](https://www.paradoxinteractive.com/zh-CN/games/cities-skylines-ii/news/adding-custom-assets)
