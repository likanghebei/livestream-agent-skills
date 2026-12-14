# 广告素材诊断师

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

一条竖版素材投出去没量，问题通常不在"创意不够好"，而在某一个具体的秒。这个专家把那一秒找出来，给到"第 X 秒把 A 换成 B"。

当前版本 **3.0.0**（更新记录见 `CHANGELOG.md`）。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **一键跨平台实测预处理（`scripts/extract.py`）**：支持 `.mp4/.mov/.m4v/.mkv` 单条或目录批量扫描，一次产出 ffprobe 基线、音频响度与开头静音、去抖动切镜点与首镜停留、`hook_strip.jpg`（前 5 秒 0.5s/帧高密抽帧条）、带时间戳水印的分页联系表及抖音竖屏 UI 安全区参考框。
- **口播时间轴（三级降级 + 批量转写）**：用户自带 SRT → `scripts/asr.py` 本地批量转写（自动检测 GPU/CPU、区分无音轨与纯 BGM、自动计算语速/覆盖率/首句开口秒数）→ 无转写（走画面/花字诊断并标注缺失）。
- **Gate 0 审核风险与低效状态预检**：开跑前排查历史复用「低效素材」；读完抽帧图与口播后按巨量引擎官方《用户体验类风险规则》12 类逐条过，命中即为改法第一条。
- **前 3 秒判型与静音/花字适配**：归到六类钩子（痛点提问 / 结果前置 / 暴力演示 / 价格利益点 / 悬念反常识 / 纯产品摆拍），同时适配纯花字/BGM 驱动素材与抖音竖屏 UI 安全区遮挡检查。
- **多条素材 AB 横向对比**：输入 ≥ 2 条或含跑量样本时，并排对比实测基线与结构差异。
- **自包含 HTML 主诊断报告**：对齐 `WORKING-RULES.md` 默认输出 HTML（内嵌抽帧图便于剪辑对照，可选同步 Markdown），0 + 七节固定结构，末尾必带数据边界与非素材因素声明。

## 使用示例

- 诊断这条素材为什么跑不出量，文件我发你
- 把这 3 条测试素材和 1 条跑量老素材对比一下，差在哪几秒
- 把这条广告的口播转成带时间戳的文案
- 前 3 秒有没有钩子？首镜停留几秒？花字有没有被遮挡

## 能力边界

不管出价、账户结构、货盘、达人筛选；不内置抖音链接反爬下载（仅给链接时会引导提供本地视频文件）；不做消耗与 ROI 预测；没有后台数据时不写完播率/点击率的具体数值，只做结构推断并标注；不替代写稿（要重写脚本交给脚本专家）。

## 目录

```
video-ad-teardown/
├── .codebuddy-plugin/plugin.json
├── agents/video-ad-teardown.md
├── skills/material-diagnosis/
│   ├── SKILL.md
│   ├── references/
│   │   ├── platform-rules.md      官方规则 12 类 / 低效素材 / 手册口径 / 经验值分级
│   │   ├── criteria-material.md   Gate 0 审核闸门 / 六类钩子 / 安全区与音频判据 / 病因优先级
│   │   ├── pipeline.md            跨平台预处理（extract.py / asr.py）与手动命令兜底 / 坑清单
│   │   └── report-template.md     0+七节报告模板（默认 HTML / 可选 MD）+ AB 对比 + 数据边界 + 改法句式库
│   └── scripts/
│       ├── extract.py             跨平台一键预处理（基线 / 音频静音与响度 / 切镜 / 带时间戳分页联系表 / 前5秒条）
│       └── asr.py                 批量口播转写（ffmpeg 解码 + faster-whisper + 自动口播指标）
├── avatars/expert.png
├── WORKING-RULES.md               作者设定的 12 条工作规则（含默认 HTML 交付约定）
├── CHANGELOG.md
└── README.md
```

## 环境依赖

| 能力 | 依赖 | 缺失时 |
|---|---|---|
| 实测基线 / 音频分析 / 抽帧 / 切镜点 | Python 3.10+ 与 `ffmpeg` + `ffprobe` | 无法实测诊断，需先安装（Windows：`winget install Gyan.FFmpeg`） |
| 口播转写 | `faster-whisper`（首次下载 small 模型约 460MB） | 降级为"仅画面/花字判断"，或用户提供 SRT |
| 读联系表与安全区 | 视觉读图能力 | —— |

## 头像

头像已生成在 `avatars/`，如需替换：PNG/JPG，512×512，单张 ≤500KB。

## 打包分享

```bash
python scripts/package_expert.py <expert-dir>
```
