# Contributing & Maintenance Guide

以下修改和提交指南仅供作者及已取得相应书面授权的维护者使用，详见[许可](./LICENSE)。

欢迎反馈问题或提交改进建议。本仓库遵循以下目录规范、内容真源约定与隐私红线：

## 专家包目录规范

每个公开专家包应包含：

- `.codebuddy-plugin/plugin.json`：合法 JSON，包含 `name`、`version`、`description`、`author`、`agents`、`skills` 等字段
- `README.md`：中文/双语说明、适用场景、目录结构与可执行安装路径
- `WORKING-RULES.md`：工作流与交付边界约束
- `agents/`：智能体角色定义
- `skills/<skill-name>/SKILL.md`：包含规范 YAML frontmatter（`name`、`description`）及对应 `references/`、`scripts/`

## 单包与团队包内容真源映射（Source of Truth）

仓库内包含 1 个九人团队包（`livestream-commerce-team/`）与 5 个可独立安装的单专家包。由于团队包面向「多岗协作 + 交接协议」，单包面向「单专家独立开箱即用」，两边共享核心方法论但允许在协同协议、脚本与版本节奏上存在差异。

维护时请遵循以下主源与同步约定：

| 业务域 / Skill | 团队包路径（多岗协同版） | 单专家包路径（独立版） | 维护约定 |
|---|---|---|---|
| 直播操盘 `livestream-ops` | `livestream-commerce-team/skills/livestream-ops` | `livestream-commerce-operator/skills/livestream-ops` | 通用方法论与平台规则变更双向核对；`handoff-protocol.md` 仅归团队包，`compliance_scan.py` 与 HTML 交付母版以单包 v3 为主 |
| 直播话术 `scriptwriting` | `livestream-commerce-team/skills/scriptwriting` | `live-script-copywriter/skills/scriptwriting` | 通用词库、开场/塑品/逼单框架保持同步；团队包额外保留多岗语体衔接要求 |
| 违规复盘 `violation-review` | `livestream-commerce-team/skills/violation-review` | `live-compliance-reviewer/skills/violation-review` | 处罚梯度、违规分类、申诉与整改 SOP 同步更新 |
| 短视频口播 `script-structure` | `livestream-commerce-team/skills/script-structure` | `oral-script-coach/skills/script-structure` | 五槽位与十项体检基准同步；团队包额外包含信息流短片骨架与 `checkup_metrics.py` |
| 广告素材诊断 `material-diagnosis` | `livestream-commerce-team/skills/material-diagnosis` | `video-ad-teardown/skills/material-diagnosis` | 评分标准与平台红线同步；脚本按各自包内 README 说明独立维护 |

> 修改上述共享领域的**平台规则、违规红线或通用指标口径**时，请同步检查对应另一侧是否需要跟进，并在 commit message 或 `CHANGELOG.md` 中标明。

## 脱敏与隐私红线（必须遵守）

提交前请确认**不包含**以下内容：

- 真实微信聊天语料、真实对话 few-shot、腾讯文档正文
- 真实客户/达人账号名、店铺名、真实经营账目与后台数据
- 微信号、个人内部标识、邮箱密钥、API Token 或本机绝对路径

CI 会在每次 Push / PR 自动执行隐私关键词扫描，命中即阻断合并。

## 本地校验

提交前建议在仓库根目录执行校验与测试（需要 Python 3.8+）：

```bash
python livestream-commerce-team/scripts/validate_pack.py
python -m unittest discover -s livestream-commerce-team/tests -v
python -m unittest discover -s livestream-commerce-operator/tests -v
```

每次 Push 或 Pull Request 也会自动触发 GitHub Actions CI 进行全仓元数据、Frontmatter、Markdown 相对链接、隐私脱敏扫描与脚本单元测试。
