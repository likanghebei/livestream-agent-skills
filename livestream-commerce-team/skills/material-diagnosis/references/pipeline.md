# 实测命令清单


## 目录
- 0. 工具自检
- 1. 实测基线
- 2. 抽帧
- 3. 联系表
- 4. 口播时间轴（三级降级）
- 5. 切镜点与首镜停留
- 6. 音频导出（兜底）
- 7. 批量脚本骨架
- 8. 坑清单

本页命令均在本机实测通过（ffmpeg 9.0.2 / Windows + Git Bash）。参数照抄可用，改动前先看"坑"一节。

---

## 0. 工具自检

```bash
ffprobe -version | head -1
command -v ffmpeg ffprobe
```

缺失时的安装建议（Windows）：`winget install Gyan.FFmpeg`，或把 ffmpeg 的 `bin` 目录加入 PATH。

另外确认 Python 侧是否有 ASR：

```bash
python -c "import faster_whisper; print('ok')"
```

---

## 1. 跨平台一键实测（推荐优先调用 `scripts/media_probe.py`）

针对传统单条 Bash/grep 命令在实战中的三个技术盲区（**手机竖屏旋转矩阵把 1080×1920 误判为 1920×1080**、**VBR MP4 缺少 stream.bit_rate**、**Windows PowerShell 无 `grep`**），优先直接运行封装脚本一次性拿全量实测 JSON：

```bash
python skills/material-diagnosis/scripts/media_probe.py "$f" --out-json "$OUT/probe.json" --frames-dir "$OUT"
```

脚本自动完成：
1. **真实有效分辨率与码率**：解析 `side_data_list` Display Matrix 旋转角（90°/270° 自动交换宽高），`stream.bit_rate` 缺失时自动回落 `format.bit_rate`。
2. **切镜与首镜停留**：对 `gt(scene,0.3)` 做 0.25s 去抖（防闪屏字幕虚增切镜数）。
3. **音频静默与响度实测**：运行 `silencedetect=noise=-35dB:d=0.5`（客观检测前 2 秒是否无声）与 `ebur128=peak=true`（输出集成响度 LUFS 与真峰值 dBTP，核对 `≤ −14 LUFS / ≤ −1.5 dBTP`）。
4. **自适应抽帧与联系表**：按实测帧数自动算 `tile` 网格（零空白格）。

若需手工单条命令核验，可用下方分解命令：

```bash
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,bit_rate,side_data_list:stream_tags=rotate -of json "$f"
```

取值映射：`format.duration` → 时长（秒）；视频流 `width × height` 结合 `side_data_list` `rotation` → 真实显示分辨率；`r_frame_rate` → 帧率（如 `30/1` 即 30fps）；`bit_rate` → 码率（bps，除以 1e6 得 Mbps）；音频流存在与否 → 有无音轨。

**判读经验**：1080×1920 竖版常见 8–20 Mbps；低于 2 Mbps 且画面有明显色块，判制作硬伤。无音频流时，转写与口播判断全部不可做。

### 1.1 音频客观指标（静默与响度）

```bash
ffmpeg -hide_banner -i "$f" -af "silencedetect=noise=-35dB:d=0.5" -f null -
ffmpeg -hide_banner -i "$f" -af "ebur128=peak=true" -f null -
```

---

## 2. 抽帧

```bash
mkdir -p "$OUT/frames"
ffmpeg -hide_banner -loglevel error -y -i "$f" \
  -vf "fps=1/1.5,scale=360:-2" -q:v 3 "$OUT/frames/f_%03d.jpg"
ls "$OUT/frames" | wc -l
```

- `fps=1/1.5`：每 1.5 秒一帧。30 秒片得 20 帧（实测）。
- `scale=360:-2`：长边缩到 360 宽，`-2` 保证高度为偶数，避免 ffmpeg 报错。
- **先数帧数再定布局**，不要凭时长猜。

---

## 3. 联系表

```bash
ffmpeg -hide_banner -loglevel error -y -i "$OUT/frames/f_%03d.jpg" \
  -filter_complex "tile=5x4:margin=8:padding=4" -q:v 3 "$OUT/sheet.jpg"
```

帧数与布局对应关系：

| 帧数 | 布局 |
|---|---|
| 16 | 4×4 |
| 20 | 5×4（实测 30 秒片正好 20 帧） |
| 24–25 | 5×5 |
| 30 | 6×5 |

**坑**：帧数与 tile 不匹配时会静默产出空白格或丢帧，不报错。拼完必须读图确认格子数量与内容。

---

## 4. 口播时间轴（三级降级）

### 4.1 用户自带字幕（最准，优先）

要 SRT，或用"每行带秒数"的纯文本。剪映导出路径：文本 → 智能字幕 → 识别字幕 → 导出 SRT。

