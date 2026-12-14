# 直播运营团队 Livestream Operations Team

> [!CAUTION]
> **仅限个人非商业使用原版 · © 2026 李康**
>
> 未经事先书面授权，不得私下修改、二次开发、转载分发、重新打包供他人使用或转售。**商业使用及集成到其他产品或服务均须授权，免费集成也不例外。**
>
> 可按说明安装、配置和试用原版。详见[完整许可](./LICENSE)。
>
> **授权与合作 / Licensing inquiries**
> - 中国大陆（Mainland China） · <likanghebei@Foxmail.com>
> - 海外（International） · <likanghebei@gmail.com>

李康带队的 **九人直播运营团队（1 主管 + 8 专岗）**。团队按真实中大型直播间编制拆分八个完整业务域：李峰负责总盘诊断、GMV 目标拆解、冷启陪跑与场次复盘；李琳负责货盘分层、选品测款、毛利测算与供应链备货；李涛负责千川/ADQ/微信豆/磁力金牛分时预算、计划搭建与止损控盘；李悦负责可上播的单品话术、主播手卡与过款编排；李晨负责开播前全链路点检、中控台本、场中救场与大场筹备；李正负责违规定级、申诉材料与整改 SOP；李航负责短视频口播脚本、爆款拆解、15–25s 信息流短片脚本与发布前体检；李锐负责广告素材诊断、抽帧转写与逐秒改法。

**为什么设 1+8 编制，又兼顾小团队落地？** 直播运营实战中，货盘选品、付费投流、现场场控最容易因为「一个人兼做三件事」而漏项或算错账。本团内部按 8 个专岗把每个环节做深做全；若你的实际直播间只有 2–4 人，主管李康会在最终交付的分工表里**把 8 岗动作合并映射到实际人头**，标清兼岗方案与不可省略的红线动作。

单域问题直派对应成员，不走团队流程；跨域需求按起盘全案、处罚处置、内容素材线、场次复盘（含复盘→下场全案筹备融合路由）四条预设工作流串场，由主管李康按「0 轮打回合规补丁 + 先落盘后有限终检（最多修正 1 次即交付锁定）」一键脚本渲染落盘（显式格式/路径优先，未指定时默认单文件 HTML）。所有结论挂数字、时间戳或规则条目，动作写到直播间真实岗位、时限和验收指标。

覆盖平台：抖音、视频号与微信小店、快手、淘宝直播。版本：v2.7.1（在 v2.7.0 基础上完成全包逻辑去冲突与防外泄加固：1. 主理人 TeamCreate 铁律明确「单域直派」与「熔断/交付锁定」两类例外，消除与编排机制的正面冲突，并补齐「剩余轮次 ≤15 轮」交付锁定触发线；2. 拆分「指定非 HTML 格式」与「指定输出目录 `./output/`」两个独立维度，修正只指定目录被误禁 HTML 的逻辑错误；3. 统一 9 个 Agent 与判据真源指向 `working-rules` Skill，并在 `validate_pack.py` 增加双份工作规则正文一致性自动校验；4. 统一单岗校准字段 `≤2` 项口径与 `evals.json` 断言；5. `render_html_report.py` 防外泄词表补齐 `CANONICAL_NUMBERS`、`delivery_spec`、`TeamCreate`、`SendMessage`、`compliance_patches` 等新增编排词；6. 补齐 `paid-traffic-buyer.md` 单域直调/禁出 HTML 限定与 `README.md` 技能目录登记）。

v2.7.0 修复：8 个成员回传对象统一为 `livestream-master-lead`；`WORKING-RULES.md` 注册为 `working-rules` Skill 并由全部 9 个 Agent 预加载；`evals.json` 与主理人规则同步；轮次上限提升（主理人 150 / 成员 50）；口播教练「默认 HTML」三处补齐显式格式限定；主理人补齐 TeamCreate 铁律段落；展示描述压缩至 50 字。

## 类型

Team 型（专家团，1 主管 + 8 成员，共 9 人）

## 成员

