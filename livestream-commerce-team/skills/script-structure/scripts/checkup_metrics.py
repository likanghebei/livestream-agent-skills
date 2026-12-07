#!/usr/bin/env python3
"""口播稿物理念稿指标与 V4.3 禁用句式确定性扫描脚本（零外部依赖，输出 JSON）。

用于 `oral-script-coach` (F 发布前体检 / C 判稿) 与 `live-script-copywriter` (交稿自检)：
1. 按语速 r（默认 160 字/分钟）计算预估成片秒数与 C1 钩子字数上限（5 * r / 60）
2. 保留固定 240 字/分钟写稿配额对照（45s≈180字，60s≈240字）
3. 统计逐句字数（>14 字 / >20 字）、单句逗号数（>2 个）、人称代词（我/你/他她它）
4. 扫描 V4.3 高危句式与「留余量/关余量」冲突词
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


V43_RULES = [
    ("not_a_but_b", r"不是[^，。！？\n]{1,20}(而是|就是|是)"),
    ("em_dash_judgment", r"——[^，。！？\n]{2,}"),
    ("emphasis_adverb", r"(非常|极其|真正|绝对|彻底|史无前例|绝无仅有)"),
    ("universal_claim", r"(所有人|每个人|一定会|肯定会|本质上)"),
    ("imperative_preach", r"(你应该|别再|一定要|必须记住)"),
    ("bold_judgment", r"\*\*[^*\n]{6,}\*\*"),
    ("hedge_clash", r"(基本.{0,3}完全|大概.{0,3}绝对|应该.{0,3}一定)"),
    ("simile", r"(就像|好比|仿佛|宛如)"),
    ("three_item_padding", r"[^\s，。、]{1,8}、[^\s，。、]{1,8}、[^\s，。、]{1,8}"),
    ("four_char_couplet", r"[\u4e00-\u9fff]{4}[，、][\u4e00-\u9fff]{4}[。！]"),
    ("quoted_coined_term", r"[「“][^」”\n]{2,10}[」”]"),
]


def strip_stage_tags(text: str) -> str:
    # 剔除 [互动] / [演示] / 【价格】 等非口播动作标注，避免虚增口播字数
    return re.sub(r"(?:\[[^\]\n]{1,12}\]|【[^】\n]{1,12}】)", "", text)


def count_spoken_chars(text: str) -> int:
    # 先剔除动作标注，再剔除停连符号与标点符号后统计可念字符
    no_tags = strip_stage_tags(text)
    cleaned = re.sub(r"[|*‖\[\]【】()（）\s，。！？、；：“”\"'：,—\-.%]", "", no_tags)
    return len(cleaned)


def split_sentences(text: str) -> List[str]:
    parts = re.split(r"[。！？\n]+", text)
    return [p.strip() for p in parts if p.strip()]


def analyze_script(text: str, rate: float = 160.0, target_sec: Optional[float] = None) -> Dict[str, Any]:
    if rate < 60 or rate > 600:
        rate = 160.0
        rate_note = "超出 [60, 600] 区间，已回落默认 160 字/分钟"
    else:
        rate_note = "按传入语速计算"

    total_chars = count_spoken_chars(text)
    est_seconds_r = round(total_chars * 60.0 / rate, 1)
    est_seconds_floor = math.floor(total_chars * 60.0 / rate)
    est_mm_ss = f"{est_seconds_floor // 60:02d}:{est_seconds_floor % 60:02d}"
    est_seconds_240 = round(total_chars * 60.0 / 240.0, 1)
    c1_max_chars = math.floor(5.0 * rate / 60.0)

    sentences = split_sentences(strip_stage_tags(text))
    long_14 = []
    long_20 = []
    comma_over_1 = []
    comma_over_2 = []
    for idx, s in enumerate(sentences, 1):
        c_len = count_spoken_chars(s)
        commas = s.count("，") + s.count(",")
        if c_len > 14:
            long_14.append({"index": idx, "chars": c_len, "text": s})
        if c_len > 20:
            long_20.append({"index": idx, "chars": c_len, "text": s})
        if commas > 1:
            comma_over_1.append({"index": idx, "commas": commas, "text": s})
        if commas > 2:
            comma_over_2.append({"index": idx, "commas": commas, "text": s})

    v43_hits = []
    for rule_id, pattern in V43_RULES:
        for m in re.finditer(pattern, text):
            v43_hits.append({"rule": rule_id, "match": m.group(0)})

    arabic_digit_warnings = [
        {"index": idx, "tokens": re.findall(r"\d+(?:\.\d+)?%?", s), "text": s}
        for idx, s in enumerate(sentences, 1)
        if re.search(r"\d+(?:\.\d+)?%?", s)
    ]

    # 检测连续不换气超过 4 句的段落（以 ‖ 或空行作为换气断点）
    breath_blocks = re.split(r"(?:‖|\n\s*\n)+", text)
    over_4_no_breath = []
    for b_idx, blk in enumerate(breath_blocks, 1):
        b_sents = split_sentences(blk)
        if len(b_sents) > 4:
            over_4_no_breath.append({"block": b_idx, "sentence_count": len(b_sents)})

    pronouns = {
        "wo_count": text.count("我"),
        "ni_count": text.count("你") + text.count("您"),
        "third_person_count": text.count("他") + text.count("她") + text.count("它"),
    }

    target_diff = round(est_seconds_r - target_sec, 1) if target_sec is not None else None

    return {
        "speech_rate": rate,
        "rate_note": rate_note,
        "total_spoken_chars": total_chars,
        "estimated_seconds_at_r": est_seconds_r,
        "estimated_seconds_floor": est_seconds_floor,
        "estimated_mm_ss": est_mm_ss,
        "estimated_seconds_at_240": est_seconds_240,
        "c1_5s_char_limit_at_r": c1_max_chars,
        "target_seconds": target_sec,
        "target_diff_seconds": target_diff,
        "sentence_count": len(sentences),
        "avg_sentence_chars": round(total_chars / len(sentences), 1) if sentences else 0.0,
        "over_14_chars": long_14,
        "over_20_chars": long_20,
        "over_1_comma": comma_over_1,
        "over_2_commas": comma_over_2,
        "over_4_sentences_no_breath": over_4_no_breath,
        "arabic_digit_warnings": arabic_digit_warnings,
        "v43_pattern_hits": v43_hits,
        "v43_manual_review_rules": ["subjectless_sentence(无主语句需人工语义核查)"],
        "pronouns": pronouns,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="口播稿字数、时长与 V4.3 语体检查")
    ap.add_argument("--file", default=None, help="UTF-8 口播文本文件路径")
    ap.add_argument("--text", default=None, help="直接传入口播文本")
    ap.add_argument("--rate", type=float, default=160.0, help="成片语速（字/分钟，默认 160）")
    ap.add_argument("--target-sec", type=float, default=None, help="目标成片秒数")
    args = ap.parse_args()

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        text = sys.stdin.read()

    result = analyze_script(text, rate=args.rate, target_sec=args.target_sec)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
