#!/usr/bin/env python
"""广告素材实测预处理：ffprobe 基线 + 音频响度/静音 + 切镜点 + 带时间戳联系表 + 前5秒高密抽帧条。

用法：
    python extract.py <video_or_dir> [<video2> ...] [--out <dir>]
                      [--interval 1.5] [--scene-threshold 0.3]
                      [--min-shot 0.3] [--safe-zone] [--export-wav]

设计约束：
1. 纯 Python 标准库 + ffmpeg/ffprobe，跨平台支持 Windows PowerShell / Git Bash / macOS / Linux。
2. 支持 .mp4 / .mov / .m4v / .mkv（大小写不敏感），正确处理手机竖拍 rotation 元数据。
3. 参数一律用列表传 subprocess，路径含中文或空格安全；批量同名文件自动防覆盖。
4. 动态计算 tile 行列并按 25 格自动分页，彻底避免帧数与布局不匹配导致的静默丢帧/空白格。
5. 所有结果以 UTF-8 JSON 落盘（metrics.json / summary_metrics.json），stdout 仅输出简洁状态。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv"}
MAX_FRAMES_PER_SHEET = 25
SHEET_COLS = 5


def require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(
            f"找不到 {name}，请先安装 FFmpeg 并将其 bin 目录加入 PATH"
            "（Windows 可运行：winget install Gyan.FFmpeg）"
        )
    return path


def parse_fraction(frac: str | None) -> float | None:
    if not frac or frac in ("0/0", "N/A"):
        return None
    if "/" in frac:
        num, den = frac.split("/", 1)
        try:
            d = float(den)
            return round(float(num) / d, 2) if d != 0 else None
        except ValueError:
            return None
    try:
        return round(float(frac), 2)
    except ValueError:
        return None


def safe_float(val: Any) -> float | None:
    if val is None or val == "N/A":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def extract_rotation(v_stream: dict[str, Any] | None) -> int:
    """读取视频流旋转角度（兼容 tags.rotate 与 side_data_list.rotation）。"""
    if not v_stream:
        return 0
    tags = v_stream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(float(tags["rotate"])) % 360
        except (TypeError, ValueError):
            pass
    for sd in v_stream.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                return int(float(sd["rotation"])) % 360
            except (TypeError, ValueError):
                pass
    return 0


def probe_video(ffprobe: str, video: Path) -> dict[str, Any]:
    cmd = [
        ffprobe,
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(video),
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace")[:400]
        raise RuntimeError(f"ffprobe 失败 ({video.name}): {err}")

    data = json.loads(proc.stdout.decode("utf-8", "replace"))
    fmt = data.get("format", {}) or {}
    streams = data.get("streams", []) or []

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]

    duration = safe_float(fmt.get("duration"))
    fmt_br = safe_float(fmt.get("bit_rate"))
    size_bytes = int(fmt["size"]) if str(fmt.get("size", "")).isdigit() else None

    raw_w = v_stream.get("width") if v_stream else None
    raw_h = v_stream.get("height") if v_stream else None
    rotation = extract_rotation(v_stream)

    # 若手机竖拍带 90/270 度旋转元数据，交换得到实际显示宽高
    if raw_w and raw_h and rotation in (90, 270):
        width, height = raw_h, raw_w
    else:
        width, height = raw_w, raw_h

    orientation = None
    if width and height:
        if height > width:
            orientation = "vertical"
        elif width > height:
            orientation = "horizontal"
        else:
            orientation = "square"

    fps = None
    if v_stream:
        fps = parse_fraction(v_stream.get("avg_frame_rate")) or parse_fraction(
            v_stream.get("r_frame_rate")
        )

    v_br = safe_float(v_stream.get("bit_rate")) if v_stream else None
    a_br = safe_float(a_streams[0].get("bit_rate")) if a_streams else None

    return {
        "file": video.name,
        "path": str(video.resolve()),
        "size_mb": round(size_bytes / (1024 * 1024), 2) if size_bytes is not None else None,
        "duration_sec": round(duration, 2) if duration is not None else None,
        "width": width,
        "height": height,
        "rotation": rotation,
        "resolution": f"{width}x{height}" if width and height else None,
        "orientation": orientation,
        "fps": fps,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "video_bitrate_mbps": round(v_br / 1e6, 2) if v_br is not None else None,
        "format_bitrate_mbps": round(fmt_br / 1e6, 2) if fmt_br is not None else None,
        "has_audio": len(a_streams) > 0,
        "audio_streams": len(a_streams),
        "audio_codec": a_streams[0].get("codec_name") if a_streams else None,
        "audio_bitrate_kbps": round(a_br / 1e3, 1) if a_br is not None else None,
    }


def analyze_audio(ffmpeg: str, video: Path, duration_sec: float | None) -> dict[str, Any]:
    """用 volumedetect 与 silencedetect 实测音量与静音区间。"""
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i", str(video),
        "-vn",
        "-af", "volumedetect,silencedetect=noise=-35dB:d=0.6",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    log = proc.stderr.decode("utf-8", "replace")

    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", log)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", log)

    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", log)]
    ends_raw = re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", log)

    segments: list[dict[str, float]] = []
    for idx, st in enumerate(starts):
        if idx < len(ends_raw):
            en, dur = float(ends_raw[idx][0]), float(ends_raw[idx][1])
            segments.append({"start": round(st, 2), "end": round(en, 2), "duration": round(dur, 2)})
        elif duration_sec is not None and duration_sec > st:
            segments.append(
                {
                    "start": round(st, 2),
                    "end": round(duration_sec, 2),
                    "duration": round(duration_sec - st, 2),
                }
            )

    initial_silence = 0.0
    if segments and segments[0]["start"] <= 0.15:
        initial_silence = segments[0]["duration"]

    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
        "initial_silence_sec": round(initial_silence, 2),
        "silence_segments": segments,
    }


def detect_cuts(
    ffmpeg: str,
    video: Path,
    duration_sec: float | None,
    threshold: float = 0.3,
    min_shot_sec: float = 0.3,
) -> dict[str, Any]:
    """场景切镜点检测，过滤间隔小于 min_shot_sec 的闪白/特效抖动误切。"""
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i", str(video),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    log = proc.stderr.decode("utf-8", "replace")
    raw_pts = [round(float(x), 2) for x in re.findall(r"pts_time:([-\d.]+)", log)]

    filtered: list[float] = []
    last_t = 0.0
    for t in raw_pts:
        if t > 0.0 and (t - last_t >= min_shot_sec):
            filtered.append(t)
            last_t = t

    if not filtered:
        shot_durations = [round(duration_sec, 2)] if duration_sec is not None else []
        first_dwell = round(duration_sec, 2) if duration_sec is not None else None
    else:
        first_dwell = filtered[0]
        points = [0.0] + filtered
        if duration_sec is not None and duration_sec > points[-1]:
            points.append(duration_sec)
        shot_durations = [round(points[i + 1] - points[i], 2) for i in range(len(points) - 1)]

    return {
        "threshold": threshold,
        "min_shot_sec": min_shot_sec,
        "raw_cut_count": len(raw_pts),
        "cut_count": len(filtered),
        "pts_times": filtered,
        "first_shot_dwell_sec": first_dwell,
        "shot_durations_sec": shot_durations,
        "avg_shot_sec": round(sum(shot_durations) / len(shot_durations), 2) if shot_durations else None,
        "max_shot_sec": max(shot_durations) if shot_durations else None,
    }


def build_drawbox_safezone() -> str:
    """抖音竖屏 UI 遮挡参考框（顶部 10%、右侧 15%、底部 20% 细线提示，不遮挡原画）。"""
    return (
        "drawbox=x=0:y=ih*0.80:w=iw:h=2:color=red@0.75:t=fill,"
        "drawbox=x=iw*0.85:y=ih*0.10:w=2:h=ih*0.70:color=red@0.75:t=fill,"
        "drawbox=x=0:y=ih*0.10:w=iw:h=2:color=yellow@0.65:t=fill"
    )


def find_system_font() -> str | None:
    """跨平台探测常见系统等宽/无衬线字体，避免 Windows 无 fontconfig 时 drawtext 失败。"""
    candidates: list[str] = []
    if os.name == "nt":
        win_dir = os.environ.get("WINDIR", r"C:\Windows")
        candidates = [
            os.path.join(win_dir, "Fonts", "consola.ttf"),
            os.path.join(win_dir, "Fonts", "arial.ttf"),
            os.path.join(win_dir, "Fonts", "segoeui.ttf"),
        ]
    elif sys.platform == "darwin":
        candidates = [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for fp in candidates:
        if os.path.isfile(fp):
            return fp
    return None


def build_timestamp_filter() -> str:
    """左上角烧录精确时间戳（单引号内不额外转义冒号，避免 FFmpeg 两级转义报错）。"""
    font = find_system_font()
    font_opt = ""
    if font:
        # 单引号包裹后由 filtergraph 剥离引号，直接传干净路径给 drawtext
        escaped = font.replace("\\", "/").replace("'", r"\'")
        font_opt = f"fontfile='{escaped}':"
    return (
        f"drawtext={font_opt}text='%{{pts:hms}}':"
        "x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=4"
    )


def run_frame_extract(
    ffmpeg: str,
    video: Path,
    out_dir: Path,
    vf_base: str,
    pattern: str,
    max_duration: float | None = None,
    safe_zone: bool = False,
) -> tuple[list[Path], bool]:
    """抽帧并优先叠加时间戳水印；若 drawtext 失败则自动降级无水印。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()

    parts = [vf_base]
    if safe_zone:
        parts.append(build_drawbox_safezone())

    vf_with_ts = ",".join(parts + [build_timestamp_filter()])
    vf_no_ts = ",".join(parts)

    def _exec(vf: str) -> subprocess.CompletedProcess:
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video)]
        # -t 放在 -i 之后作为输出时长限制，确保 .mov 与 VFR 视频裁剪精确
        if max_duration is not None:
            cmd += ["-t", str(max_duration)]
        cmd += ["-vf", vf, "-q:v", "3", str(out_dir / pattern)]
        return subprocess.run(cmd, capture_output=True)

    res = _exec(vf_with_ts)
    ts_enabled = True
    if res.returncode != 0:
        ts_enabled = False
        res = _exec(vf_no_ts)
        if res.returncode != 0:
            err = res.stderr.decode("utf-8", "replace")[:400]
            raise RuntimeError(f"抽帧失败 ({video.name}): {err}")

    frames = sorted(out_dir.glob("*.jpg"))
    return frames, ts_enabled


