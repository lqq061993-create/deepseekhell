# 星芒双像 · 百万面高模与三级游戏模型（面部修订版）

两张设定图分别对应一套三维静态造型。本轮以用户反馈的脸部不够像为重点，建立两套高密度可编辑母模，统一使用修订后曲面生成近、中、远三档。Q 版双手展开、双脚落地，常规版歪头抬手、单脚支撑。两套都保留紫金异瞳、双发髻、渐变长卷发、猫尾、四芒星发饰和分层宽袖。异瞳和眼线依然使用原创曲面贴图；眼窝、上下眼睑、鼻梁鼻尖、唇部和颊颌以曲面起伏表现。Q 版圆脸与常规版收窄下颌单独参数化，侧鬓后移避免挡眼，统一侧脸肤色，发绺加入细微纵向起伏。发束、指尖、衣褶、星饰、鞋底和尾巴有独立几何。

![在 Blender 中重新导入两份 GLB 后，同尺度渲染的角色正面](Starlight.jpg)

| 造型 | 近景外包尺寸，宽 × 深 × 高 | 源模型 | 三维预览 | 编辑器导入目录 |
| --- | --- | --- | --- | --- |
| Q 版 | 18.55 × 13.52 × 32.00 米 | [Blender](../../Model/StarlightChibi.blend) | [GLB](../../Model/StarlightChibi.glb) · [三视图](StarlightChibi.jpg) | [StarlightChibi](../../Art/StarlightChibi/) |
| 常规版 | 16.55 × 13.01 × 32.00 米 | [Blender](../../Model/StarlightMuse.blend) | [GLB](../../Model/StarlightMuse.glb) · [三视图](StarlightMuse.jpg) | [StarlightMuse](../../Art/StarlightMuse/) |

本轮只交付角色模型，已检查本地 Blender 正/侧面实际渲染。原画的美术相似度仍需用户目视确认，并非保证像素级还原。沿用蓝鲸幻想馆角色的 32 米高度做建筑尺度占位，含头顶翘发。正式建筑确定后可以整体等比缩放。原点位于脚下地面，常规版以支撑脚附近为基准，留意身后长发和尾部的突出范围。两座原有建筑、资产 ID、道路、安装包和存档都保持原状。

## 百万面母模

| 造型 | 高模三角面 | 近景 | 中景 | 远景 |
|---|---:|---:|---:|---:|
| Q 版 | 1,151,888 | 97,404 | 35,326 | 9,454 |
| 常规版 | 1,150,426 | 97,342 | 35,376 | 9,428 |

真实高模面数以 Blender 打开并统计后的结果为准，两份各有 21 个命名网格分件。高模先通过曲面、样条和发束高密度采样生成；游戏档由同一连续造型重采样、削减小件和褶皱，不是直接对高模执行 Blender Decimate。近景保留约 8.5% 高模三角面。高模用于后续编辑、细节评审与烘焙，不应直接作为游戏 LOD0。

- [Q 版高模正面](StarlightChibi_High_Front.jpg) · [侧面](StarlightChibi_High_Side.jpg)
- [常规版高模正面](StarlightMuse_High_Front.jpg) · [侧面](StarlightMuse_High_Side.jpg)
- [高模实测几何](high_geometry.json) · [Git 分片清单](../../Model/StarlightHighParts/manifest.json)

独立交付 ZIP 中的 `Model/StarlightChibi_High.blend` 及 `Model/StarlightMuse_High.blend` 可以直接在 Blender 打开。GitHub 分支为避免大文件接口限制，保存了每份完整工程的 3 MiB 分片（不是低模或占位文件）。下载分支后，在仓库根目录执行：

```sh
python SourceModel/Starlight/restore_high.py
```

脚本核对所有分片及最终 SHA-256，不覆盖不同内容的既有母模。与 ZIP 中的两份母模字节相同。仅需开高模时，无需运行任何游戏安装器。

## 怎样使用

