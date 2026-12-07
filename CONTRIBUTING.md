# Contributing & Maintenance Guide

欢迎反馈问题或提交改进建议。本仓库遵循以下目录规范与隐私红线：

## 专家包目录规范

每个公开专家包应包含：

- `.codebuddy-plugin/plugin.json`：合法 JSON，包含 `name`、`version`、`description`、`author`、`agents`、`skills` 等字段
- `README.md`：中文/双语说明、适用场景、目录结构与使用示例
- `WORKING-RULES.md`：工作流与交付边界约束
- `agents/`：智能体角色定义
- `skills/<skill-name>/SKILL.md`：包含规范 YAML frontmatter（`name`、`description`）及对应 `references/`、`scripts/`

## 脱敏与隐私红线（必须遵守）

提交前请确认**不包含**以下内容：

- 真实微信聊天语料、真实对话 few-shot、腾讯文档正文
- 真实客户/达人账号名、店铺名、真实经营账目与后台数据
- 微信号、`wxid`、邮箱密钥、API Token 或本机绝对路径（如 `C:\Users\...`、`D:\...`）

## 本地校验

提交前建议在仓库根目录执行校验与测试（需要 Python 3.8+）：

```bash
python livestream-commerce-team/scripts/validate_pack.py
python -m unittest discover -s livestream-commerce-team/tests -v
```

每次 Push 或 Pull Request 也会自动触发 GitHub Actions CI 进行全仓元数据、Frontmatter 与脚本校验。
