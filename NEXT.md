# 大肥鱼 · 蓝鲸幻想馆下一阶段开发方案（AI 执行入口）

> **For agentic workers:** 使用 superpowers:subagent-driven-development 或 superpowers:executing-plans（可用时）逐任务执行。机器清单：`Docs/DevelopmentPlan.json`。任务未执行前不得标成完成。

**Goal:** 从 v0.2.0 待实测生成器推进为稳定、可在《都市：天际线 II》中独立放置、具备实际旅游休闲功能的地标资产。

**Architecture:** 保留 FBX/PBR 贴图和原生预制件导入链；C# 助手只在明确授权的空白编辑器中一次性生成；真实游戏程序集本地编译，不额外引入常驻模组。先功能、后美术和性能、最后发行。

**Tech Stack:** Blender、FBX、CS2 Asset Editor、C#、Unity ECS、本机 .NET/Windows CMD、Python 3、GitHub。

**Spec / 基线:** `README.md`、`Docs/Verification.md`、提交 `b9183d263d70e41904a64d2a18cc006290a9febe`。已知版本 v0.2.0；三档 57,474/17,165/487 三角面、5 张 2048² RGBA 贴图、512² 图标、64×64m / 40m。离线预检通过；**尚未实际游戏编译、导入、放置和游客验证**。

## 1. 优先级

| 里程碑 | 目标 | 放行标准 |
| --- | --- | --- |
| v0.2.1 | 安全的本机测试生成器 | 临时目录测试、真实程序集编译、身份记录 |
| v0.3.0 | 可放置可旅游 | 独立预制件、道路、访客、唯一性、存档重载及移除助手 |
| v0.4.0 | 视觉、性能及可选景观 | 同场景对照、功能无回归 |
| v1.0.0-rc.1 | 发布候选 | 版本同步、回滚、包哈希、完整证据；另行授权正式发布 |

现有造价 800000、维护字段 40000、吸引力 75、休闲效率 30 是测试起点，不是实际模拟结果。先保持 8×8 主题馆与角色形象，再考虑衍生小型资产，不同时开发多个尺寸。

## 2. 全局约束
- 保留原有资产 ID、8×8 地块、64×64m、40m 总高、+Z 正面、32m 角色与原形象
- 不得自动删除、覆盖未知同名资产或原版模板、游戏安装与存档
- 不得将游戏程序集、绝对用户路径、存档、未脱敏日志、凭据提交到仓库
- 无 Windows 真机证据时只可标记离线通过，不得伪造编译、导入、游玩或发布结果
- 执行前读最新源码和 git 状态，保留用户改动，新建独立工作分支；申请执行后才改生产代码
- 不引入联网服务；本地助手用于一次性生成，最终资产允许移除助手后继续使用
- v0.2.0 及修复前仅做 check-only；禁止在缺少空白工作区验证与显式新触发的助手上安装后启动编辑器。
- 每次改动哈希覆盖的文件后，按真实字节重新生成清单；新增 C# 文件必须同步编译输入、payload 校验和预检。
- 证据级别：离线几何与逻辑 → Windows 临时目录夹具 → 正式程序集编译 → 实际编辑器 → 测试城市运行 → 发布候选。不得以低层证据冒充高层。
- 无真机时可继续独立离线任务，遇到实机硬门槛标 blocked，列明需要的游戏版本、DLL 或测试机，不得改安全条件绕过。
- 每任务独立提交；修改前读当前 HEAD、确认工作树及用户改动。真实游戏不自动关闭、放置、删除或保存用户主城市。

## 3. 源码审计 / Review Focus

