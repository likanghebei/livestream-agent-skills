# 实测预处理与命令清单

优先使用跨平台 Python 脚本（`scripts/extract.py` 与 `scripts/asr.py`），兼容 Windows PowerShell、Git Bash、macOS 与 Linux，不再依赖 `grep -o`、`wc -l` 等 POSIX 命令。底层单条 `ffmpeg/ffprobe` 命令保留在文末作为手工兜底参考。

---

## 0. 工具自检与输入检查

```powershell
# Windows PowerShell / 跨平台通用
python --version
ffmpeg -version
ffprobe -version
```

- 缺失 FFmpeg 时停下并告知安装方式（Windows：`winget install Gyan.FFmpeg`；macOS：`brew install ffmpeg`），不继续空谈。
- 探测 Python 侧 ASR 环境（不要假定默认 Python 里已装 `faster_whisper`）：

```powershell
python -c "import faster_whisper; print('ok')"
```

- **支持的输入格式**：`.mp4`、`.mov`、`.m4v`、`.mkv`（大小写不敏感）。
- **遇到抖音/网页链接时**：本专家包不内置反爬下载器，不要编造页面或视频内容。直接说明需用户先导出/下载为本地 `.mp4/.mov`（或提供已有本地路径）后再执行实测。

---

## 1. 一键实测预处理（首选：`scripts/extract.py`）

单条素材、多条素材或整个目录统一用一条命令处理（零第三方 Python 依赖）：

```powershell
# 单条素材（推荐加 --safe-zone 叠加抖音竖屏 UI 安全区细线参考框）
python skills/material-diagnosis/scripts/extract.py "素材A.mp4" --safe-zone

# 整个目录批量处理（自动扫 .mp4/.mov/.m4v/.mkv，生成 summary_metrics.json）
python skills/material-diagnosis/scripts/extract.py "D:\素材目录" --safe-zone --export-wav
```

**常用参数**：
- `--out <dir>`：自定义输出目录（默认在首个输入所在目录生成 `_analysis/<素材名>/`）。
- `--interval 1.5`：全片抽帧间隔（秒），默认 1.5s。
- `--scene-threshold 0.3`：切镜检测阈值（硬切 0.3；渐变转场可降到 0.2；快剪动作戏可升到 0.4）。
- `--min-shot 0.3`：过滤间隔小于 0.3s 的闪白/特效抖动误切。
- `--safe-zone`：在抽帧图上叠加 2px 细线提示抖音竖屏 UI 遮挡区（顶 10%、右 15%、底 20%）。
- `--export-wav`：额外导出 16k 单声道 `audio.wav`，供人工听审或 ASR 兜底。

**自动产出物**：
1. `metrics.json`（及批量汇总 `summary_metrics.json`）：
   - `baseline`：时长、分辨率、横竖屏方向、帧率、视频/封装码率（Mbps）、音轨数与编码。
   - `audio_analysis`：平均响度（`mean_volume_db`）、峰值响度（`max_volume_db`）、开头连续静音秒数（`initial_silence_sec`）、全片静音区间列表（`silence_segments`）。
   - `cuts`：过滤抖动后的切镜时间点 `pts_times`、`first_shot_dwell_sec`（首镜停留；无切镜时自动等于全片时长）、`cut_count`、`shot_durations_sec`、`avg_shot_sec`、`max_shot_sec`。
   - `extraction`：实际帧数、联系表分页列表与前 5 秒高密条信息。
2. `hook_strip.jpg`：**前 5 秒高密抽帧条**（`fps=2`，每 0.5 秒 1 帧，5×2 布局，左上角带精确时间戳水印），专门用于精准判断黄金 3 秒内是否有动作或画面变化。
3. `sheet.jpg`（超过 25 帧自动分页 `sheet_1.jpg`, `sheet_2.jpg`...）：全片等距联系表，动态计算 `cols × rows`，每格左上角带精确时间戳水印（若系统缺少字体导致 `drawtext` 不可用，脚本自动降级无水印并在 `metrics.json` 中标记 `timestamp_overlay: false`）。

**判读经验**：
- 1080×1920 竖版常见 8–20 Mbps；低于 2 Mbps 且画面明显色块，判制作硬伤。
- `initial_silence_sec > 1.5` 说明开头静音过长；`mean_volume_db < -28` 说明整体声音偏小。
- `has_audio: false` 时，转写与口播判断全部不可做，直接走画面/花字诊断。

---

## 2. 口播时间轴（三级降级）

按顺序尝试，实际使用了哪一级必须在报告基线表「转写来源」列写明：

