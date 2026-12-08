# 多专家交接协议与轻 JSON 自动汇编规范（唯一真源）

> 核心原则：**Phase 0 锁交付格式/路径（用户显式优先，指定 `.md` 则禁出 `.html`）→ Wave 1 定数岗（操盘+选品+投流）并行产出 → 主管收敛冻结唯一 `CANONICAL_NUMBERS` → Wave 2（话术+场控）只读引用写 `_drafts/` → Wave 3 合规单轮补丁（0 轮打回）→ 主管加 `--auto-sanitize --delivery-lock` 一次原子落盘拿到 `[DELIVERED]` 后立即锁定交付并发收口登记**。

## 一、Phase 0：`FACTS_LOCK` 与 Wave 1 → Wave 2 唯一口径收敛

主管（`livestream-master-lead`）在派单前一次性完成读图与算账（优先 `scripts/roi_calc.py`），建立唯一事实真源并随派单透传全员：

```yaml
FACTS_LOCK:
  delivery_spec:           # 优先级绝对高于默认 HTML！
    format: "<用户显式指定如 md，未指定才填 html>"
    forbid_html: "<若 format=md 则为 true，全程严禁生成任何 .html 文件>"
    output_root: "<用户显式指定目录如 ./output/，未指定则当前目录>"
    final_path: "<最终唯一交付文件路径，如 ./output/复盘与下场方案.md>"
  historical_facts:        # 历史复盘事实（全团只读，下游禁改分母）
    date_scope: "<精确日期/场次>"
    denominator_rules: ["占比保留 1 位小数，付费占比 = 付费观看 ÷ 总观看"]
    verified_metrics: ["<指标名: 数值>"]
  next_session_params:     # 用户显式下场参数（高于历史口径，下场方案以此为主轴）
    start_time_and_duration: "<如 20:00 开播，时长 2 小时>"
    team_headcount: "<如 3 人兼岗：主播 / 中控兼助播 / 店主兼投手>"
    explicit_deliverables: ["D1: <交付项> -> <责任 agent-id>"]
    user_constraints:      ["C1: 完整回应写单文件 Markdown 落在 ./output/", "C2: 不让用户翻后台/直接先给大概消耗区间"]
  CANONICAL_NUMBERS:       # Wave 1（操盘+选品+投流）结束后、派发 Wave 2 前由主管一次性收敛填满并冻结
    gmv_and_traffic: "<目标 GMV / 场观 / 客单 / 分段时间骨架，由 livestream-operator 定稿>"
    sku_and_inventory: "<各 SKU 价格 / 赠品与券口径 / 真实库存批次数，由 merchandising-planner 定稿>"
    budget_and_roi: "<预算总额 / 保本 ROI / 消耗估算三档，由 paid-traffic-buyer 定稿>"
    rejected_or_forbidden: ["<主管明确否决的口径，如：无不存在的套系价 / 不赠实物 / 不发券>"]
  optional_calibration_gaps: ["<仅必要取数项，全团去重合计 ≤3 项放文末；严禁把自造前置压在直接答案前>"]
```

- **定数岗前置 Wave 1 + 同批数字唯一收敛**：操盘（`livestream-operator`）、选品（`merchandising-planner`）、投流（`paid-traffic-buyer`，按需）全部在 **Wave 1** 并行定数；Wave 1 完成后、派发 Wave 2 前，主管将同批核心数字与明确否决项（如不赠实物、无券、无某套系价）一次性裁决收敛为唯一 `CANONICAL_NUMBERS` 透传下游，绝不把互斥版本下发 Wave 2/3。
- **领域定稿权唯一 + 下游只读引用**：Wave 2（`live-script-copywriter`、`live-room-controller`）与 Wave 3（`live-compliance-reviewer`）对 `CANONICAL_NUMBERS` **只读引用，严禁分头另造或修改任何数字、价格、赠品、库存批次数或预算**；合规若发现某表述涉违规，仅在 `compliance_patches` 给安全替换句，不得另造第二套业务数字。
- **直接答案前置、区分必要取数项与自造前置条件**：凡基于现有信息或行业基准能直接回答的问题（如大概消耗区间），必须在首屏/第一段先给「假设前提 + 保守/中性/放量三档区间（标注非承诺）」；严格区分**必要取数项**（真正改变核心测算的字段，单岗 ≤2 项、全团合并 ≤3 项，**只放文末**）与**自造前置条件**（券面额凭证、锁价证据、后台明细导出、主体资质原件等，**严禁列为前置条件阻塞直接答案**；用户要求不翻后台时严禁让用户翻后台）。

## 二、专岗回传规范：写 `_drafts/` + 精简 `HANDOFF_BLOCK` + 口径冻结

1. **实质交付写进 `_drafts/<agent-id>.md`**：完整话术、预算表、货盘表、开播点检表、中控时间轴、带 `- [ ]` 勾选框的盯盘救场触发卡、兼岗排班等一律完整写入 `_drafts/<agent-id>.md`（使用标准 Markdown 标题、表格、`- [ ]` 勾选列表与代码块，供渲染脚本直接拼装），团队模式下严禁专岗各自输出 HTML。
2. **消息回传只发路径 + `HANDOFF_BLOCK`（≤300 字）**：通过 `SendMessage` 回传主管：

