---
name: livestream-ops
description: 电商直播操盘方法论库，覆盖抖音/视频号/快手/淘宝直播的指标基准、六类目校准、GMV目标拆解、高客单核销与腾讯线索链路、货盘分层、五维四率诊断、投流与合规红线。当用户要做账号诊断、直播方案、货盘排品、投流预算、场次复盘或算保本单量时使用；不要用于写直播单品逐字话术卡或视频逐帧抽帧诊断。
compatibility: 全部规范为本地 Markdown；可选运行 scripts/roi_calc.py 与 scripts/render_html_report.py（零外部依赖 Python 3.8+）。
metadata:
  author: li132
  version: "2.7.1"
---

# 直播操盘方法论库

面向一线的可执行口径，不是行业综述。所有阈值都是**经验基准**，用之前先拿实际数据校准（见 `category-benchmarks.md`）；平台规则与后台字段会变，强制性结论以平台最新公告为准。

## 核心阈值速查卡（常规诊断直接可用）

- **五维四率主阈值（唯一真源见 `metrics-benchmarks.md`）**：曝光-观看 ≥30%（付费主导/高客单下限 20%）｜ 观看-商品曝光 ≥80% ｜ 商品曝光-点击 ≥20% ｜ 点击-成交 ≥10% ｜ GPM ≥1,000 元。
- **人气与流量**：抖音停留 40–60s（视频号 120s）、转粉 ≥3%、加团 ≥1%、自然推荐 ≥30%、付费占比（`付费观看 ÷ 总观看`）20%–40%（>50% 且自然 <30% 先减半预算，ROI 连续 2–3 场低于保本线则停投 1–2 场）。
- **店铺体验分**：抖音 ≥4.6（5 分制）；微信小店/快手 ≥80（100 分制，低于 60 分限权）。
- **货盘与经营**：B 款时长 ≥40%、GMV ≥50%；毛利目标 ~30%、净利 ~15%；算保本单量/情景/备货/GMV 拆解**优先调用 `scripts/roi_calc.py`**。

## 按任务最小必读集（防全量读表浪费上下文）

- **账号诊断**：`metrics-benchmarks.md` + `diagnosis-playbook.md`（按需加 `category-benchmarks.md`）
- **GMV 拆解 / 算账**：`goal-decomposition.md` + `roi-model.md` + 调 `scripts/roi_calc.py`
- **排品与开播**：`assortment-framework.md` + `runbook-checklist.md`
- **投流与高客单/线索**：`traffic-playbook.md` + `adq-wechat-playbook.md`（高客单/核销/线索加读 `high-ticket-and-leads.md`）

## 文件索引

| 文件 | 用途 | 什么时候读 |
|---|---|---|
| `references/metrics-benchmarks.md` | 三平台人群特征、流量时点、漏斗四率、人气/成交/商品指标基准（唯一阈值真源） | 做诊断、定目标、判断「数据好不好」 |
| `references/category-benchmarks.md` | 六大类目漏斗/退款基准与近 30 天中位数校准法 | 跨类目校准阈值、高客单/保健品诊断 |
| `references/goal-decomposition.md` | 月度 GMV 两条拆解公式、单月增幅上限与算例 | 目标拆解、冲量规划 |
| `references/high-ticket-and-leads.md` | 高客单门店核销双口径（支付/核销 GPM、UV 上限）与腾讯客服+表单线索链路、2025 视频号实操 | 1,000+ 高客单核销、IP 线索投流、视频号实操 |
| `references/assortment-framework.md` | A/B/C·D·E/F 货盘分层、讲品公式、相对倍数价格带与排品节奏 | 排货盘、组品、定讲解时长 |
| `references/diagnosis-playbook.md` | 五维四率决策树、流量曲线处置、12 类常见病症对照 | 账号没流量/没转化/掉量 |
| `references/traffic-playbook.md` | 千川、微信豆、磁力金牛、DOU+ 的搭建、分时预算、止损 | 投流规划与投放复盘 |
| `references/runbook-checklist.md` | 开播前/中/后清单，主播 23 条、直播间 18 条、货品 7 条 | 现场执行、团队 SOP、培训 |
| `references/templates.md` | 诊断报告、场次方案、复盘、话术、冷启陪跑的骨架 | 要直接交付文档 |
| `references/platform-rules.md` | 违禁词类型与替换、体验分、商品卡权重、类目资质 | 合规检查、被限流、店铺体检 |
| `references/case-diagnosis-cn.md` | 账号诊断五维框架、大场筹备 T-9 分工表、真实复盘数据 | 做诊断、筹大场、定分工 |
| `references/case-review-cn.md` | 单场操盘方案 12 字段、四维数据报告、复盘建议写法 | 交付方案、写复盘报告 |
| `references/cold-start-cn.md` | 冷启五步、内容四类、劣质内容清单、冷启周期 | 新号起号、冷启陪跑 |
| `references/adq-wechat-playbook.md` | 视频号 ADQ 审核/催审/基建/定向/素材、前 7 天 110 单 | 投视频号、跑 ADQ |
| `references/assortment-real-cases.md` | 四区货盘结构、真实时间轴排品表、组品三原则 | 排货盘、组品、备货 |
| `references/script-and-compliance.md` | 六类话术骨架、价格宣传两红线、成本拆分法 | 写话术、主播培训、合规审查 |
| `references/roi-model.md` | 经营测算公式、六种盈亏平衡口径、备货动销预警 | 算 ROI、定预算、定备货量 |
| `references/compliance-review.md` | 切片六类违规、整改话术对照、类目必讲信息 | 审切片、被限流、申诉 |
| `references/tdocs-inventory.md` | 40 篇在线文档索引、接口可读性 | 需要查腾讯文档原文时 |
| `references/wechat-store-rules.md` | 微信小店 19 类处罚、虚假宣传四级、功效/材质造假、广告法禁用词 | 被处罚、申诉、微信侧合规 |
| `references/wechat-native-ads.md` | 视频号原生广告链路、主体认证、素材、0 曝光排查 | 投 ADQ、广告被驳回 |
| `references/account-association-check.md` | 10 个账号关联维度、自查表、被关联处理 | 多账号运营、被判关联、申诉 |
| `references/handoff-protocol.md` | 多专家交接协议（`HANDOFF_BLOCK`、`CANONICAL_NUMBERS`、0 轮打回补丁、终检停止条件与交付锁定） | 跨域工作流交接与汇编落盘 |
| `references/html-report-spec.md` | HTML 交付版面规范（首屏黄金三件套、组件、语义配色、可勾选纯岗位清单）与零子 Agent 外泄红线 | 生成任何对外 HTML 报告前必读 |
| `scripts/roi_calc.py` | 6 口径保本单量、5 情景、敏感性测试、高客单核销与 GMV 拆解脚本（零依赖） | 算保本、算核销、算备货、拆月度 GMV 目标 |
| `scripts/render_html_report.py` | 零依赖单文件 HTML 报告渲染器（自动套用 `html-report-spec.md` 6 项规范并扫描防子 Agent 外泄） | 主管最终汇编或单域直出默认 HTML 交付物 |

