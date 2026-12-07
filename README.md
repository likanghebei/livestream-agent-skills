# livestream-agent-skills

李康（[likanghebei](https://github.com/likanghebei)）做的直播电商 Agent Skill 与专家包，供 WorkBuddy / CodeBuddy 等智能体环境使用，也作为 [Grok for Builders](https://grok.com/builders) 申请的公开作品集。

Agent skill packs for livestream e-commerce operations, scriptwriting, compliance review, short-video coaching, plus a high-level note on a personal digital-twin workflow.

覆盖平台：抖音、视频号 / 微信小店、快手、淘宝直播。

## Packs

| 目录 | 版本 | 说明 |
|---|---|---|
| [livestream-commerce-team](./livestream-commerce-team) | v2.0.0 | 九人直播运营团队（1 主管 + 8 专岗）：诊断、货盘、投流、话术、场控、违规复盘、口播脚本、素材诊断 |
| [livestream-commerce-operator](./livestream-commerce-operator) | v3.0.0 | 单人操盘手：账号诊断、货盘排品、投流与 ROI、场次复盘、话术合规扫描 |
| [live-script-copywriter](./live-script-copywriter) | v2.0.1 | 直播话术：开场、塑品、价格释放、过款编排与合规改写 |
| [live-compliance-reviewer](./live-compliance-reviewer) | — | 违规定级、申诉材料、整改 SOP 与账号关联风控 |
| [oral-script-coach](./oral-script-coach) | v2.3.0 | 短视频口播：结构拆解、开头钩子、逐秒审稿与发布前体检 |
| [video-ad-teardown](./video-ad-teardown) | v3.0.0 | 广告素材拆解：抽帧转写与逐秒改法 |
| [my-digital-twin](./my-digital-twin) | v3.0.0 | 个人数字分身的公开说明（不含私聊语料与导出工具） |

## 使用

每个子目录都是可安装的专家包（含 `README.md`、`skills/`、`.codebuddy-plugin/plugin.json`）。把对应目录放到 WorkBuddy / CodeBuddy 的专家插件目录即可。数字分身目录只有公开说明，完整包请在本地安装。

## 未纳入本仓库的内容

- 微信聊天语料、真实对话 few-shot、腾讯文档正文
- 微信号、wxid、本机路径和个人凭证
- 本地聊天导出与解析脚本

## License

作者尚未为该仓库指定开源许可证。使用或二次分发前请先联系仓库所有者。