| 名字 | 职业 | Agent ID | 主责域 | 兼岗覆盖（小团队场景） |
|---|---|---|---|---|
| 李康 | 直播运营主管 | `livestream-master-lead` | 判域、分派、串场、轻 JSON 汇编、跨域裁决、交付锁定 | 负责将 8 岗方案映射给 2–4 人精简团队落地 |
| 李峰 | 电商直播操盘手 | `livestream-operator` | 账号诊断、GMV 目标拆解、全域节奏、场次复盘、冷启陪跑 | 无独立选品/投手时牵头总盘平衡与复盘统筹 |
| 李琳 | 选品与供应链策划 | `merchandising-planner` | 货盘分层（A/B/C·D·E/F）、选品测款、价格带与毛利、备货动销 | 兼管商品卡基础卖点提炼与赠品成本核算 |
| 李涛 | 付费投流优化师 | `paid-traffic-buyer` | 千川/ADQ/微信豆/磁力金牛预算、计划搭建、保本 ROI 与止损线 | 兼管投放日报汇总与付费/自然流量结构拆解 |
| 李悦 | 直播话术策划 | `live-script-copywriter` | 单品话术、开场留人、塑品、价格释放、憋单逼单、过款编排 | 兼管新主播 7 天训练计划与违禁词初筛改写 |
| 李晨 | 直播间场控运营 | `live-room-controller` | 开播前点检、中控挂车/改价/弹窗/福袋、实时盯盘救场、排班 | 兼管助播搭话、布景音画自检、下播数据归档 |
| 李正 | 直播违规复盘官 | `live-compliance-reviewer` | 处罚定级、违规定位到秒、申诉决策与写作、整改 SOP、账号关联风控 | 兼管类目资质清单核验与防复发手卡 |
| 李航 | 短视频口播脚本教练 | `oral-script-coach` | 前 3 秒钩子、五槽位结构卡、逐句审稿、排片、体检、15–25s 投流脚本 | 兼管发布件文本层（标题/封面大字/标签）核对 |
| 李锐 | 广告素材跑量诊断 | `video-ad-teardown` | ffprobe 基线、抽帧联系表、带时间戳转写、切点与首镜停留 | 兼管直播切片素材的结构拆解与首镜留存排查 |

团队九人均姓李。只说「小李」时先按典型问法判域，判不出来就问清楚；派单与回传一律用完整姓名或 Agent ID。用户可直接点名，如「让李正看看这条通知」「让李涛算一下千川保本 ROI」。

## 预设工作流

| 工作流 | 触发场景 | 编排 |
|---|---|---|
| A 起盘与操盘全案 | 起号、冷启动、月度目标、按 GMV 排一场 | Wave 1 定数并行：李峰（目标/节奏）＋李琳（货盘/毛利）＋李涛（投流）→ 主管冻结唯一 `CANONICAL_NUMBERS` → Wave 2 只读执行：李悦（话术）＋李晨（场控）→ Wave 3 李正（单轮补丁）＋主管一枪原子落盘锁定 |
| B 处罚与违规处置 | 限流、封禁、扣保证金、申诉 | 李正（定级/定位/申诉）＋李峰（自然恢复）＋李涛（投放止损，按需）→ 主管汇编 |
| C 内容与投放素材线 | 口播稿、15–25s 短片脚本、素材跑不出量 | 写/审稿：李航 → 李锐（有成片时）→ 李正 → 主管汇编；纯成片诊断直派李锐（按需加李正/李涛） |
| D 场次复盘与下场改动 | 播完了、掉量了、下场怎么改；或带复盘数据同时要下场全套筹备 | 纯复盘：李峰（四维归因）＋按卡点并行调专岗 → 主管一枪落盘锁定；显式多清单筹备：Wave 1（李峰+李琳+李涛定数）→ 唯一 `CANONICAL_NUMBERS` 收敛 → Wave 2（李悦+李晨只读执行）→ Wave 3（李正补丁+主管一枪原子落盘锁定并登记收口） |

单域问题不走团队流程，主管直接调对应成员，避免九个人解决一个人的问题。

## 内置技能库