| 代码位置 | 当前边界（源代码观察，非已复现的实机故障） | 任务 |
| --- | --- | --- |
| Installer/Setup.cs Main / Stage / CanRestore / RemoveHelper | Data 目录提交与 DLL 复制分两步；应识别中断并重新检查游戏是否关闭；旧 receipt 不等于新安装成功 | P0-02、P0-03 |
| Source/Pavilion.cs OnUpdate / Begin / RunImporter | GameMode.Editor 不等同于空白项目；需验证实际调用签名、唯一提交、失败停止 | P1-01 |
| Configure / SameComponentGuard / Verify | 保持同名及共享组件守卫；区分保存、注册和重启持久化 | P1-01 |
| CheckCity / PathsToDoor | PLACED 证明读取建筑及道路引用，不证明游客到访；旧 placed.ok 不等于新运行证明 | P1-02 |
| Tests/preflight.py / Art / Menu | 字符串检查、几何和贴图检查不等于程序集编译或游戏外观；静态景观与中性法线不能冒充动态效果 | P2-01、P2-02 |
| 版本及清单 | 版本、签名、游戏 MVID、助手 SHA-256 和候选包应绑定，旧记录不可冒用 | P3-01 |

## 4. AI 逐项任务

JSON 含 ID、依赖、预定文件、顺序步骤、可执行命令、验收、环境、阻塞规则。未创建的测试不算已运行。

### P0-01 · 冻结基线、离线可重复验证与版本证据（0.2.1 / P0）

依赖：无。环境：`cloud_or_windows`。

文件：`Tests/preflight.py`、`payload.sha256`、`Docs/Verification.md`、`Docs/QA/`。

- [ ] 记录当前 HEAD、工作树与现有用户改动；运行 python3 Tests/preflight.py
- [ ] 保存脱敏结果；逐项确认 FBX、贴图、图标、路径及 10 项哈希
- [ ] 在临时副本修改任一受校验字节，确认失败且原文件不变
- [ ] 新增或整理只读 QA 记录模板，区分基线与候选
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 原版预检退出 0
- 故意损坏副本退出非零
- 不改生产素材且记录 SHA

命令：
- `git status --short`
- `git rev-parse HEAD`
- `python3 Tests/preflight.py`
- `git diff --check`

阻塞：记录缺失依赖；不可声称通过。

### P0-02 · 安全安装、故障恢复与身份校验（0.2.1 / P0）

依赖：P0-01。环境：`windows_temp_profile_and_cloud_unit_tests`。

文件：`Installer/Setup.cs`、`Installer/Launch.cmd`、`0-CheckOnly.cmd`、`1-Install.cmd`、`2-Status.cmd`、`3-RemoveHelper.cmd`、`Tests/InstallerSafety.ps1`、`Docs/Verification.md`。

- [ ] 先写临时目录回归，使用模拟编译产物，禁止触碰实际用户目录
- [ ] 提取纯路径、状态分类和哈希校验逻辑；明确用户数据目录参数仅用于临时测试或显式指定
- [ ] 在 Stage 两段目录写入及恢复路径加入逐次状态记录、校验及原子提交/回滚；每次实际替换前重新检查游戏关闭
- [ ] 按当前真实命令帮助、源文件布局、签名验证执行测试
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 初次、重试、损坏清单、外部文件、编译失败、退出中途、游戏运行、不同版本均有回归
- 重复安装不覆盖旧资产，移除只删除哈希匹配助手 DLL
- 失败输出含阶段和稳定错误码，旧文件及备份不丢失

命令：
- `powershell -NoProfile -File Tests/InstallerSafety.ps1`
- `python3 Tests/preflight.py`

阻塞：无 Windows 时可跑纯逻辑回归，Windows 真实命令标 blocked。

### P0-03 · 真实程序集编译及版本兼容记录（0.2.1 / P0）

依赖：P0-01、P0-02。环境：`windows_real_game_install`。

文件：`Installer/Setup.cs`、`Source/Pavilion.cs`、`Docs/QA/Compatibility.md`、`payload.sha256`。

- [ ] 只读记录 Locate 实际选中的 Managed/Game.dll 的游戏构建号、SHA-256、MVID（读取程序集元数据，不启动游戏）及编译器
- [ ] 从干净候选运行 0-CheckOnly.cmd；保留 CS 错误编号并修复实际失败
- [ ] 仅编译验收：在临时产物被清理前记录候选助手 DLL SHA-256、源提交、编译器和引用的 Game.dll；不运行 install，不启动编辑器，不以旧 receipt 证明新构建
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 真实 Game.dll 编译退出 0
- check-only 不写 Mods/ModsData
- 候选 helper SHA-256 与本次真实 Game.dll 编译结果绑定；Mods/ModsData 不产生新文件
- 不存在陌生签名猜测或静默失败

