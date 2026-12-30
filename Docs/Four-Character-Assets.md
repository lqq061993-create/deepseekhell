# 四款角色雕像资产总览

此分支整合主仓库原有的蓝鲸幻想馆、口水龙雕像，以及这次独立重修的两款星芒角色。主分支的车站及原生安装/卸载流程保持原样；本次未扩展原生安装器、未混用资产 ID，也不把静态模型称为已实测可用的建筑。

| 模型 | 模型目录 | 细节 |
| --- | --- | --- |
| 蓝鲸幻想馆 | [流畅版](../Art/BlueWhalePavilionPark/) · [高模版](../Art/BlueWhalePavilionParkHD/) | 继承主仓库原件 |
| 口水龙雕像 | [流畅版](../Art/DroolingDragonStatue/) · [高模版](../Art/DroolingDragonStatueHD/) | 继承主仓库原件 |
| 星芒 Q 版 | [三档 FBX 与贴图](../Art/StarlightChibi/) | 本次百万三角面母模及 LOD |
| 星芒常规版 | [三档 FBX 与贴图](../Art/StarlightMuse/) | 本次百万三角面母模及 LOD |

- 两款星芒：[独立建模说明](Starlight/README.md)、[几何与校验](Starlight/geometry.json)、[离线 QA](QA/Starlight.json)。
- 原有 [车站模型](../Art/WhaleBayCity/) 仍保留，不计入四款角色雕像。
- 原有精确百万面星芒版本保留在 [feat/starlight-face-1m](https://github.com/lqq061993-create/deepseekhell/tree/feat/starlight-face-1m)，早期母模保留在 [feat/starlight-characters](https://github.com/lqq061993-create/deepseekhell/tree/feat/starlight-characters)。没有修改旧分支。
- 星芒仅可在编辑器中独立试导，尚无游戏原生预制件。后续确定建筑占地、尺寸、定位和碰撞后再整合。
