#!/usr/bin/env python
"""口播转写：ffmpeg 解码 -> numpy -> faster-whisper -> JSON 落盘。

用法：
    python asr.py <video> [out.json] [--model small] [--lang zh] [--word-timestamps] [--hotwords "品牌词,商品名"]

设计约束（踩过的坑，改写前先读）：
1. 不要把 mp4/wav 路径直接交给 model.transcribe()，内置解码器会抛 Traceback。
   这里统一用 ffmpeg 子进程解成 16k 单声道 f32le，再 np.frombuffer。
2. 不要把中文正文打到 stdout，Windows 控制台是 cp936，会变乱码。
   只打印条数，正文一律 json.dump(..., ensure_ascii=False) 落盘。
3. 参数用列表传 subprocess，不拼字符串，路径带空格/中文才安全。
4. 中文直播/口播易被 Whisper 混转繁体或漏同音词，默认传简体中文 initial_prompt + vad_filter=True；
   长视频（如 >5 分钟）建议优先用 `--model medium`；精准违规定位与前 3 秒核对建议加 `--word-timestamps`。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def load_audio(path: Path, sr: int = 16000):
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
        raise SystemExit(f"ffmpeg 解码失败：{proc.stderr.decode('utf-8', 'replace')[:400]}")
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


DEFAULT_PROMPT = "以下是普通话电商直播或短视频口播内容，请使用简体中文和规范标点输出。"


def transcribe(
    video: Path,
    model_size: str,
    lang: str,
    initial_prompt: str,
    word_timestamps: bool = False,
    hotwords: str = "",
    device: str = "cpu",
):
    from faster_whisper import WhisperModel

    compute_type = "float16" if device == "cuda" else "int8"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    audio = load_audio(video)
    kwargs = {
        "language": lang,
        "vad_filter": True,
        "beam_size": 5,
        "initial_prompt": initial_prompt or None,
        "word_timestamps": word_timestamps,
    }
    if hotwords:
        kwargs["hotwords"] = hotwords
    segments, info = model.transcribe(audio, **kwargs)
    rows = []
    for s in segments:
        row = {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        if word_timestamps and getattr(s, "words", None):
            row["words"] = [
                {"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word}
                for w in s.words
            ]
        rows.append(row)
    return rows, {"duration": getattr(info, "duration", None), "language": info.language}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="口播转写为带时间戳 JSON")
    ap.add_argument("video")
    ap.add_argument("out", nargs="?", default=None)
    ap.add_argument("--model", default="small", help="tiny/base/small/medium")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--initial-prompt", default=DEFAULT_PROMPT, help="简体中文引导词")
    ap.add_argument("--word-timestamps", action="store_true", help="输出词级时间戳")
    ap.add_argument("--hotwords", default="", help="热词（逗号分隔品牌/品名）")
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="推理设备")
    args = ap.parse_args()

    src = Path(args.video).expanduser()
    if not src.exists():
        raise SystemExit(f"素材不存在：{src}")

    out = Path(args.out) if args.out else src.with_suffix(".transcript.json")
    rows, meta = transcribe(
        src,
        args.model,
        args.lang,
        args.initial_prompt,
        word_timestamps=args.word_timestamps,
        hotwords=args.hotwords,
        device=args.device,
    )

    payload = {
        "source": str(src),
        "meta": meta,
        "segments": rows,
        "char_count": sum(len(r["text"]) for r in rows),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)

    print(f"done segments={len(rows)} chars={payload['char_count']} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