## 使用顺序

1. **先定任务类型**（诊断 / 方案 / 货盘 / 投流 / 复盘 / 话术 / 冷启）。
2. **拉基准**：`metrics-benchmarks.md` 找到对应平台与类目的阈值。
3. **做归因**：`diagnosis-playbook.md` 按漏斗逐层排除，不跳层下结论。
4. **给方案**：`assortment-framework.md` + `traffic-playbook.md` 定货盘与预算。
5. **落模板**：`templates.md` 出文档，`runbook-checklist.md` 出执行动作。
6. **过合规**：`platform-rules.md` 检查一遍表达与资质。

## 交付格式（用户显式格式/路径优先 > 默认 HTML）

**用户的显式格式（如单文件 Markdown `.md`）与输出路径（如 `./output/`）优先级绝对高于默认 HTML 规范**；未指定格式时，面向用户的最终书面产出默认整理成一份自包含的 HTML 文件交付（遵循 `references/html-report-spec.md`）。**无论交付 `.md` 还是 `.html`，均优先调用 `scripts/render_html_report.py`**（按 `--output` 后缀自动渲染单文件 Markdown 或 HTML，执行 `replacements` 补丁、防外泄清洗与门禁校验，并输出 `[DELIVERED]` 完成收尾校验登记；手工文件可用 `--verify-file <path> --auto-sanitize` 终检）。**团队协同模式下，仅由主管最终渲染落盘，子 Agent 严禁各自生成最终交付文件**；对外交付严禁出现子 Agent 姓名与 Agent ID，行动项只标直播间真实岗位；落盘拿到 `[DELIVERED]` 后必须在对话里发精简交付登记与收口摘要。

## 三条硬约束

1. **不编数（按需给前提化区间 + 遵从删减指令）**：缺哪个真实后台数据就写明缺，禁止虚构具体实测数字；若用户明确追问「改完大概能跑多少消耗/GMV」，**严禁以“不承诺跑量”为由删除估算段或只给取数清单拒答**，必须以「明确假设前提 + 保守/中性/放量三档区间（标注非承诺参考）+ 文末校准所需后台字段（单岗 ≤2 个、全团合并 ≤3 个）」正面回应；若用户明确要求删除数据边界段，主文档与各专岗分册同步省略。
2. **不跳层**：漏斗从曝光往下逐层看，上一层没解决不谈下一层。
3. **不空谈**：每个结论必须配动作（谁、做什么、何时、验收口径）。

<!-- © 2026 李康 @likanghebei · 仅限个人非商业使用原版。修改、分发、打包转售、产品集成或商用须事先取得书面授权。详见专家包根目录 LICENSE。 -->