def compose_sheets(
    ffmpeg: str,
    frames: list[Path],
    out_dir: Path,
    prefix: str = "sheet",
    cols: int = SHEET_COLS,
    max_per_sheet: int = MAX_FRAMES_PER_SHEET,
) -> list[dict[str, Any]]:
    """按实际帧数动态计算 tile 行列并自动分页拼联系表，避免空白格和静默丢帧。"""
    if not frames:
        return []

    sheets_meta: list[dict[str, Any]] = []
    total_pages = math.ceil(len(frames) / max_per_sheet)

    for page_idx in range(total_pages):
        chunk = frames[page_idx * max_per_sheet : (page_idx + 1) * max_per_sheet]
        n = len(chunk)
        use_cols = min(cols, n)
        use_rows = math.ceil(n / use_cols)

        page_dir = out_dir / f"_tmp_{prefix}_{page_idx + 1}"
        page_dir.mkdir(parents=True, exist_ok=True)
        for old in page_dir.glob("*.jpg"):
            old.unlink()
        for i, fp in enumerate(chunk, start=1):
            shutil.copy2(fp, page_dir / f"p_{i:03d}.jpg")

        sheet_name = f"{prefix}.jpg" if total_pages == 1 else f"{prefix}_{page_idx + 1}.jpg"
        sheet_path = out_dir / sheet_name
        cmd = [
            ffmpeg,
            "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(page_dir / "p_%03d.jpg"),
            "-filter_complex", f"tile={use_cols}x{use_rows}:margin=8:padding=4",
            "-q:v", "3",
            str(sheet_path),
        ]
        res = subprocess.run(cmd, capture_output=True)
        shutil.rmtree(page_dir, ignore_errors=True)
        if res.returncode != 0:
            err = res.stderr.decode("utf-8", "replace")[:400]
            raise RuntimeError(f"拼联系表失败 ({sheet_name}): {err}")

        sheets_meta.append(
            {
                "file": sheet_name,
                "path": str(sheet_path),
                "layout": f"{use_cols}x{use_rows}",
                "frame_count": n,
                "frame_start": page_idx * max_per_sheet + 1,
                "frame_end": page_idx * max_per_sheet + n,
            }
        )
    return sheets_meta


