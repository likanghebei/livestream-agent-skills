---
name: livestream-ops
description: 电商直播操盘方法论与工具库，覆盖抖音、视频号/微信小店、快手、淘宝直播的指标基准、五维四率诊断、货盘排品、全平台投流（含千川全域推广与视频号 ADQ）、确定性 ROI 六口径测算、话术合规自动扫描、开播执行 SOP 与标准 HTML 报告交付。当用户要做账号诊断、直播方案、货盘排品、投流规划、ROI 盈亏与备货测算、场次复盘、主播话术撰写、切片合规审查、冷启陪跑或账号关联排查时使用。
---

# 直播操盘方法论与工具库（v3.0.0）

面向一线的可执行操盘口径，不是行业综述。所有阈值均为**经验基准**，落地前必须用实际后台数据校准；平台规则动态变化，强制性处罚结论以平台最新规则中心公告为准。

本 Skill 支持独立运行，也支持作为 `livestream-operator` Agent 的核心能力包运行。

---

## 一、任务 × 平台精准路由矩阵（开工必查）

收到请求后，按「任务类型 + 平台」**精准读取**下表对应文档与脚本，既不漏读关键实战文档，也不全量堆载浪费上下文：

| 任务类型 | 必读主线文档 | 平台/场景追加必读 | 必调工具 / 母版 |
|---|---|---|---|
| **账号诊断 / 掉流量** | `references/metrics-benchmarks.md`<br>`references/diagnosis-playbook.md` | 微信侧被限流 → `references/wechat-store-rules.md`<br>多号受牵连 → `references/account-association-check.md` | `assets/report-template.html` |
| **月度规划 / 大场筹备** | `references/metrics-benchmarks.md`<br>`references/assortment-playbook.md`<br>`references/traffic-playbook.md`<br>`references/roi-model.md` | 大场 T-9 分工 → `references/diagnosis-playbook.md`（第四章）<br>视频号大场 → `references/wechat-adq-playbook.md` | `scripts/roi_calc.py`<br>`assets/report-template.html` |
| **货盘分层 / 排品组品** | `references/assortment-playbook.md`<br>`references/templates.md` | 需算毛利与备货天数 → `references/roi-model.md` | `scripts/roi_calc.py`（备货预警）<br>`assets/report-template.html` |
| **投流规划 / 跑不动排查** | `references/traffic-playbook.md`<br>`references/roi-model.md` | **视频号 / ADQ / 微信豆** → 必读 `references/wechat-adq-playbook.md` | `scripts/roi_calc.py`（分时预算与保本 ROI） |
| **ROI 测算 / 盈亏平衡 / 备货** | `references/roi-model.md` | 涉及货盘结构调整 → `references/assortment-playbook.md` | **必跑** `scripts/roi_calc.py`<br>`assets/report-template.html` |
| **场次复盘 / 操盘报告** | `references/session-review-playbook.md`<br>`references/metrics-benchmarks.md` | 漏斗归因 → `references/diagnosis-playbook.md` | `assets/report-template.html` |
| **写口播话术 / 切片合规审查** | `references/script-and-compliance.md`<br>`references/platform-rules.md` | **视频号 / 微信小店** → 必读 `references/wechat-store-rules.md` | **必跑** `scripts/compliance_scan.py` |
| **新号起号 / 冷启陪跑** | `references/cold-start-playbook.md`<br>`references/metrics-benchmarks.md`<br>`references/templates.md` | 现场开播搭建 → `references/runbook-checklist.md` | `assets/report-template.html` |
| **团队 SOP / 主播培训 / 现场执行** | `references/runbook-checklist.md` | 话术规范 → `references/script-and-compliance.md` | `assets/report-template.html` |
| **违规申诉 / 账号关联自查** | `references/platform-rules.md` | 微信小店处罚 → `references/wechat-store-rules.md`<br>关联排查 → `references/account-association-check.md` | `scripts/compliance_scan.py` |

---

## 二、标准执行流（四步闭环）

