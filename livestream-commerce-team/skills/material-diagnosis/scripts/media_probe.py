#!/usr/bin/env python3
"""跨平台视频广告素材实测脚本（ffprobe + ffmpeg -> 单一 UTF-8 JSON）。

解决传统 Bash/grep 单条命令在实战中的四大技术坑：
1. 竖屏旋转矩阵（side_data_list Display Matrix / rotate tag）：自动换算有效宽高，避免把竖屏误判为横屏。
2. VBR MP4 缺失 stream.bit_rate：自动回落 format.bit_rate。
3. 缺失音频客观测算：集成 silencedetect（前 2.5s 静默/停顿检测）与 ebur128（集成响度 LUFS 与真峰值 dBTP）。
4. 跨平台兼容：纯 Python 标准库封装 subprocess，Windows PowerShell 与 Bash 均可直接跑，且对切镜时间戳做 0.25s 去抖。
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _run(cmd: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def parse_fps(r_frame_rate: str) -> Optional[float]:
    if not r_frame_rate or "/" not in r_frame_rate:
        try:
            return round(float(r_frame_rate), 2)
        except (TypeError, ValueError):
            return None
    num, den = r_frame_rate.split("/", 1)
    try:
        d = float(den)
        return round(float(num) / d, 2) if d > 0 else None
    except ValueError:
        return None


def extract_rotation(vstream: Dict[str, Any]) -> int:
    for sd in vstream.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                return int(round(float(sd["rotation"])))
            except (TypeError, ValueError):
                pass
    tags = vstream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(round(float(tags["rotate"])))
        except (TypeError, ValueError):
            pass
    return 0


def compute_effective_resolution(width: Optional[int], height: Optional[int], rotation: int) -> Tuple[Optional[int], Optional[int]]:
    if width is None or height is None:
        return width, height
    if abs(rotation) % 180 == 90:
        return height, width
    return width, height


def parse_silencedetect(stderr_text: str) -> List[Dict[str, float]]:
    intervals: List[Dict[str, float]] = []
    cur_start: Optional[float] = None
    for line in stderr_text.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_start:
            cur_start = float(m_start.group(1))
        m_end = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if m_end:
            end_t = float(m_end.group(1))
            dur_t = float(m_end.group(2))
            start_t = cur_start if cur_start is not None else round(end_t - dur_t, 3)
            intervals.append({"start": round(start_t, 2), "end": round(end_t, 2), "duration": round(dur_t, 2)})
            cur_start = None
    return intervals


def parse_ebur128(stderr_text: str) -> Dict[str, Optional[float]]:
    lufs = None
    true_peak = None
    m_i = re.search(r"Integrated loudness:\s*\r?\n\s*I:\s*(-?[0-9.]+)\s*LUFS", stderr_text)
    if m_i:
        lufs = float(m_i.group(1))
    m_tp = re.search(r"True peak:\s*\r?\n\s*Peak:\s*(-?[0-9.]+)\s*dBFS", stderr_text)
    if m_tp:
        true_peak = float(m_tp.group(1))
    return {"integrated_lufs": lufs, "true_peak_dbfs": true_peak}


def debounce_cuts(raw_pts: List[float], min_gap: float = 0.25) -> List[float]:
    cuts: List[float] = []
    for t in raw_pts:
        if t < 0.05:
            continue
        if not cuts or (t - cuts[-1]) >= min_gap:
            cuts.append(round(t, 2))
    return cuts


def choose_tile_grid(frame_count: int) -> str:
    if frame_count <= 0:
        return "1x1"
    cols = min(5, max(1, math.ceil(math.sqrt(frame_count))))
    rows = math.ceil(frame_count / cols)
    return f"{cols}x{rows}"


def probe_media(video: Path, scene_thresh: float = 0.3, out_dir: Optional[Path] = None, extract_frames: bool = False) -> Dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        raise SystemExit("缺少 ffmpeg 或 ffprobe，请先安装（Windows: winget install Gyan.FFmpeg）")

    # 1. ffprobe baseline with side_data_list
    p_probe = _run([
        ffprobe, "-v", "error",
        "-show_entries", "format=duration,bit_rate,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,bit_rate,side_data_list:stream_tags=rotate",
        "-of", "json", str(video),
    ])
    if p_probe.returncode != 0:
        raise SystemExit(f"ffprobe 执行失败: {p_probe.stderr[:400]}")

    raw = json.loads(p_probe.stdout or "{}")
    fmt = raw.get("format") or {}
    streams = raw.get("streams") or []
    vstreams = [s for s in streams if s.get("codec_type") == "video"]
    astreams = [s for s in streams if s.get("codec_type") == "audio"]

    duration = round(float(fmt["duration"]), 2) if fmt.get("duration") else None
    fmt_bitrate = int(fmt["bit_rate"]) if fmt.get("bit_rate") else None

    v_info: Dict[str, Any] = {}
    if vstreams:
        vs = vstreams[0]
        rot = extract_rotation(vs)
        raw_w, raw_h = vs.get("width"), vs.get("height")
        eff_w, eff_h = compute_effective_resolution(raw_w, raw_h, rot)
        v_br = int(vs["bit_rate"]) if vs.get("bit_rate") else fmt_bitrate
        v_info = {
            "codec": vs.get("codec_name"),
            "raw_resolution": f"{raw_w}x{raw_h}" if raw_w and raw_h else None,
            "rotation_deg": rot,
            "effective_resolution": f"{eff_w}x{eff_h}" if eff_w and eff_h else None,
            "is_portrait": (eff_h > eff_w) if (eff_w and eff_h) else None,
            "fps": parse_fps(vs.get("r_frame_rate", "")),
            "bitrate_mbps": round(v_br / 1e6, 2) if v_br else None,
            "bitrate_source": "stream" if vs.get("bit_rate") else ("format_fallback" if fmt_bitrate else None),
        }

    # 2. Scene cuts
    p_scene = _run([
        ffmpeg, "-hide_banner", "-i", str(video),
        "-vf", f"select='gt(scene,{scene_thresh})',showinfo",
        "-f", "null", "-",
    ])
    raw_pts = [float(m.group(1)) for m in re.finditer(r"pts_time:([0-9.]+)", p_scene.stderr)]
    cuts = debounce_cuts(raw_pts, min_gap=0.25)
    first_shot_dwell = cuts[0] if cuts else duration

    # 3. Audio silence + EBU R128 loudness
    silence_intervals: List[Dict[str, float]] = []
    loudness: Dict[str, Optional[float]] = {"integrated_lufs": None, "true_peak_dbfs": None}
    if astreams:
        p_sil = _run([
            ffmpeg, "-hide_banner", "-i", str(video),
            "-af", "silencedetect=noise=-35dB:d=0.5",
            "-f", "null", "-",
        ])
        silence_intervals = parse_silencedetect(p_sil.stderr)

        p_ebur = _run([
            ffmpeg, "-hide_banner", "-i", str(video),
            "-af", "ebur128=peak=true",
            "-f", "null", "-",
        ])
        loudness = parse_ebur128(p_ebur.stderr)

    # 4. Optional frame extraction + contact sheet
    sheet_info = None
    if extract_frames and out_dir is not None:
        frames_dir = out_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        _run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
            "-vf", "fps=1/1.5,scale=360:-2", "-q:v", "3", str(frames_dir / "f_%03d.jpg"),
        ])
        frame_files = sorted(frames_dir.glob("f_*.jpg"))
        grid = choose_tile_grid(len(frame_files))
        sheet_path = out_dir / "sheet.jpg"
        if frame_files:
            _run([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(frames_dir / "f_%03d.jpg"),
                "-filter_complex", f"tile={grid}:margin=8:padding=4", "-q:v", "3", str(sheet_path),
            ])
        sheet_info = {"frame_count": len(frame_files), "tile_grid": grid, "sheet_path": str(sheet_path)}

    intro_silent = any(iv["start"] <= 0.2 and iv["duration"] >= 2.0 for iv in silence_intervals)
    return {
        "source": str(video),
        "duration_s": duration,
        "has_audio": len(astreams) > 0,
        "audio_streams": len(astreams),
        "video": v_info,
        "cuts": {
            "threshold": scene_thresh,
            "cut_count": len(cuts),
            "pts_time_s": cuts,
            "first_shot_dwell_s": first_shot_dwell,
        },
        "audio_metrics": {
            "silence_intervals_s": silence_intervals,
            "intro_silent_ge_2s": intro_silent if astreams else True,
            "loudness": loudness,
        },
        "contact_sheet": sheet_info,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="跨平台音视频素材技术基线检测")
    ap.add_argument("video", help="输入视频路径")
    ap.add_argument("--out-json", default=None, help="输出 JSON 路径")
    ap.add_argument("--scene-thresh", type=float, default=0.3, help="切镜阈值（默认 0.3）")
    ap.add_argument("--frames-dir", default=None, help="可选：抽帧并拼联系表的输出目录")
    args = ap.parse_args()

    src = Path(args.video).expanduser()
    if not src.exists():
        raise SystemExit(f"素材不存在：{src}")

    out_dir = Path(args.frames_dir) if args.frames_dir else None
    result = probe_media(src, scene_thresh=args.scene_thresh, out_dir=out_dir, extract_frames=(out_dir is not None))

    if args.out_json:
        out_p = Path(args.out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ok duration={result['duration_s']}s cuts={result['cuts']['cut_count']} -> {out_p}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