def export_wav(ffmpeg: str, video: Path, out_wav: Path) -> str | None:
    cmd = [
        ffmpeg,
        "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(video),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    res = subprocess.run(cmd, capture_output=True)
    return str(out_wav) if res.returncode == 0 else None


def collect_videos(inputs: list[str]) -> list[Path]:
    videos: list[Path] = []
    for raw in inputs:
        p = Path(raw).expanduser()
        if p.is_file():
            videos.append(p)
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_file() and child.suffix.lower() in VIDEO_EXTS:
                    videos.append(child)
        else:
            raise SystemExit(f"路径不存在：{p}")
    if not videos:
        raise SystemExit("未找到可处理的视频文件（支持 .mp4 / .mov / .m4v / .mkv）")
    return videos


def unique_slug(video: Path, used: set[str]) -> str:
    """防止同名不同后缀（如 a.mp4 与 a.mov）或跨目录同名文件覆盖输出目录。"""
    base = video.stem
    if base not in used:
        used.add(base)
        return base
    with_ext = f"{base}_{video.suffix.lstrip('.').lower()}"
    if with_ext not in used:
        used.add(with_ext)
        return with_ext
    idx = 2
    while f"{with_ext}_{idx}" in used:
        idx += 1
    slug = f"{with_ext}_{idx}"
    used.add(slug)
    return slug


def process_one(
    ffmpeg: str,
    ffprobe: str,
    video: Path,
    slug: str,
    out_root: Path,
    interval: float,
    scene_threshold: float,
    min_shot: float,
    safe_zone: bool,
    do_export_wav: bool,
) -> dict[str, Any]:
    work_dir = out_root / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    baseline = probe_video(ffprobe, video)
    duration = baseline.get("duration_sec")
    apply_safe_zone = safe_zone and baseline.get("orientation") == "vertical"

    audio_info = (
        analyze_audio(ffmpeg, video, duration)
        if baseline.get("has_audio")
        else {"mean_volume_db": None, "max_volume_db": None, "initial_silence_sec": None, "silence_segments": []}
    )
    cuts_info = detect_cuts(ffmpeg, video, duration, threshold=scene_threshold, min_shot_sec=min_shot)

    # 1. 全片等距抽帧 + 动态分页联系表
    frames, ts_ok = run_frame_extract(
        ffmpeg,
        video,
        work_dir / "frames",
        vf_base=f"fps=1/{interval},scale=360:-2",
        pattern="f_%03d.jpg",
        safe_zone=apply_safe_zone,
    )
    sheets = compose_sheets(ffmpeg, frames, work_dir, prefix="sheet")

    # 2. 前 5 秒高密抽帧条（每 0.5 秒 1 帧，5x2）
    hook_frames, hook_ts_ok = run_frame_extract(
        ffmpeg,
        video,
        work_dir / "hook_frames",
        vf_base="fps=2,scale=360:-2",
        pattern="h_%03d.jpg",
        max_duration=5.0,
        safe_zone=apply_safe_zone,
    )
    hook_sheets = compose_sheets(
        ffmpeg, hook_frames, work_dir, prefix="hook_strip", cols=5, max_per_sheet=10
    )

    wav_path = None
    if do_export_wav and baseline.get("has_audio"):
        wav_path = export_wav(ffmpeg, video, work_dir / "audio.wav")

    result = {
        "slug": slug,
        "baseline": baseline,
        "audio_analysis": audio_info,
        "cuts": cuts_info,
        "extraction": {
            "interval_sec": interval,
            "total_frames": len(frames),
            "timestamp_overlay": ts_ok,
            "safe_zone_requested": safe_zone,
            "safe_zone_overlay": apply_safe_zone,
            "contact_sheets": sheets,
            "hook_strip": {
                "fps": 2,
                "max_duration_sec": 5.0,
                "frame_count": len(hook_frames),
                "timestamp_overlay": hook_ts_ok,
                "sheets": hook_sheets,
            },
            "wav_path": wav_path,
        },
    }

    metrics_file = work_dir / "metrics.json"
    with open(metrics_file, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    print(
        f"ok slug={slug} file={video.name} dur={duration}s res={baseline.get('resolution')} "
        f"orient={baseline.get('orientation')} first_shot={cuts_info.get('first_shot_dwell_sec')}s "
        f"cuts={cuts_info.get('cut_count')} frames={len(frames)} sheets={len(sheets)} "
        f"hook_frames={len(hook_frames)} -> {metrics_file}"
    )
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="广告素材实测预处理（基线/音频/切镜/联系表/前5秒条）")
    ap.add_argument("inputs", nargs="+", help="一个或多个视频文件，或包含视频的目录")
    ap.add_argument("--out", default=None, help="输出根目录，默认为首个输入所在目录下的 _analysis")
    ap.add_argument("--interval", type=float, default=1.5, help="全片抽帧间隔（秒），默认 1.5")
    ap.add_argument("--scene-threshold", type=float, default=0.3, help="场景切镜阈值，默认 0.3")
    ap.add_argument("--min-shot", type=float, default=0.3, help="过滤抖动误切的最小镜头时长（秒），默认 0.3")
    ap.add_argument("--safe-zone", action="store_true", help="对竖版视频叠加抖音竖屏 UI 安全区细线参考框")
    ap.add_argument("--export-wav", action="store_true", help="同时导出 16k 单声道 audio.wav 供人工听审或兜底")
    args = ap.parse_args()

    ffmpeg = require_binary("ffmpeg")
    ffprobe = require_binary("ffprobe")
    videos = collect_videos(args.inputs)

    if args.out:
        out_root = Path(args.out).expanduser()
    else:
        first_p = Path(args.inputs[0]).expanduser()
        base_dir = first_p if first_p.is_dir() else first_p.parent
        out_root = base_dir / "_analysis"
    out_root.mkdir(parents=True, exist_ok=True)

    used_slugs: set[str] = set()
    all_results = []
    errors = []
    for v in videos:
        slug = unique_slug(v, used_slugs)
        try:
            all_results.append(
                process_one(
                    ffmpeg=ffmpeg,
                    ffprobe=ffprobe,
                    video=v,
                    slug=slug,
                    out_root=out_root,
                    interval=args.interval,
                    scene_threshold=args.scene_threshold,
                    min_shot=args.min_shot,
                    safe_zone=args.safe_zone,
                    do_export_wav=args.export_wav,
                )
            )
        except Exception as exc:
            err_item = {"slug": slug, "file": v.name, "path": str(v.resolve()), "error": str(exc)}
            errors.append(err_item)
            print(f"error slug={slug} file={v.name} msg={exc}")

    summary_file = out_root / "summary_metrics.json"
    with open(summary_file, "w", encoding="utf-8") as fh:
        json.dump(
            {"count": len(all_results), "error_count": len(errors), "items": all_results, "errors": errors},
            fh,
            ensure_ascii=False,
            indent=2,
        )
    print(f"summary ok={len(all_results)} errors={len(errors)} -> {summary_file}")
    return 0 if all_results or not errors else 1


if __name__ == "__main__":
    sys.exit(main())