命令：
- `cmd /c Installer\Launch.cmd check`


阻塞：无实际 Windows 游戏目录或许可，停止该门槛并返回具体缺项。

### P1-01 · 一次性导入、安全模板与持久化（0.3.0 / P0）

依赖：P0-03。环境：`windows_real_game_empty_editor`。

文件：`Source/Pavilion.cs`、`Tests/EditorContract.md`、`Docs/QA/Editor.md`。

- [ ] 先实现并离线验证双重防护：必须同时识别空白独立编辑器工作区和当次明确人工触发才调用 Begin；既有地图、未知工作区、旧触发一律禁止调用导入器
- [ ] 添加三项门槛夹具：既有地图+有效 pending => 0 次导入、0 次资产写；空白测试项目+新触发 => 仅 1 次；后续多次更新或陈旧 receipt => 0 次额外导入。先通过后才允许部署并启动助手
- [ ] 在实际程序集确认 AssetImportPanel.ImportAssets 的完整可接受签名、模板引用独立性与保存 API；未知签名失败关闭
- [ ] 测试同名、关闭编辑器、缺模板、共享组件、失败重试；保留原版模板快照及原资产
- [ ] 防护及同一候选的真实程序集复检通过后，才在用户授权的隔离测试配置中 install；空白编辑器内运行 STAGED→WAIT_EDITOR→IMPORTING→CONFIGURING→SAVED→BUILT，记录资源路径（仅本地）和 receipt 校验
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 现有/未知项目零写入；空白新触发一次导入、重复触发不得重入；未通过此门槛禁止安装启动助手
- 只产生1个目标预制件
- 不修改 donor 或未知同名对象
- 同名/部分导入可诊断且不自动覆盖
- 重启后本地预制件可读

命令（前两项仅在防护写入并通过夹具后运行）：
- `cmd /c Installer\Launch.cmd check`
- `cmd /c Installer\Launch.cmd install`
- `cmd /c Installer\Launch.cmd status`

阻塞：导入失败保留证据及部分文件，停止，未经确认不删除。

### P1-02 · 地块、道路、游客、唯一性和存档实测（0.3.0 / P0）

依赖：P1-01。环境：`windows_disposable_city`。

文件：`Source/Pavilion.cs`、`Docs/QA/Gameplay.md`、`Docs/Verification.md`。

- [ ] 建立原版景点阳性对照，再在同一配置独立测试城市放置新资产
- [ ] 测 8×8、+Z、地坪、菜单三语言、成本及维护字段、限建1座、道路有效性；观察四段人行道连接
- [ ] 运转模拟并记录实际访客进入/离开与目的地证据，对照原版；若对照也无客流标 inconclusive
- [ ] 另存、重启；游戏关闭后使用 3-RemoveHelper.cmd；验证同一资产仍加载及测试存档无引用丢失
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- PLACED 只算道路回读，不代替访客测试
- 至少一次现场访客证据或明确未通过/不可判定
- 原版模板不变，第二座受限
- 助手移除并重载仍可用

命令：
- `cmd /c Installer\Launch.cmd status`
- `cmd /c Installer\Launch.cmd remove`

阻塞：只有真实可复现证据才改兼容代码，保留测试存档。

### P2-01 · 材质、LOD、碰撞与景观优化（0.4.0 / P1）

依赖：P1-02。环境：`blender_and_windows_editor`。

文件：`Art/DFY_BlueWhalePavilion/`、`Menu/`、`Docs/QA/Visual.md`、`Tests/preflight.py`、`payload.sha256`。

