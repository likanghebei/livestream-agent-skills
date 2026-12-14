# livestream-agent-skills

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

[![Validate Packs](https://github.com/likanghebei/livestream-agent-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/likanghebei/livestream-agent-skills/actions/workflows/ci.yml)
![Platforms](https://img.shields.io/badge/Platforms-抖音%20%7C%20视频号%20%7C%20快手%20%7C%20淘宝直播-blue)
![Packs](https://img.shields.io/badge/Expert%20Packs-6%20Installable%20%2B%201%20Overview-green)
![Built with Antigravity](https://img.shields.io/badge/Built%20with-Google%20Antigravity%20(Gemini)-4285F4?logo=googlegemini&logoColor=white)
![Assisted by DeepSeek](https://img.shields.io/badge/Assisted%20by-DeepSeek%20Harness-4D6BFE)
![Assisted by WorkBuddy](https://img.shields.io/badge/Assisted%20by-WorkBuddy-07C160)

李康（[likanghebei](https://github.com/likanghebei)）基于 **6 年一线直播电商操盘经验（单日最高操盘 600 万 GMV）** 构建的 **Agent Skill 与专家包集合**，供 WorkBuddy / CodeBuddy 等智能体环境直接安装使用，同时作为 [Grok for Builders](https://grok.com/builders) 申请的公开作品集。

> Production-tested agent skill & expert packs for livestream e-commerce operations, scriptwriting, compliance review, short-video coaching, and ad creative teardown — distilled from 6 years of frontline ops (6M RMB peak daily GMV), plus a sanitized overview of a personal digital-twin workflow.

### 关于作者与设计理念（About & Design Philosophy）

- **一线实战背景**：现就职于上市公司旗下电商服务商（视频号河北家纺产业带服务商），深耕 **家纺、童装母婴、服饰、食品生鲜、图书教育** 等类目，著有《视频号家纺直播方法论》《电商小词典》。
- **覆盖平台与投放**：**抖音（千川）**、**视频号 / 微信小店（腾讯广告 / ADQ）**、**快手（磁力金牛）**、**淘宝直播**。
- **人格层与方法层解耦**：用同一套实战语料拆出两条产线——「数字分身」负责语气与判断口径，「专项专家 / 九人团队」剥离人格、沉淀为可直接落地的诊断树、阈值表、话术骨架与合规红线。
- **工程化与纪律约束**：缺后台读数一律标「待补」不虚构；核心 ROI 测算与话术合规扫描脚本均基于 Python 3.8+ 零外部依赖，并接入全仓 CI 自动校验与隐私防泄露扫描。

**快捷入口**：[📖 完整文档（Wiki）](https://github.com/likanghebei/livestream-agent-skills/wiki) · [🚀 最新版本（v1.3.0）](https://github.com/likanghebei/livestream-agent-skills/releases/tag/v1.3.0) · [🧭 安装指南](https://github.com/likanghebei/livestream-agent-skills/wiki/Installation-Guide) · [🤝 维护与真源规范](./CONTRIBUTING.md)

---

## WorkBuddy 付费版

本项目已有付费版本，可在国产办公软件 WorkBuddy 中使用：[查看 WorkBuddy 付费版](https://www.workbuddy.cn/share/asset?shareCode=0uYxQb1fHiknt3drmZ5CuM&sig=TQJesKjic1XhlU44)。付费版的功能、价格和授权范围以该版本页面及对应的授权条款为准。

---

## 专家包一览（Packs）

| 目录 | 版本 | 类型 | 核心能力 |
|---|---|---|---|
| [livestream-commerce-team](./livestream-commerce-team) | `v2.7.1` | Team（1 主管 + 8 专岗） | 九人直播运营团队（插件 ID：`livestream-commerce-master`）：诊断、货盘、投流、话术、场控、违规复盘、口播脚本、素材诊断；v2.7.1 完成轻 JSON + 0 轮打回 + Delivery Lock 架构重构、`working-rules` 单一真源预加载、8 岗回传修正、Wave 1 口径收敛、防外泄词表扩容与 9 岗 25 条 Eval 全覆盖 |
| [livestream-commerce-operator](./livestream-commerce-operator) | `v3.0.0` | Single Agent | 单人操盘手：账号诊断、货盘排品、投流与 ROI 测算、场次复盘、话术合规扫描 |
| [live-script-copywriter](./live-script-copywriter) | `v2.0.1` | Single Agent | 直播话术策划：开场钩子、塑品、价格释放、过款编排与十类目合规改写 |
| [live-compliance-reviewer](./live-compliance-reviewer) | `v2.0.0` | Single Agent | 直播违规复盘：处罚定级、切片时间戳定位、申诉材料、整改 SOP 与账号关联风控 |
| [oral-script-coach](./oral-script-coach) | `v2.3.0` | Single Agent | 短视频口播教练：结构拆解、前 3 秒钩子、逐秒审稿与发布前十项体检 |
| [video-ad-teardown](./video-ad-teardown) | `v3.0.0` | Single Agent | 广告素材诊断师：抽帧联系表、带时间戳 ASR 转写与逐秒改法 HTML 报告 |
| [my-digital-twin](./my-digital-twin) | `v3.0.0` | Public Overview | 个人数字分身与增量自我蒸馏工作流的公开说明（不含私聊语料与导出工具） |

---

## 仓库结构（Repository Structure）

```text
livestream-agent-skills/
├── .github/workflows/ci.yml        # 自动校验 plugin.json、SKILL.md、Python 脚本与单测
├── live-compliance-reviewer/       # 直播违规复盘官
├── live-script-copywriter/         # 直播话术策划
├── livestream-commerce-operator/   # 电商直播操盘手（含脱敏说明、ROI 与合规扫描脚本）
├── livestream-commerce-team/       # 九人直播运营团队（含 pack 校验器与单元测试）
├── my-digital-twin/                # 个人数字分身公开说明
├── oral-script-coach/              # 短视频口播脚本教练
├── video-ad-teardown/              # 广告素材跑量诊断师（含抽帧与 ASR 脚本）
├── LICENSE                         # 个人非商业使用许可
├── CONTRIBUTING.md                 # 目录规范、真源映射与隐私脱敏红线
├── CHANGELOG.md                    # 仓库级版本变更记录
├── .gitattributes
└── .gitignore
```

每个可安装专家包均遵循统一结构：`.codebuddy-plugin/plugin.json`、`README.md`、`WORKING-RULES.md`、`agents/`、`skills/`。

---

## 快速使用（Quick Start）

1. 克隆本仓库：
   ```bash
   git clone https://github.com/likanghebei/livestream-agent-skills.git
   ```
2. 将需要使用的专家包目录复制到 WorkBuddy / CodeBuddy 的专家插件目录，然后**重启客户端**即可加载使用：
   - **Windows**：`%USERPROFILE%\.workbuddy\plugins\marketplaces\my-experts\plugins\`
   - **macOS / Linux**：`~/.workbuddy/plugins/marketplaces/my-experts/plugins/`
   - 注意：`livestream-commerce-team/` 的插件 ID 为 `livestream-commerce-master`，建议放入插件目录时命名为 `livestream-commerce-master/`，以与 `.codebuddy-plugin/plugin.json` 保持一致。
3. 部分专家包附带零依赖 Python 3.8+ 辅助脚本（如 ROI 测算、合规扫描、视频抽帧与转写），详见各子目录内的 `README.md`。
4. `my-digital-twin/` 仅提供公开说明，不包含私有语料与可执行导出脚本。

### 本地质量校验

```bash
python livestream-commerce-team/scripts/validate_pack.py
python -m unittest discover -s livestream-commerce-team/tests -v
python -m unittest discover -s livestream-commerce-operator/tests -v
```

---

## 脱敏与隐私边界（Excluded Content）

为保护个人隐私与客户数据安全，本仓库**严格不包含**以下内容（详见 [CONTRIBUTING.md](./CONTRIBUTING.md) 与 [SANITIZATION-NOTES.md](./livestream-commerce-operator/SANITIZATION-NOTES.md)）：

- 微信聊天语料、真实对话 few-shot、腾讯文档正文
- 真实客户/达人账号信息、经营账目与后台数据
- 微信号、`wxid`、本机路径与个人凭证
- 本地聊天导出与解析脚本

---

## 致谢（Acknowledgments）

- **Google Antigravity**：协助完成仓库工程化规范、文档升级、GitHub Actions CI 与自动隐私扫描、单元测试补齐及 `v1.0.0` 版本发布。
- **DeepSeek Harness**：对仓库与专家包的构建、检查及优化提供协助与支持。
- **WorkBuddy（Tencent Hunyuan Hy）**：对仓库工程化、文档与脱敏检查提供优化建议，并协助修复安装文档中不存在的脚本引用。
- **OpenAI Codex** 协助优化直播运营团队专家包的决策建议、执行步骤和效果判断标准，完善客户稿脱敏规则，并开展四维评测与版本对比。

## 许可（License）

本仓库采用[个人非商业使用许可](./LICENSE)。仓库中由作者有权许可的全部内容（包括六个可安装专家包和数字分身公开说明）均仅限个人非商业使用。可在本地安装、配置和测试原版，未经书面授权不得私下修改或集成到其他产品中；不得二次分发，也不得将仓库内容或使用其生成的内容用于带货直播、代运营、付费交付等商业活动。商用须事先取得作者的单独书面授权。

本许可不是开源许可证。WorkBuddy 付费版适用其单独的授权条款。
