# Changelog

All notable repository-level changes to `livestream-agent-skills` are documented in this file.

## [v1.3.0] - 2026-12-08

### Pack Updates

- **`livestream-commerce-team` (`v2.4.2` → `v2.7.1` / plugin ID: `livestream-commerce-master`)**：
  - **架构级去冲突重构（轻 JSON + 0 轮打回 + Delivery Lock）**：
    - `skills/livestream-ops/scripts/render_html_report.py` 升级为「轻 JSON + `source_md` 自动拼装 `_drafts/*.md` + `replacements` 原地合规补丁替换 + `--auto-sanitize` 自动脱敏 + `--delivery-lock` 原子落盘 + `[DELIVERED]` 校验」；同步支持 `.md`/`.html` 自动渲染与 `--verify-file` 独立终检。
    - 常规全案升级为合规「0 轮打回」一次性清仓审查与原地补丁模式，消除多岗返工死循环；明确跨成员 0 轮打回、主管终检最多修正 1 次即触发交付锁定（含「剩余轮次 ≤15 轮」保底触发条件）。
    - 定数岗（操盘 + 选品 + 投流）全部前置 Wave 1 并行收敛，由主管冻结唯一 `CANONICAL_NUMBERS`（含明确否决项），Wave 2/3 只读引用。
  - **运行时引用链与单一真源修复**：
    - 修正 `agents/` 下 8 个成员规范中的错误回传对象（`team-lead` → `livestream-master-lead`）。
    - 新增 `skills/working-rules/SKILL.md` 并注册进 `.codebuddy-plugin/plugin.json` 与全部 9 个 Agent frontmatter，确保工作规则在运行时真正进入上下文；`scripts/validate_pack.py` 新增根目录 `WORKING-RULES.md` 与 `skills/working-rules/SKILL.md` 12 条正文及版本号一致性自动校验。
    - 轮次上限扩容：主理人 `maxTurns` 80 → 150，8 位成员 20/35 → 50；主理人补齐 TeamCreate 铁律（4 条正则 + 5 条红线及单域直派/熔断例外）。
  - **指令遵从、防外泄扩容与业务红线加固**：
    - 拆分「显式指定非 HTML 格式」与「显式指定输出目录」两个独立维度，避免仅指定目录时误禁 HTML；统一单岗必要校准字段 ≤2 项、全团合并 ≤3 项放文末（严禁多字段打包计项）。
    - `render_html_report.py` 防外泄词表与 `--auto-sanitize` 增补 `CANONICAL_NUMBERS`、`delivery_spec`、`compliance_patches`、`TeamCreate`、`SendMessage` 等内部编排词拦截。
    - 业务红线显式化：话术岗写入「真实可售库存 ÷ 本场轮次」放量公式；合规岗明确全量拒绝拼音/拆词/AABB 等规避手法；`plugin.json` 中文展示描述 `displayDescription.zh` 精简至 50 字。
  - **全量验证与四维质检基线**：
    - `scripts/validate_pack.py` 与 11 项脚本单元测试（`tests/test_scripts.py`）全部通过；25 条端到端模型评测（覆盖全部 9 个 Agent 角色）25/25 通过；真实 3 波次 Workflow D 端到端磁盘 L1 核验 9/9 通过；Obsidian 四维质检综合得分 81.9 / 100（TRACE 4.1 / 5.0）。

## [v1.2.0] - 2026-12-07

### Pack Updates