- [ ] 保留 v0.2.0 原始 FBX/材质及候选源工程，确认可编辑源与该版本匹配；不使用早期方案替换
- [ ] 按相同镜头对比用户此前指出的面部相似度、发束质感（近景及中景）、馆名、发光、地面和 LOD 切换；以实际导入结果确定贴图通道、碰撞与透明材质
- [ ] 优先处理已证实的跳变、闪烁、破面；中性法线不冒充烘焙细节，按收益决定升级
- [ ] 记录同测试城与镜头下帧耗时、模型/贴图指标，重跑离线及实机关键门槛
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 原形象不退化且占地不改变
- LOD0≤60000、LOD1≤18000、LOD2≤500 三角面（超预算须论证）
- 5张2048 RGBA 图集与512图标完整
- 离线预检通过且游戏画面无明显回归

命令：
- `python3 Tests/preflight.py`
- `git diff --check`

阻塞：缺匹配 Blender 母版或实机时保留现有资源，记录缺项。

### P2-02 · 原生景观、夜间效果及旅游属性平衡（0.4.0 / P1）

依赖：P1-02。环境：`windows_disposable_city`。

文件：`Source/Pavilion.cs`、`Docs/QA/Gameplay.md`、`Docs/Verification.md`。

- [ ] 保持现有静态场景，先比较真实游客量与原版同类资产、费用、预算、昼夜观感
- [ ] 逐个验证可选原版树木/灯光/喷泉组件，无 DLC 或外部依赖时优先，未支持则保留静态
- [ ] 基于实际游戏模拟逐项调吸引力/费用/休闲效率并复测，不承诺固定游客量
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 无其他资产依赖缺失
- 至少原地标可正常使用；可选效果失败不阻断核心
- 参数改动有对照及理由

命令：
- `python3 Tests/preflight.py`

阻塞：无法证明收益时不改变基线。

### P3-01 · 版本同步、交付包、升级回滚和发布候选（1.0.0-rc.1 / P1）

依赖：P2-01、P2-02。环境：`cloud_and_windows`。

文件：`README.md`、`Source/Pavilion.cs`、`Installer/Setup.cs`、`payload.sha256`、`Docs/Verification.md`、`CHANGELOG.md`、`Docs/QA/Release.md`。

- [ ] 明确版本与兼容矩阵、统一程序集版本/安装标记/文档；旧 receipt 不得冒充新版本成功
- [ ] 生成全新临时包，不含游戏 DLL 或私有数据；重建 payload.sha256 并逐一校验，保存完整候选 ZIP SHA256
- [ ] 旧版与新版本地资产并存/升级控制；现有存档副本重载通过后才标候选可用
- [ ] 生成中文更新说明、已知问题、实测矩阵、回退手册；等用户独立批准发布
- [ ] 记录逐项验收证据和实际测试结果；按任务提交。

验收：
- 此前实机门槛有同候选证据
- ZIP 与仓库内容/版本一致，旧资产保护通过
- 不自动发布 Paradox Mods，不自动推其他仓库

命令：
- `python3 Tests/preflight.py`
- `git diff --check`

阻塞：任一功能证据缺失则保持待测试，不能标 1.0 正式。


## 5. 验证与交接契约

执行时创建 `Docs/QA/status.json`；每个任务一条记录（可以用下列结构）。只填实际证据，缺项用 null；状态 todo/in_progress/blocked/passed/failed，不将待实测标 PASS。

```json
{"task_id":"P0-01","candidate_commit":null,"timestamp_utc":null,"environment":null,"game_version":null,"game_mvid":null,"game_sha256":null,"helper_sha256":null,"payload_sha256":null,"evidence_level":"offline","command_or_manual_action":null,"exit_code":null,"observations":[],"status":"todo","blocker":null}
```

工作顺序：确认当前 HEAD → 读取 JSON → 选择所有依赖已 passed 的首个未完成任务 → 建分支 → 先补失败夹具、确认失败 → 最小实现 → 复测 → 提交 → 更新任务报告。在没有证据时停止该任务并给出精确阻塞。下一次从 P0-01 开始。每次输出中文总结（版本、提交、变更文件、命令、实际测试结果、剩余阻塞、下一 ID）。正式发布 Paradox Mods 需用户另行批准。