- 继续修改造型时，打开对应的 `_High.blend` 母模，或近景 `.blend`。每款分成 21 个命名组，便于分别调整发束、袖口、裙摆、鞋和尾巴。已打包贴图，无绑定和动作。批量改动可从 [figures.py](../../SourceModel/Starlight/figures.py) 重建。
- 预览时，用支持 glTF 2.0 的软件打开 `.glb`。颜色、金属度和粗糙度、切线法线及自发光均已内嵌。可查看 [面部特写](Details.jpg)。宣传图采用正交相机与棚拍光照，游戏中的材质亮度、夜景和抗锯齿仍需实测。
- 制作摆件时，将游戏编辑器 **Asset Importer** 的 **Project Root** 指向 `Art`，在 **Assets Folder** 中选一个角色子目录，先以 **Static Object** 试导。保留目录内三份 FBX 和十五张 PNG 的原名及相对位置。逐一检查模型朝向、落地、轮廓、夜间星饰和远近切换，保存并重载验证。两款分别导入。
- 这些文件尚未生成游戏内预制件。原项目的安装器不会安装这两个模型。本次未配置建筑用地、入口、碰撞或模拟功能，也没有发布到 Paradox Mods。

## 三档几何和贴图

| 三角面数 | 近景 | 中景 · LOD1 | 远景 · LOD2 |
| --- | ---: | ---: | ---: |
| StarlightChibi | 97,404 | 35,326 | 9,454 |
| StarlightMuse | 97,342 | 35,376 | 9,428 |
| 每张贴图 | 2048 × 2048 | 512 × 512 | 512 × 512 |

![六份 FBX 重导后同尺度比较。上排 Q 版，下排常规版，每排从左至右为近、中、远景。](LOD.jpg)

每份 FBX 只有一个网格、一个材质和一套 UV，以二进制 7.4 存储。Blender 使用米制、Z 向上、正面朝 −Y，FBX 顶点使用厘米、Y 向上、正面朝 +Z。所有细节层级以鞋底落地。远景减少发束和褶皱、简化手指与小配件，贴近镜头应使用近景版。近景适合单体地标展示，尚未验证大量实例性能。

贴图使用 8 位 RGBA PNG。BaseColor 为不透明的 sRGB 颜色，Normal 为 OpenGL 切线空间法线。MaskMap 依次存放金属度、涂层、预留黑色、光滑度。ControlMask 全黑，保留原配色。Emissive 集中在星饰、镭射面料和眼部高光。脸部按曲面投影，发束和重复配件共用图集区域。修改共同区域时会同时影响多处相同材质。

## 离线复核

在项目根目录运行以下命令。两个测试都不会启动游戏。预检复用现有工程的 FBX 解析和 PNG 校验函数，重导测试核对两个源文件、两个 GLB、六个 FBX 的尺寸、贴图、法线、切线、分组及三角面。另对常规版裙内上腿顶点向前后投射射线，检查本次修复的穿出问题。该抽查不能排除所有视角的局部穿插。模型分件相互嵌合，未做适用于 3D 打印的封闭实体合并。

```sh
python3 Tests/starlight.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_reimport.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_high.py
```

[各部分面数与边界](geometry.json) · [文件校验清单](SHA256SUMS) · [官方编辑器导入说明](https://www.paradoxinteractive.com/zh-CN/games/cities-skylines-ii/news/adding-custom-assets) · [通道参考](https://cslmodding.info/cs2/textures/)

## 从参数重新生成

使用 Blender 4.3.2。重新画图集还需 Node.js 24、Inkscape 和 ImageMagick 的 `convert` 命令。若能找到 `zstd`，构建脚本会压缩 Blender 工程。使用工作副本运行，以下命令会覆盖这两款角色的同名产物。在 Blender 里手动改过的工程请另外保留。

```sh
node SourceModel/Starlight/atlas.cjs
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/build_high.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/build.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/portrait_high.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/studio.py
blender -b --factory-startup --python-exit-code 1 -P SourceModel/Starlight/lod.py
```

以上命令只重建模型和预览。重新导出后会产生新的二进制文件，请重新运行离线复核，再更新角色专用的 SHA-256 清单。
