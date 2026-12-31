# Deepseekhell · 纯素材库

本分支是独立的纯素材归档（非模组），从 deepseekhell 的 7 个原有分支整理而来。模型、贴图和分卷均复用原 Git blob，不重新导出、不减面、不改变原始字节。没有游戏插件、DLL、原生游戏预制件、安装器、交通运行配置或模组源码。

## 最新素材导航

| 分类 | 目录 | 内容 |
| --- | --- | --- |
| 建筑与景观 | [Art](Art/) | 蓝色大肥鱼站、蓝鲸幻想馆、口水龙雕像（Lite/HD）、星芒 Q 版及常规版，对应 LOD FBX 和 PBR 贴图 |
| 可编辑模型 | [Model](Model/) | 站房、星芒的 Blend/GLB、百万面母模分卷 |
| 新上传原件 | [12月31日用户素材](SourceModel/Assets/UserUploads/2026-12-31/) | 两份 GLB、两份 FBX 原件（大 FBX 无损分卷） |
| 树木 | [SourceModel/Trees](SourceModel/Trees/) | 银杏、红梅、玉兰原始树模型和贴图 |
| 角色数据与纹理 | [SourceModel/Assets](SourceModel/Assets/) · [SourceModel/Starlight](SourceModel/Starlight/) | 原始角色网格 NPZ、UV 数据、星芒 ORM 图 |
| 苍隼堡 | [CastlePark](CastlePark/) | V2 非对称商业公园的纯 Blend、GLB、FBX、贴图、视觉预览和星芒参考原件；无游戏包 |
| 视觉参考 | [Docs](Docs/) · [Menu](Menu/) | 原始渲染、角色转台、图标与规划视觉参考 |
| 历史变体 | [Variants](Variants/) | 既有历史分支的不同模型、纹理和预览；完整同组模型与贴图相匹配 |
| 索引与来源 | [MaterialCatalog.csv](MaterialCatalog.csv) · [SourceRevisions.json](SourceRevisions.json) | 文件大小、Git blob 哈希、原路径和来源提交 |

## 恢复无损大文件

- [用户素材目录](SourceModel/Assets/UserUploads/2026-12-31/)：下载完整目录后双击 Restore-FBX.cmd，还原两份 FBX；不需安装任何模组。
- 星芒母模：在本分支根目录执行 python Model/StarlightMasters/restore.py。各历史变体各自有独立的 Model 与 Docs，使用对应目录内的 restore.py。
- HD FBX 可能与同名 Lite 模型共享已保留的纹理图，请同组取用模型与贴图。
- 所有用户素材和可恢复的星芒母模都通过 SHA-256 核验。此分支只提供艺术素材，并非游戏运行资产。

纳入 431 个模型、图像、视频及分卷文件，共 453 个原始素材与配套元数据文件；展开体积约 1257.8 MiB，Git 中唯一原始 blob 合计约 1028.5 MiB。建议按需下载，不必一次获取全部历史变体。

## 来源版本

- main：3cd723ff7b1870e69dd529345a87b2b3202335de
- feat/four-character-assets-r3：e5f6ccef7a3bdc296dd1dd3ff6fd74fca72e0be6
- feature/cangsun-castle-park：46d872b88112391ef64030189461f4384551a302
- feat/starlight-face-1m：2dbb3897e6b161d657ea2951162d435b550e2d0e
- feat/starlight-characters：dd6072a8b7684a19c1051bfd9c8f219dda268303
- feat/v0.5.0-staggered-rail-bus-paifang：9ec042c34390dcfb5961ce3cc8d518bb79cbf042
- fix/native-station：b7d1b2951cbbc50194420e0dc00f81c335c68a27

本分支从空树建立，仅保存素材。原有模组分支与主分支均保持不变。