| 技能 | 文件数 | 说明 | 内容 |
|---|---|---|---|
| `skills/livestream-ops` | 27 | 含 `roi_calc.py`、`render_html_report.py` 与 `handoff-protocol.md` | 速查卡、六类目校准、GMV 拆解、高客单核销与线索链路、多专家交接协议、HTML 版面规范、货盘、五维四率诊断、投流、清单、模板、规则（由李峰/李琳/李涛/李晨按专岗共用） |
| `skills/scriptwriting` | 15 | 含语体规范 | 六段骨架、开场钩子、塑品、价格锚定、憋单逼单、过款 ABC、互动、类目词库、高危改写、念稿停连与去 AI 味 |
| `skills/violation-review` | 13 | 含三方核验 | 处罚梯度、违规全景、时间戳定位与三方一致核验、申诉举证、整改 SOP、防复发手卡、账号关联 |
| `skills/script-structure` | 8 | 含 `checkup_metrics.py` | 45–60s 五槽位与四门禁、15–25s S1/S2/S3 信息流骨架与本地推、结构卡、发布前十项体检与 Ask |
| `skills/material-diagnosis` | 7 | 含 `media_probe.py` 与 `asr.py` | 跨平台实测脚本（旋转矩阵/响度/静默/去抖切镜）、诊断管线、12 类官方风险、评分标准、词级 ASR |
| `skills/working-rules` | 1 | 全员预加载真源 | 12 条通用工作规则（默认连续执行、显式格式/路径分别优先、直接答案前置、原子落盘与交付锁定），与根目录 `WORKING-RULES.md` 自动同步校验 |
| `evals/` · `scripts/` · `tests/` | 3 | 工程化质检 | 对齐 `agentskills.io` 的 `evals.json`、包规范校验器 `validate_pack.py`、脚本单元测试 `tests/test_scripts.py` |

全部为本地 Markdown、方法论资产与零依赖 Python 3.8+ 标准库脚本；`media_probe.py` 依赖本地 `ffmpeg/ffprobe`，`asr.py` 需本地 `ffmpeg + faster-whisper`。

## 使用示例

- 帮我诊断这个直播间，出下个月的操盘方案
- 收到违规通知了，帮我判断能不能申诉并写材料
- 让李琳帮我把这 12 个 SKU 按福利/爆款/利润分层并算保本毛利
- 让李涛出下场千川分时预算和止损线
- 让李晨出开播前 30 分钟点检表和中控台本
- 让李锐看看这条素材，为什么跑不出量？

## 目录结构

```
livestream-commerce-master/
├── .codebuddy-plugin/plugin.json
├── settings.json
├── README.md
├── WORKING-RULES.md
├── agents/
│   ├── livestream-master-lead.md    # 李康（主管）
│   ├── livestream-operator.md       # 李峰（操盘手）
│   ├── merchandising-planner.md     # 李琳（选品与供应链）
│   ├── paid-traffic-buyer.md        # 李涛（付费投流）
│   ├── live-script-copywriter.md    # 李悦（直播话术）
│   ├── live-room-controller.md      # 李晨（场控运营）
│   ├── live-compliance-reviewer.md  # 李正（违规复盘）
│   ├── oral-script-coach.md         # 李航（口播脚本）
│   └── video-ad-teardown.md         # 李锐（素材诊断）
├── skills/
│   ├── livestream-ops/
│   ├── scriptwriting/
│   ├── violation-review/
│   ├── script-structure/
│   ├── material-diagnosis/
│   └── working-rules/
├── evals/
│   └── evals.json
├── scripts/
│   └── validate_pack.py
├── tests/
│   └── test_scripts.py
└── avatars/
    ├── team.png
    ├── livestream-master-lead.png
    └── （8 位成员头像）
```

## 安装与校验

默认专家包安装目录：`~/.workbuddy/plugins/marketplaces/my-experts/plugins/livestream-commerce-master/`

注：目录名与 `name`、`agentName` 是唯一标识，不随显示名改动；改了会丢专家。

运行内置规范校验与单元测试（Python 3.8+，零外部依赖）：

```bash
python scripts/validate_pack.py
python -m unittest discover tests -v
```

## 头像

团队头像 `avatars/team.png`，成员头像按 Agent ID 命名。替换要求：PNG/JPG，512×512 px，≤500KB。