### 2.1 用户自带字幕（最准，优先）

要 SRT 或"每行带秒数"的纯文本。剪映导出路径：文本 → 智能字幕 → 识别字幕 → 导出 SRT。

### 2.2 本地 ASR（`scripts/asr.py`）

```powershell
# 单条（向后兼容旧用法）
python skills/material-diagnosis/scripts/asr.py "素材A.mp4" "_analysis/素材A/transcript.json" --model small

# 目录批量转写（只加载一次模型，自动检测 GPU/CPU）
python skills/material-diagnosis/scripts/asr.py "D:\素材目录" --out-dir "D:\素材目录\_analysis\transcripts" --model small --device auto
```

**脚本增强特性**：
- 自动先用 `ffprobe` 区分「无音轨 (`no_audio_stream`)」与「有音轨但纯 BGM 无人声 (`no_speech_detected`)」。
- 自动计算并落盘：`char_count`、`effective_char_count`（去标点有效字数）、`speech_duration_sec`（合并重叠后的有效口播秒数）、`speech_coverage`（口播覆盖率）、`chars_per_sec`（语速）、`first_speech_at_sec`（首句开口秒数）。
- 中文默认启用广告口播 `initial_prompt`，减少繁简混杂与错别字；正文一律 UTF-8 JSON 落盘，不向控制台打印中文。
- 首次运行下载 `small` 模型约 460MB，国内网络可设环境变量 `HF_ENDPOINT=https://hf-mirror.com` 加速。

### 2.3 无转写

只做画面、花字与结构判断，报告里写明「无口播时间轴，口播相关结论未验证」。**不许凭观感编台词。**

---

## 3. 底层手动命令兜底（无 Python 时参考）

仅当无法运行 `extract.py` 时手动执行：

```bash
# 基线
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,bit_rate -of json "$f"

# 抽帧（全片每 1.5 秒 1 帧）
ffmpeg -hide_banner -loglevel error -y -i "$f" -vf "fps=1/1.5,scale=360:-2" -q:v 3 "$OUT/frames/f_%03d.jpg"

# 前 5 秒高密抽帧（每 0.5 秒 1 帧）
ffmpeg -hide_banner -loglevel error -y -t 5 -i "$f" -vf "fps=2,scale=360:-2" -q:v 3 "$OUT/hook_frames/h_%03d.jpg"

# 拼联系表（先数清实际帧数再定 tile 行列，如 18 帧用 5x4，超过 25 帧分批拼）
ffmpeg -hide_banner -loglevel error -y -i "$OUT/frames/f_%03d.jpg" -filter_complex "tile=5x4:margin=8:padding=4" -q:v 3 "$OUT/sheet.jpg"

# 音频响度与静音检测
ffmpeg -hide_banner -i "$f" -vn -af "volumedetect,silencedetect=noise=-35dB:d=0.6" -f null -

# 音频导出兜底
ffmpeg -hide_banner -loglevel error -y -i "$f" -vn -ac 1 -ar 16000 -c:a pcm_s16le "$OUT/audio.wav"
```

---

## 4. 坑清单

| 坑 | 现象 | 处理 |
|---|---|---|
| 帧数与 tile 不匹配 | 空白格或后半段静默丢帧 | 用 `extract.py` 动态计算行列并按 25 格自动分页 |
| 1.5s 抽帧看前 3 秒太粗 | 漏判 0–2.5s 内的关键动作 | 必看 `hook_strip.jpg`（0.5s/帧）再下前 3 秒结论 |
| 联系表无时间戳靠心算 | 格数换算秒数偏差（尤其第 1 格） | `extract.py` 自动烧录左上角时间戳水印 |
| 闪白/特效误触发切镜 | 把 0.1s 闪烁当成首镜结束 | `extract.py` 默认过滤 `<0.3s` 的抖动误切 |
| 把视频路径直接给 Whisper | 内置解码器抛 Traceback | 统一 ffmpeg 解码为 16k 单声道 f32le 喂入 numpy |
| 从 stdout 读中文 | Windows cp936 乱码 | 一律 UTF-8 JSON 落盘后再读文件 |
| 路径含中文或空格 | 找不到文件或参数截断 | 脚本全程用列表传 `subprocess`，手动命令全程加引号 |
| 无切镜输出当报错 | 以为场景检测坏了 | 无输出＝全片一镜，首镜停留＝全片时长 |
| 只扫 `.mp4` 漏掉 `.mov` | 剪映/手机导出素材被跳过 | 统一扫 `.mp4/.mov/.m4v/.mkv` |