- **`livestream-commerce-team` (`v2.1.0` → `v2.4.2` / plugin ID: `livestream-commerce-master`)**：
  - **新增零依赖单文件 HTML 报告渲染器（`skills/livestream-ops/scripts/render_html_report.py`）**：支持从结构化 JSON 一键渲染自包含 HTML 报告（无外链 CDN、支持打印与移动端自适应），内置中英文子 Agent 与内部编排词（`_drafts/`、`HANDOFF_BLOCK`、`FACTS_LOCK`、`must_assemble_artifacts` 等）防外泄拦截，新增 `--require-field-pack` 现场合规三项硬校验与 `--max-todos` 行动项上限门禁，支持 `"boundaries": []` 按需隐藏数据边界框。
  - **现场执行包强制全量汇编与编排升级**：升级主管规范（`livestream-master-lead.md`）与多专家交接协议（`handoff-protocol.md`），引入 `must_assemble_artifacts` 字段、3 波次融合并行路由（复盘→下场全案筹备）及主管五关终检；成员回传的开播点检表、中控台本与带勾选框触发卡必须完整写入最终交付物，确保「掉量救场只动预设动作」「库存按真实可售分批播报」「每 15 分钟盯盘阈值与救场动作成对」100% 落地。
  - **指令优先级与跨阶段口径锁死**：更新 `WORKING-RULES.md` 与全部 9 个 Agent 规范，明确用户显式格式/删减/下场执行参数/量级估算指令高于默认模板与历史数据口径（支持分册与主文档同步删除数据边界段、提供三档假设区间回应跑量估算），并强化 `D1..Dn` 交付物与 `C1..Cn` 硬约束逐条核销。
  - **确定性脚本修复与工程化质检增强**：
    - `skills/script-structure/scripts/checkup_metrics.py`：修复动作标注（`[互动]`/`【价格】`）误计入口播字数问题，新增单句超 1 个逗号（`over_1_comma`）检测与无主语句人工复核提示。
    - `skills/livestream-ops/scripts/roi_calc.py`：修复核销模式 `return_loss` 参数透传，细化转化率月增幅 1.5–1.8x 高难度预警。
    - `scripts/validate_pack.py`、`evals/evals.json`、`tests/test_scripts.py`：升级跨层不变量自动校验，增补 Workflow B / 删边界段 / 跑量区间 3 条 Eval 用例，并扩充 `render_html_report.py` 等核心脚本单元测试。

## [v1.1.0] - 2026-12-07

### Pack Updates

- **`livestream-commerce-team` (`v2.0.0` → `v2.1.0` / plugin ID: `livestream-commerce-master`)**：
  - **新增统一 HTML 版面与纯岗位交付规范**：沉淀 `skills/livestream-ops/references/html-report-spec.md`，固化「首屏黄金三件套（顶部粘性目录条与打印按钮、结论式标题与拆点卡、4 格核心 KPI 墙、独立数据边界框）」「编号章节头与去竖线语义高亮表」「红删绿替合规改写卡」「可勾选的纯岗位行动卡片」及 6 项视觉自检门禁。
  - **零子 Agent 外泄与纯岗位口径**：对外交付（标题、正文、行动清单、页脚）严禁出现任何子 Agent 姓名、内部 ID 或中间文件路径；行动项统一改为直播间真实岗位标签（`主播`、`助播`、`中控/场控`、`运营/货盘`、`投手`、`合规`、`店主`，精简团队提供岗位兼岗映射）。
  - **全团队规则与门禁同步**：更新主管规范（`livestream-master-lead.md`）、全部 8 个专岗 Agent、交接与四关终检协议（`handoff-protocol.md`）、`WORKING-RULES.md` 及 5 个 Skill 的 `SKILL.md` 版本号与索引。
  - **回归校验增强**：在 `scripts/validate_pack.py` 中新增「子 Agent 外泄规则回流」自动化检查。

## [v1.0.0] - 2026-12-07

首次公开作品集与工程化里程碑发布，包含 6 个可安装直播电商专家包及 1 份个人数字分身公开说明：

### Included Packs

- `livestream-commerce-team` (`v2.0.0` / plugin ID: `livestream-commerce-master`): 九人直播运营团队（1 主管 + 8 专岗）
- `livestream-commerce-operator` (`v3.0.0`): 单人电商直播操盘手（含 ROI 测算与话术合规扫描脚本）
- `live-script-copywriter` (`v2.0.1`): 直播话术策划
- `live-compliance-reviewer` (`v2.0.0`): 直播违规复盘官
- `oral-script-coach` (`v2.3.0`): 短视频口播脚本教练
- `video-ad-teardown` (`v3.0.0`): 广告素材跑量诊断师
- `my-digital-twin` (`v3.0.0`): 个人数字分身公开说明（脱敏版）

### Repository & Engineering

- 统一全仓 Windows 与 macOS/Linux 专家插件安装路径，修正混合斜杠与不存在的脚本引用
- 新增 `.gitignore`、`.gitattributes`（统一 LF 换行符）与 `CONTRIBUTING.md`（含单包与团队包真源映射表）
- 新增 GitHub Actions CI（`.github/workflows/ci.yml`）：覆盖全仓 6 包 `plugin.json` / `SKILL.md` Frontmatter / 内部相对链接校验、自动隐私脱敏扫描、Python 语法检查与单元测试
- 为 `livestream-commerce-operator` 的 `compliance_scan.py` 补齐零依赖单元测试
