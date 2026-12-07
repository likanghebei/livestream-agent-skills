#!/usr/bin/env python
"""口播转写：ffmpeg 解码 -> numpy -> faster-whisper -> 带实测口播指标的 JSON 落盘。

用法：
    # 单文件（完全兼容旧版用法）
    python asr.py <video> [out.json] [--model small] [--lang zh]

    # 多文件或目录批量转写（只加载一次模型，自动防同名覆盖）
    python asr.py <video1> <video2> ... --out-dir <dir> [--model small] [--device auto]

设计约束（踩过的坑，改写前先读）：
1. 不要把 mp4/wav 路径直接交给 model.transcribe()，内置解码器会抛 Traceback。
   这里统一用 ffmpeg 子进程解成 16k 单声道 f32le，再 np.frombuffer。
2. 不要把中文正文打到 stdout，Windows 控制台是 cp936，会变乱码。
   只打印简洁指标，正文一律 json.dump(..., ensure_ascii=False) 落盘。
3. 参数用列表传 subprocess，不拼字符串，路径带空格/中文才安全。
4. 先探测音轨并延迟加载 Whisper 模型（全无音轨时不白加载 460MB 模型），自动区分「无音轨」与「纯 BGM 无人声」。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".wav", ".mp3", ".m4a"}
DEFAULT_ZH_PROMPT = "以下是普通话短视频广告口播，请使用简体中文并添加标点符号。"


def probe_audio_and_duration(path: Path) -> tuple[bool, float | None]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True, None
    cmd = [
        ffprobe, "-v", "error",
        "-show_entries", "format=duration:stream=codec_type",
        "-of", "json", str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        return True, None
    data = json.loads(proc.stdout.decode("utf-8", "replace"))
    streams = data.get("streams", []) or []
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    dur_raw = (data.get("format") or {}).get("duration")
    try:
        duration = round(float(dur_raw), 2) if dur_raw is not None else None
    except ValueError:
        duration = None
    return has_audio, duration


def load_audio(path: Path, sr: int = 16000) -> tuple[Any, str | None]:
    """返回 (audio_array, error_status)。无音轨或解码失败时返回状态而非中断整批。"""
    import numpy as np

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("找不到 ffmpeg，请先安装并把 bin 目录加入 PATH")
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error",
        "-i", str(path),
        "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace")
        if "does not contain any stream" in err or "Output file does not contain" in err:
            return None, "no_audio_stream"
        return None, f"decode_error: {err[:200].strip()}"
    return np.frombuffer(proc.stdout, dtype=np.float32).copy(), None


def resolve_device(device_arg: str) -> tuple[str, str]:
    if device_arg == "cpu":
        return "cpu", "int8"
    if device_arg == "cuda":
        return "cuda", "float16"
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


def compute_speech_metrics(rows: list[dict[str, Any]], duration: float | None) -> dict[str, Any]:
    if not rows:
        return {
            "char_count": 0,
            "effective_char_count": 0,
            "speech_duration_sec": 0.0,
            "speech_coverage": 0.0 if duration else None,
            "chars_per_sec": None,
            "first_speech_at_sec": None,
        }

    intervals = sorted((r["start"], r["end"]) for r in rows if r["end"] > r["start"])
    merged: list[list[float]] = []
    for st, en in intervals:
        if not merged or st > merged[-1][1]:
            merged.append([st, en])
        else:
            merged[-1][1] = max(merged[-1][1], en)

    speech_dur = round(sum(en - st for st, en in merged), 2)
    raw_chars = sum(len(r["text"]) for r in rows)
    eff_chars = sum(len(re.sub(r"[\s\W_]+", "", r["text"])) for r in rows)

    coverage = round(min(speech_dur / duration, 1.0), 3) if duration and duration > 0 else None
    cps = round(eff_chars / speech_dur, 2) if speech_dur > 0 else None
    first_at = round(rows[0]["start"], 2)

    return {
        "char_count": raw_chars,
        "effective_char_count": eff_chars,
        "speech_duration_sec": speech_dur,
        "speech_coverage": coverage,
        "chars_per_sec": cps,
        "first_speech_at_sec": first_at,
    }


def make_empty_payload(video: Path, status: str, duration: float | None, lang: str) -> dict[str, Any]:
    return {
        "source": str(video),
        "status": status,
        "meta": {"duration": duration, "language": lang},
        "metrics": compute_speech_metrics([], duration),
        "char_count": 0,
        "segments": [],
    }


def transcribe_one(
    model,
    video: Path,
    has_audio: bool,
    probed_dur: float | None,
    lang: str,
    prompt: str | None,
) -> dict[str, Any]:
    if not has_audio:
        return make_empty_payload(video, "no_audio_stream", probed_dur, lang)

    audio, err_status = load_audio(video)
    if err_status is not None:
        return make_empty_payload(video, err_status, probed_dur, lang)
    if audio is None or audio.size == 0:
        return make_empty_payload(video, "empty_audio", probed_dur, lang)

    kwargs: dict[str, Any] = {
        "language": lang,
        "vad_filter": True,
        "beam_size": 5,
    }
    if prompt:
        kwargs["initial_prompt"] = prompt

    segments, info = model.transcribe(audio, **kwargs)
    rows = [
        {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        for s in segments
        if s.text.strip()
    ]
    duration = round(getattr(info, "duration", None) or probed_dur or 0.0, 2) or probed_dur
    metrics = compute_speech_metrics(rows, duration)
    status = "ok" if rows else "no_speech_detected"

    return {
        "source": str(video),
        "status": status,
        "meta": {"duration": duration, "language": getattr(info, "language", lang)},
        "metrics": metrics,
        "char_count": metrics["char_count"],
        "segments": rows,
    }


def collect_inputs(raw_inputs: list[str]) -> tuple[list[Path], Path | None]:
    """兼容旧版 `asr.py <video> <out.json>` 与新版多文件/目录批量模式。"""
    if len(raw_inputs) == 2:
        p1 = Path(raw_inputs[0]).expanduser()
        p2 = Path(raw_inputs[1]).expanduser()
        if p1.is_file() and p2.suffix.lower() == ".json":
            return [p1], p2

    videos: list[Path] = []
    for item in raw_inputs:
        p = Path(item).expanduser()
        if p.is_file():
            videos.append(p)
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_file() and child.suffix.lower() in VIDEO_EXTS:
                    videos.append(child)
        else:
            raise SystemExit(f"素材不存在：{p}")

    if not videos:
        raise SystemExit("未找到可转写的音视频文件")
    return videos, None


def unique_slug(video: Path, used: set[str]) -> str:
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


def main() -> int:
    ap = argparse.ArgumentParser(description="口播转写为带时间戳与实测指标的 JSON")
    ap.add_argument("inputs", nargs="+", help="单个视频 [out.json]，或多个视频/目录")
    ap.add_argument("--out-dir", default=None, help="批量模式输出目录（每个素材输出 <slug>.transcript.json）")
    ap.add_argument("--model", default="small", help="tiny/base/small/medium，默认 small")
    ap.add_argument("--lang", default="zh", help="语言代码，默认 zh")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"], help="计算设备，默认 auto")
    ap.add_argument("--prompt", default=None, help="Whisper initial_prompt（中文默认使用简体广告口播提示）")
    args = ap.parse_args()

    videos, explicit_out = collect_inputs(args.inputs)
    probed = [(v, *probe_audio_and_duration(v)) for v in videos]
    need_model = any(has_audio for _, has_audio, _ in probed)

    model = None
    device = "none"
    if need_model:
        device, compute_type = resolve_device(args.device)
        from faster_whisper import WhisperModel

        model = WhisperModel(args.model, device=device, compute_type=compute_type)

    prompt = args.prompt if args.prompt is not None else (DEFAULT_ZH_PROMPT if args.lang == "zh" else None)
    out_dir = Path(args.out_dir).expanduser() if args.out_dir else None
    used_slugs: set[str] = set()
    used_paths: set[Path] = set()

    for v, has_audio, probed_dur in probed:
        slug = unique_slug(v, used_slugs)
        payload = transcribe_one(model, v, has_audio, probed_dur, args.lang, prompt)
        if explicit_out and len(videos) == 1:
            out_path = explicit_out
        elif out_dir:
            out_path = out_dir / f"{slug}.transcript.json"
        else:
            cand = v.with_suffix(".transcript.json")
            out_path = cand if cand.resolve() not in used_paths else v.with_name(f"{slug}.transcript.json")
        used_paths.add(out_path.resolve())

        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)

        m = payload["metrics"]
        print(
            f"done status={payload['status']} device={device} "
            f"segments={len(payload['segments'])} chars={m['char_count']} "
            f"cov={m['speech_coverage']} cps={m['chars_per_sec']} "
            f"first={m['first_speech_at_sec']}s -> {out_path}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