```yaml
HANDOFF_BLOCK:
  owner: <agent-id>
  platform: <抖音 | 视频号 | 快手 | 淘宝 | 多平台>
  must_assemble_artifacts:
    - "<_drafts/xxx.md — 模块名（如完整现场执行包含 - [ ] 勾选触发卡）>"
  locked_facts:        # 首轮提交即冻结，后续禁单方面变更
    - "<关键数字/SKU/时间点>"
  key_findings:        # ≤5 条带证据结论
    - "<结论 + 证据>"
  compliance_patches:  # 仅合规专岗填写：可直接原地替换的补丁表（0 轮打回）
    - {from: "<原违规句>", to: "<安全替换句>"}
  data_gaps:
    - "<缺失项>"
```

3. **口径冻结收敛**：专岗首轮提交 `HANDOFF_BLOCK` 后核心口径即冻结，严禁后续反复改数引发连锁返工。

## 三、合规「0 轮打回」补丁模式（防返工失控与连续追加）

- **常规全案（Workflow A / C / D）**：`live-compliance-reviewer` 一次性全量审查全部草稿，直接产出**可直接原地替换的 `compliance_patches`（`from` → `to`）**，高风险无法自动替换的归入「上播前待确认/风险提示」。主管将 `compliance_patches` 写入 `report.json` 的 `replacements` 字段，由渲染脚本原地替换落盘，**不再打回给 Wave 2 专岗返工**。
- **严禁连续追加阻断**：即使极特殊情况触发了定向复核（全流程跨成员返工绝对上限 ≤1 轮），复核只验证既有清单，严禁追加新阻断项拖延落盘。

## 四、主管轻 JSON 一键拼装与交付锁定（防手写分片、旧版残留与截断）

主管汇总时**无需把上万字草稿重抄进 JSON**，只需编写轻量 `report.json`：

```json
{
  "title": "报告标题",
  "eyebrow": "平台 · 场景",
  "status_color": "amber",
  "headline": "一句话核心判断",
  "meta_chips": ["平台", "场次", "编制"],
  "verdict": {"summary": "≤50字总判断", "points": ["①...", "②...", "③..."]},
  "kpis": [{"label": "指标", "value": "数值", "note": "对比基准", "tone": "red"}],
  "boundaries": [],
  "replacements": [{"from": "原违规词", "to": "合规替换句"}],
  "sections": [
    {"id": "sec-1", "nav": "复盘归因", "title": "场次复盘与卡点", "source_md": "_drafts/livestream-operator.md"},
    {"id": "sec-2", "nav": "现场执行包", "title": "现场执行包与盯盘触发卡", "source_md": "_drafts/live-room-controller.md"}
  ],
  "todos": [{"priority": "下场必改", "tone": "red", "action": "...", "roles": ["主播"], "when": "开播前", "detail": "...", "accept": "..."}]
}
```

然后按 `delivery_spec.final_path` **直接加 `--auto-sanitize --delivery-lock` 执行一次原子渲染落盘命令**（`.md` 自动渲染单文件 Markdown，`.html` 渲染单文件 HTML；**禁止先跑普通模式再多轮改稿**）：

```bash
python skills/livestream-ops/scripts/render_html_report.py \
  --input report.json --output <delivery_spec.final_path> \
  --auto-sanitize --delivery-lock [--require-field-pack] [--max-todos N]
```

- **显式格式与路径绝对优先**：用户要求输出 Markdown 并落在 `./output/` 时，`--output` 必须指向 `./output/<文件名>.md`，**全程严禁生成任何 `.html` 文件**。
- **一枪原子落盘 + 改稿结束立即交付锁定**：合规补丁收齐进入汇编，或命中剩余轮次紧张（≤15 轮）、单岗超时/报错 ≥2 次、汇编工具调用 ≥3 轮时，立即触发交付锁定，直接带 `--auto-sanitize --delivery-lock` 一次渲染落盘（自动合并 `_drafts/*.md`、剥离 `HANDOFF_BLOCK`、执行 `replacements`、自动清洗外泄、裁切超限 `todos`、非致命门禁降级为 `[WARN]`，保证 `exit 0` 且最终文件必落地）。严禁手写分片合并后再改数字口径。
- **终检停止条件（硬上限 ≤1 次定向修正）**：仅在极端硬阻断（文件未生成 / 缺用户点名核心交付项）时允许最多 1 次定向修正并重跑覆盖最终路径；**合并/渲染拿到 `[DELIVERED]` 后严禁再改数字口径或开启第 2 轮改稿**。
- **扫描必出 `[DELIVERED]` + 必发交付登记收口摘要**：必须等待脚本返回 `exit 0` 并读取 stdout 完整 `[DELIVERED] path=... format=... leaks=0` 结果行（若因无 Python 等手写交付文件，写完后立刻补跑 `--verify-file <final_path> --auto-sanitize --delivery-lock` 并读取结果；不得只发起扫描不看结果，不得扫描通过后再改文件），拿到 `[DELIVERED]` 后**立即锁定交付并在对话中向用户发出精简交付登记与收口摘要**（登记最终文件路径、格式、校验状态 `leaks=0`、核心判断、关键数字与 `D1..Dn`/`C1..Cn` 逐条核销）并结束。