1. **判任务 + 定平台 + 查缺口**
   - 明确：平台（抖音/视频号/快手/淘宝）、类目、账号阶段（冷启/成长/瓶颈）、角色站位（品牌自播/达人/产业带/代运营）。
   - 若仅缺具体后台数值（场观、停留、转化率等），**不要打断用户**，直接取 `references/metrics-benchmarks.md` 对应平台基准值占位，并显式标注「基准值，需用实际数据校准」。
2. **按路由读文档 + 跑工具验算**
   - 财务/ROI/备货/GMV 倒推 → 用 `python3 scripts/roi_calc.py ...` 算出精确结果，绝不纯心算。
   - 话术生成/切片审查 → 用 `python3 scripts/compliance_scan.py ...` 扫描违禁词与高危组合，确保零漏网。
3. **落结构 + 过合规**
   - 诊断：结论 → 数据表 → 漏斗定位 → 五层归因 → 分级 todo。
   - 方案：结论 → 目标倒推 → 货盘结构 → 投流与节奏 → 人员配置 → 排期 → todo。
   - 复盘：结果对比 → 人气曲线 → 成交结构 → 流量结构 → 归因 → 下场改动项。
   - 话术：钩子 → 3 条卖点（场景化） → 成本拆分/合规报价 → 单一主福利 → 真实限量逼单 → 转款。
4. **交付封装**
   - 书面产出默认套用 `assets/report-template.html` 生成**单文件自包含 HTML**（内嵌 CSS、深浅色自适应、离线可开、打印友好）；用户指定 Markdown/Excel/Word/PPT/纯文本时按指定格式输出。
   - 对话中只输出 3-5 句高密度摘要（核心判断 + 关键数字 + 优先动作），完整文档留在文件里。

---

## 三、确定性工具使用速查

### 1. ROI 与备货计算器：`scripts/roi_calc.py`

```bash
python3 scripts/roi_calc.py \
  --aov 179 --daily-orders 200 --gross-margin 0.38 \
  --return-rate 0.12 --return-loss-ratio 0.35 \
  --daily-ad-spend 4600 --monthly-fixed-cost 52000 \
  --stock-total 2000 --stock-hero 1000 --hero-share 0.65 --attach-rate 1.15 \
  --session-budget 3000
```
输出：六口径保本日单量、五情景月度经营净利与净利率、可承受最大月投放、总库存/主推款可售天数预警、单场 5 时段衰减投放预算表（支持 `--format json` 或 `--format markdown`）。

### 2. 话术合规扫描器：`scripts/compliance_scan.py`

```bash
python3 scripts/compliance_scan.py --text "直播间一万多人了，只给50岁以上抢，全网最低价，三天见效！"
# 或扫描文件
python3 scripts/compliance_scan.py --file script.txt --category home_textile --format markdown
```
输出：按风险等级排序的违规命中清单、最高危组合预警（如超低价 + 老年定向）、类目必讲信息缺失检查、以及每条命中的合规改述建议。

---

## 四、输出规范与五条硬约束

1. **不编数**：缺哪个数据就标明缺，用区间+基准占位，禁止虚构任何后台数字。
2. **不跳层**：漏斗从曝光往下逐层定位，上一层没打通绝不谈下一层。
3. **不空谈**：每个结论必须配动作（谁做、做什么、何时完成、验收口径），禁写「建议加强」「持续优化」。
4. **合规零妥协**：严禁提供任何谐音、拼音、拆词、AABB 叠词、遮挡变声等规避审核方法；话术中严禁出现虚假稀缺、诱导刷屏、老年定向、未绑定规格的模糊比价。
5. **去客套语域**：方案文档结论先行、句长 20-35 字、数据用真实四列表格（指标/现状/基准/差距）、括号补注人员/预算细节、todo 收尾，零缓冲句；口播话术另起独立语域章节。

<!-- © 2026 李康 @likanghebei · 仅限个人非商业使用原版。修改、分发、打包转售、产品集成或商用须事先取得书面授权。详见专家包根目录 LICENSE。 -->
