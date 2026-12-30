# 星芒双像 · R3 接续精修与三档游戏资产

本版是从原对话最后可取回的百万面母模版本（2dbb389）重新精修的独立续作，**并不是原对话遗留的、无法访问的 R3 工程字节副本**。各保留 1,000,000 三角面、27 个分件，包含真实模型重渲染的正面、斜侧与侧面。原始站姿和两款头身比例不变。

- 下唇和下巴：原版灰模中也能看到分层，因此重塑下颌纵向深度与低频嘴部曲面，而不是靠遮罩或后期涂抹去掉阴影。
- 表情：小弧度、低凸起的嘴线与 UV 绘制对齐，移除原来嘴下的亮色水平区域。
- 猫耳：整个耳朵、内衬和绒毛统一向外旋转及收窄前后厚度，保持饰品与头部姿态。
- 常规版：加宽下颌中下部，保持较小头身比，收柔鼻尖与面部轮廓。

![新版与旧版同灯光面部对照](Starlight-Faces.jpg)

## 文件

| 用途 | Q 版 | 常规版 |
|---|---|---|
| 百万面母模 | Model/StarlightChibi_Master.blend | Model/StarlightMuse_Master.blend |
| 近景 | [Blend](../../Model/StarlightChibi.blend) · [GLB](../../Model/StarlightChibi.glb) | [Blend](../../Model/StarlightMuse.blend) · [GLB](../../Model/StarlightMuse.glb) |
| 编辑器 FBX | [三档与贴图](../../Art/StarlightChibi/) | [三档与贴图](../../Art/StarlightMuse/) |
| 高清面部 | [三角度](StarlightChibi-Portrait.jpg) | [三角度](StarlightMuse-Portrait.jpg) |

[全身 360° 实际母模预览](Starlight-Full360.mp4) · [四款雕像目录](../Four-Character-Assets.md) · [面数和重采样记录](geometry.json) · [离线 QA](../QA/Starlight.json)。

从 GitHub 下载后运行 `python Model/StarlightMasters/restore.py`，对编号分卷和完整母模做 SHA-256 校验后恢复两份 .blend，已有不一致同名模型会拒绝覆盖。完整 ZIP 已包含合并母模。运行时无需高模分卷，编辑器只选 Art 下对应角色目录。

## 重建与导入

重建前备份本地修改，Blender 4.3.2、Node.js 24、Inkscape、ImageMagick 和 zstd。如已有手工拓扑修改，请不要盲目重建。当前模型暂定高度 32 米，从母模重采样出近、中、远，颜色、控制图、发光、遮罩、切线法线贴图与 FBX 对应保存，近景图 2048²，中远景 512²。

```sh
node SourceModel/Starlight/atlas.cjs
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/Starlight/master.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P SourceModel/Starlight/build.py
python Tests/starlight.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_master.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/starlight_reimport.py
```

使用独立空白编辑器场景，以 Static Object 分别试导这两个角色。保留各角色三份 FBX、十五张 PNG 的原名。32 米仅为此资产雕塑比例，并非最后建筑尺寸。**未进行游戏内实测**，未改变原有建筑、安装器或资产 ID，未发布 Paradox Mods；后续等建筑方案确定再配占地、碰撞、入口和模拟功能。现阶段还不是新建可直接放置的游戏建筑。
