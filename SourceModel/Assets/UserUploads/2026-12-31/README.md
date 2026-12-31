# 2026-12-31 原始建模素材

用户上传的两份文件，原字节保留，不做任何减面、重导出或格式转换。

| 原文件名 | 大小 | 仓库保存方式 |
| --- | ---: | --- |
| `20261231131152_ce3bdd00.glb` | 2,317,480 bytes | 直接保留原文件 |
| `20261231132100_a7c4e443.fbx` | 168,999,900 bytes | 两个无损二进制分卷，原文件名不变 |

## FBX 恢复
GitHub 普通 Git 文件上限 100 MiB。将本目录完整下载或克隆到本地，双击 **Restore-FBX.cmd**，或在 PowerShell 中执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Restore-FBX.ps1
```

脚本会按顺序校验并合并 `.part001`、`.part002`，生成原始 `20261231132100_a7c4e443.fbx`。如果同名文件已经存在且字节不同，将拒绝覆盖。恢复后的文件不需要再上传 Git。

`manifest.json` 记录原始文件及分卷的字节数和 SHA-256；GLB可直接下载使用。分卷不是降质或重新编码的模型。
