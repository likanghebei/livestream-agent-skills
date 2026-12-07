# 更新记录

## 3.0.0 — 2026-12-06

**架构与工作流大版本重构（P0）**
- 统一 `plugin.json`、`README.md`、`CHANGELOG.md` 版本号为 `3.0.0`；同步 `agents/video-ad-teardown.md` 的 `profession` 字段为「广告素材诊断师 / Ad Material Diagnostician」。
- 修正 `SKILL.md`「三条铁律」标题与 4 条正文不符的笔误；`README.md` 目录树补齐 `WORKING-RULES.md` 与 `scripts/extract.py`。
- 解决 `WORKING-RULES.md`（默认 HTML 交付）与 `report-template.md`（仅写 `.md`）的格式冲突：主报告统一改为默认自包含 HTML（内嵌抽帧图），可选同步 `.md`，明确为 0 + 七节固定结构。
- 修正「第零步：审核预检」的时序悖论：拆为「开跑前：低效素材与前置信息排查」+「读完抽帧与口播后：Gate 0 12 类审核风险判定（结论顺位第 1）」，并在报告模板与 9 项自查清单中补齐固定落点。
- 对齐输入承诺：脚本与文档全面支持 `.mp4/.mov/.m4v/.mkv`，对抖音链接明确写明降级引导（不虚标自动拉流）。

**工程与流水线升级（P1）**
- 新增跨平台零依赖预处理脚本 `skills/material-diagnosis/scripts/extract.py`：
  - 摆脱 Git Bash / POSIX 命令依赖（`grep -o`、`wc -l` 等），原生兼容 Windows PowerShell / macOS / Linux。
  - 动态计算 `tile` 行列并按每页 25 格自动分页，根治非固定时长视频的空白格与静默丢帧问题。
  - 抽帧左上角自动探测跨平台系统字体并烧录精确 `%{pts:hms}` 时间戳水印（修正单引号内误转义冒号坑，无字体时优雅降级）。
  - 新增 `hook_strip.jpg`（前 5 秒 0.5s/帧高密抽帧条，`-t 5.0` 置于输出端确保 `.mov`/VFR 裁剪精确）。
  - 正确解析手机竖拍 `rotation` 元数据（避免 iPhone 竖拍 `.mov` 误判为横版）；切镜检测移除废弃 `-vsync vfr`、兼容负 `pts_time` 并过滤 `<0.3s` 闪白抖动误切。
  - 新增音频 `volumedetect` / `silencedetect` 实测（平均响度、开头连续静音秒数）；批量模式支持同名防覆盖与单条异常容错，落盘 `metrics.json` 与 `summary_metrics.json`。
- 升级 `skills/material-diagnosis/scripts/asr.py`：
  - 支持多文件/目录批量转写（先探测音轨再延迟加载模型，全无音轨时不白加载 460MB 模型），自动防同名覆盖且向后兼容旧版单文件参数。
  - 自动区分「无音轨」与「纯 BGM 无人声」，单条解码失败优雅降级不中断整批，自动计算并落盘 `speech_duration_sec`、`speech_coverage`、`chars_per_sec`、`first_speech_at_sec`。
  - 默认增加中文广告口播 `initial_prompt` 减少繁简混杂；支持 `--device auto` 自动探测 CUDA/CPU。

**诊断方法论增强（P2）**
- `extract.py --safe-zone` 与 `criteria-material.md` 新增**抖音竖屏 UI 安全区遮挡检查**（底部 20%、右侧 15%、顶部 10%，仅对竖版视频叠加）。
- 补充**纯花字 / 静音驱动素材**判据与**音频开头静音 / 响度过低**实测判据。
- `report-template.md` 新增**多条素材横向对比矩阵（AB 复盘）**与 9 项更新版自查清单。

**打包规范**
- 采用标准 POSIX 正斜杠 `/` 与无空目录条目的跨平台 ZIP 格式，兼容 Linux/macOS/Windows 插件解析器。

---

## 2.0.0 — 2026-11-20

- 引入作者 12 条工作规则 `WORKING-RULES.md`，更新插件包元数据至 `2.0.0`。

---

## 1.1.0 — 2026-11-20

**展示信息**
- 职业（profession.zh）由「广告素材跑量诊断」改为「广告素材诊断师」，与花名一致，卡片标题更直接。
- 英文职业改为 `Ad Material Diagnostician`。

**新增**
- `references/platform-rules.md`：平台规则与口径分级文件（A 级官方口径 12 类风险/低效素材/创意扶持、B 级手册二次转述、C 级行业经验值、D 引用纪律 6 条）。
- 工作流程与判据补充审核预检与低效素材排查。

---

## 1.0.0 — 2026-11-20

首个版本。六类钩子判型、四层实测流水线（ffprobe / 抽帧联系表 / 口播时间轴三级降级 / 切镜点与首镜停留）、病因优先级、六节主诊断文档、数据边界声明。