### 4.2 本地 ASR

```bash
python skills/material-diagnosis/scripts/asr.py "$f" "$OUT/transcript.json" --model small --word-timestamps
# 长回放（>5 分钟）或需高准确率时建议改用 --model medium；有品牌/专有名词可加 --hotwords "品牌词,品名"
```

脚本内部：ffmpeg 解码成 16k 单声道 f32le → `np.frombuffer` → `WhisperModel`（带简体引导 `initial_prompt` 与 `vad_filter=True`）→ `json.dump(ensure_ascii=False)` 落盘。只打印条数，正文从文件读。

首次运行会下载模型（small 约 460MB，medium 约 1.5GB，`HF_ENDPOINT=https://hf-mirror.com` 可加速）。**切勿把几百 MB 的大 mp4 直接丢进云端转写接口**（极易超时）；若本机无 `faster-whisper`，可先用第 6 节导出小体积单声道音频再转交人工或可用转写工具。

### 4.4 素材-逐字稿-通知单三方核对（有外部文本时必做）

当用户同时提供「视频切片」和「已有逐字稿/复盘文字/处罚通知」时，开工前先核三件事，任一项不符立即停下报给用户，禁止用不匹配的逐字稿硬套素材写诊断或申诉：
1. **商品一致**：逐字稿所讲品类/商品名与画面实物一致。
2. **场次与时间戳一致**：文件名时间戳、录屏时间条、通知单发生时间对得上。
3. **关键画面证据一致**：逐字稿提及的贴片、白板、外包装文字在抽帧图里真实存在。

### 4.3 无转写

只做画面与结构判断，文档里写"无口播时间轴，口播相关结论未验证"。**不许凭观感编台词。**

---

## 5. 切镜点与首镜停留

```bash
ffmpeg -hide_banner -i "$f" -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 \
  | grep -o "pts_time:[0-9.]*"
```

- 有输出：第一个值＝首镜停留；个数＝切镜数；相邻差值＝单镜时长。
- **无输出**：全片一个镜头，首镜停留＝全片时长（实测：30 秒静态测试片无输出）。
- `scene` 阈值 0.3 适合硬切；渐变转场可降到 0.2，动作戏可升到 0.4。

---

## 6. 音频导出（兜底）

```bash
ffmpeg -hide_banner -loglevel error -y -i "$f" -vn -ac 1 -ar 16000 -c:a pcm_s16le "$OUT/audio.wav"
```

ASR 解码失败时用手工导出的 wav 重试；也有人工听审需求时直接给这个文件。

---

## 7. 批量脚本骨架

```bash
#!/usr/bin/env bash
set -u
ROOT="$1"; OUT="$ROOT/_analysis"
mkdir -p "$OUT" || exit 1
cd "$ROOT" || exit 1
for f in *.mp4; do
  [ -e "$f" ] || continue
  id="${f%.mp4}"; d="$OUT/$id"; mkdir -p "$d/frames"
  ffmpeg -hide_banner -loglevel error -y -i "$f" -vf "fps=1/1.5,scale=360:-2" -q:v 3 "$d/frames/f_%03d.jpg"
  n=$(ls "$d/frames" | wc -l)
  case "$n" in
    16) t="4x4";; 20) t="5x4";; 24|25) t="5x5";; 30) t="6x5";; *) t="5x4";;
  esac
  ffmpeg -hide_banner -loglevel error -y -i "$d/frames/f_%03d.jpg" -filter_complex "tile=$t:margin=8:padding=4" -q:v 3 "$d/sheet.jpg"
  ffmpeg -hide_banner -loglevel error -y -i "$f" -vn -ac 1 -ar 16000 -c:a pcm_s16le "$d/audio.wav"
  echo "== $id done: ${n} frames, tile=$t"
done
```

---

## 8. 坑清单

| 坑 | 现象 | 处理 |
|---|---|---|
| 帧数与 tile 不匹配 | 空白格、静默丢帧 | 先数帧再定布局，拼完读图 |
| 把视频路径直接给模型解码 | 抛 Traceback | 先 ffmpeg 解成 16k 单声道 |
| 从 stdout 读中文 | 变成乱码 | 写 JSON 文件再读 |
| 路径含中文/空格 | 找不到文件 | 全程加引号，`cd "$ROOT" \|\| exit 1` |
| 无切镜输出当报错 | 以为工具坏了 | 无输出＝一个镜头，是有效结论 |
| 只凭观感描述 | 无法复核 | 必须给时间戳或数字 |
| 大 mp4 直传转写或逐字稿张冠李戴 | 超时 900s / 申诉材料事实错误 | 先抽 16k 单声道音频再转写；开工前核对商品、场次时间戳、画面证据三方一致 |
