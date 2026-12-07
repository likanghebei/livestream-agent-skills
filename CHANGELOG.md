# Changelog

All notable repository-level changes to `livestream-agent-skills` are documented in this file.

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
