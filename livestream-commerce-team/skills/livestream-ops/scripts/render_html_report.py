#!/usr/bin/env python3
"""零依赖单文件报告渲染与终局校验器（HTML 默认 / Markdown 按需，Python 3.8+）。

严格对齐 skills/livestream-ops/references/html-report-spec.md 视觉与口径规范，同时支持用户显式指定 Markdown (.md) 交付与单文件终检：
1. 零子 Agent 外泄自动扫描与 --auto-sanitize 自动清洗（拦截 9 个内部姓名、Agent ID 与内部协作词）
2. 自动按 --output 后缀（.md/.markdown vs .html）或 --format 参数选择渲染格式，用户显式格式与路径指令优先
3. 轻 JSON + source_md 自动拼装 _drafts/*.md + 剥离 HANDOFF_BLOCK/FACTS_LOCK + replacements 原地合规替换
4. 门禁校验（--require-field-pack / --max-todos）与 --verify-file 独立文件终检，落盘后必打印 [DELIVERED] 供交付登记

用法：
  python render_html_report.py --input report.json --output ./output/report.html --auto-sanitize
  python render_html_report.py --input report.json --output ./output/report.md --auto-sanitize
  python render_html_report.py --verify-file ./output/report.md --auto-sanitize
  python render_html_report.py --schema   # 打印输入 JSON 最小示例
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

FORBIDDEN_LEAKS = [
    "李康", "李峰", "李琳", "李涛", "李悦", "李晨", "李正", "李航", "李锐",
    "livestream-master-lead",
    "livestream-operator",
    "merchandising-planner",
    "paid-traffic-buyer",
    "live-script-copywriter",
    "live-room-controller",
    "live-compliance-reviewer",
    "oral-script-coach",
    "video-ad-teardown",
    "_drafts/",
    "_analysis/",
    "_facts.json",
    "team-lead",
    "HANDOFF_BLOCK",
    "FACTS_LOCK",
    "CANONICAL_NUMBERS",
    "delivery_spec",
    "compliance_patches",
    "TeamCreate",
    "SendMessage",
    "must_assemble_artifacts",
    "subagent_type",
]

FORBIDDEN_ENGLISH_NAMES = [
    "Li Kang", "Li Feng", "Li Lin", "Li Tao", "Li Yue",
    "Li Chen", "Li Zheng", "Li Hang", "Li Rui",
]

SANITIZE_ROLE_MAP = {
    "livestream-master-lead": "运营主管",
    "livestream-operator": "运营/操盘",
    "merchandising-planner": "选品/货盘",
    "paid-traffic-buyer": "投手/投放",
    "live-script-copywriter": "话术/主播",
    "live-room-controller": "中控/场控",
    "live-compliance-reviewer": "合规/审核",
    "oral-script-coach": "短视频编导",
    "video-ad-teardown": "素材编导",
    "李康": "运营主管",
    "李峰": "运营/操盘",
    "李琳": "选品/货盘",
    "李涛": "投手/投放",
    "李悦": "话术/主播",
    "李晨": "中控/场控",
    "李正": "合规/审核",
    "李航": "短视频编导",
    "李锐": "素材编导",
    "Li Kang": "运营主管",
    "Li Feng": "运营/操盘",
    "Li Lin": "选品/货盘",
    "Li Tao": "投手/投放",
    "Li Yue": "话术/主播",
    "Li Chen": "中控/场控",
    "Li Zheng": "合规/审核",
    "Li Hang": "短视频编导",
    "Li Rui": "素材编导",
}

SAMPLE_SCHEMA: Dict[str, Any] = {
    "title": "场次复盘与下场改动方案",
    "eyebrow": "视频号直播 · 场次复盘诊断",
    "status_color": "amber",
    "headline": "不是投放变差，核心卡点在",
    "headline_highlight": "客单下滑与公域承接断层",
    "meta_chips": ["平台：视频号", "样本：12/03 · 12/04 · 12/06", "口径：已核准"],
    "verdict": {
        "summary": "付费 ROI 保持在保本线以上，GMV 掉量主因是高毛利 B 款讲解占比缩水与自然推荐占比跌破 30%。",
        "points": [
            "投放端：付费 ROI 达标，无需盲目砍计划，但需守住付费占比 ≤40% 安全线。",
            "货盘端：主力利润款跌出成交 Top4，导致整体客单价下降，拉低 GPM。",
            "承接端：开场前 15 分钟留存偏弱，公域自然流未撬动。"
        ]
    },
    "kpis": [
        {"label": "场均 GPM", "value": "¥860", "note": "低于 ¥1,000 基准", "tone": "red"},
        {"label": "付费占比", "value": "48.2%", "note": "接近 50% 警戒线", "tone": "amber"},
        {"label": "付费 ROI", "value": "2.45", "note": "高于保本线 2.10", "tone": "teal"},
        {"label": "复盘样本", "value": "3 场", "note": "12/03 - 12/06", "tone": "blue"}
    ],
    "boundaries": [
        "证据来源：用户提供的 12/03、12/04、12/06 三场后台核心截图。",
        "未获取字段：退货率明细与完整录屏音轨，话术节奏为结构推断。",
        "口径声明：所有占比统一以总观看人数为分母、保留 1 位小数，未编造任何缺失数据。"
    ],
    "sections": [
        {
            "id": "sec-funnel",
            "nav": "漏斗诊断",
            "title": "核心漏斗与异常定位",
            "note": "对比行业基准阈值",
            "callout": "核心掉点在商品曝光→点击与客单结构，非流量入口问题。",
            "blocks": [
                {
                    "type": "table",
                    "headers": ["指标", "12/06 实测", "基准阈值", "状态"],
                    "rows": [
                        ["曝光-观看率", "32.4%", "≥30%", {"tag": "达标", "tone": "teal"}],
                        ["商品点击率", "14.1%", "≥20%", {"tag": "核心掉点", "tone": "red"}]
                    ]
                }
            ]
        },
        {
            "id": "sec-field-pack",
            "nav": "现场执行包",
            "title": "现场执行包与每 15 分钟盯盘救场触发卡",
            "note": "含三项必落地合规条款 · 支持现场勾选",
            "callout": "掉量救场只动预设动作、库存按真实可售分批播报、每 15 分钟盯盘阈值与救场动作成对执行。",
            "blocks": [
                {
                    "type": "subheading",
                    "text": "每 15 分钟盯盘阈值与掉量救场成对触发卡"
                },
                {
                    "type": "checklist",
                    "items": [
                        {
                            "tag": "掉量救场",
                            "tone": "red",
                            "title": "在线人数连续 15 分钟环比下滑 ≥20%（掉量救场只动预设动作）",
                            "roles": ["中控/场控", "主播"],
                            "when": "每 15 分钟盯盘",
                            "trigger": "实时在线连续 15 分钟环比跌 ≥20% 或停留 <40s",
                            "action": "仅执行预设救场动作——切预设福利款 3 分钟 + 发 1 轮口令福袋，严禁临时乱改整场货盘与方案。"
                        },
                        {
                            "tag": "库存合规",
                            "tone": "amber",
                            "title": "逼单放量与库存口播核验（库存按真实可售分批播报）",
                            "roles": ["中控/场控", "主播"],
                            "when": "每轮放单前",
                            "trigger": "单品进入逼单与加库存环节",
                            "action": "按真实可售库存 ÷ 本场轮次分批挂车与口播，严禁虚报库存或制造虚假稀缺。"
                        }
                    ]
                }
            ]
        }
    ],
    "todos": [
        {
            "priority": "下场必改",
            "tone": "red",
            "action": "恢复主力利润款 45% 讲解时长",
            "roles": ["运营/操盘", "选品/货盘", "主播"],
            "when": "下场开播前排品确认",
            "detail": "将高客单利润款前置至开播第 15 分钟主推，避免福利款拉低全盘客单。",
            "accept": "利润款讲解时长 ≥40%，场均客单回升 ≥15%。"
        }
    ],
    "footer": "本报告由直播运营数据复盘体系生成 · 仅用于直播间内部执行落地"
}

CSS = """
:root {
  --bg: #0d1117; --panel: #161b22; --panel2: #1c2330; --line: #2a323d;
  --tx: #e6edf3; --tx2: #9aa6b2; --tx3: #6e7a88;
  --red: #f85149; --red-bg: rgba(248,81,73,.12);
  --amber: #e3a341; --amber-bg: rgba(227,163,65,.12);
  --teal: #3fb9a5; --teal-bg: rgba(63,185,165,.12);
  --blue: #58a6ff; --blue-bg: rgba(88,166,255,.12);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; background: var(--bg); color: var(--tx);
  font: 15px/1.75 -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
}
.topbar {
  position: sticky; top: 0; z-index: 50;
  display: flex; align-items: center; justify-content: space-between; gap: 14px;
  padding: 10px 24px; background: rgba(13,17,23,.86); backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}
.brand { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 13.5px; white-space: nowrap; }
.dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.dot.red { background: var(--red); } .dot.amber { background: var(--amber); }
.dot.teal { background: var(--teal); } .dot.blue { background: var(--blue); }
.nav { display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; }
.nav a { color: var(--tx2); text-decoration: none; }
.nav a:hover { color: var(--tx); }
.print-btn {
  border: 1px solid var(--line); background: var(--panel2); color: var(--tx);
  padding: 5px 12px; border-radius: 6px; font-size: 12.5px; cursor: pointer; white-space: nowrap;
}
.print-btn:hover { border-color: var(--blue); color: var(--blue); }
.wrap { max-width: 1040px; margin: 0 auto; padding: 28px 24px 64px; }
.eyebrow { font-size: 12px; font-weight: 600; color: var(--blue); letter-spacing: .04em; text-transform: uppercase; }
h1 { margin: 8px 0 14px; font-size: 30px; line-height: 1.3; font-weight: 800; }
.hl { color: var(--amber); }
.meta { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 22px; }
.chip {
  font-size: 12.5px; color: var(--tx2); background: var(--panel);
  border: 1px solid var(--line); border-radius: 999px; padding: 3px 11px;
}
.verdict {
  background: linear-gradient(135deg, var(--panel) 0%, var(--panel2) 100%);
  border: 1px solid var(--line); border-left: 4px solid var(--amber);
  border-radius: 10px; padding: 18px 20px; margin-bottom: 18px;
}
.verdict-kicker { font-size: 11.5px; font-weight: 700; color: var(--amber); letter-spacing: .06em; margin-bottom: 6px; }
.verdict-sum { font-size: 18px; font-weight: 700; line-height: 1.5; margin: 0 0 12px; }
.verdict-pts { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.verdict-pts li { display: flex; gap: 10px; align-items: flex-start; color: var(--tx); font-size: 14.5px; }
.num-badge {
  flex: none; width: 22px; height: 22px; border-radius: 50%;
  background: var(--blue-bg); color: var(--blue); font-size: 12px; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center; margin-top: 2px;
}
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }
.stat {
  background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px;
}
.stat-l { font-size: 12px; color: var(--tx2); }
.stat-v { font-size: 27px; font-weight: 800; font-variant-numeric: tabular-nums; line-height: 1.25; margin: 4px 0; }
.stat-n { font-size: 12.5px; color: var(--tx2); }
.tone-red { color: var(--red); } .tone-amber { color: var(--amber); }
.tone-teal { color: var(--teal); } .tone-blue { color: var(--blue); }
.bound {
  background: var(--blue-bg); border: 1px solid rgba(88,166,255,.28); border-left: 4px solid var(--blue);
  border-radius: 8px; padding: 12px 16px; margin-bottom: 28px; font-size: 13.5px; color: var(--tx);
}
.bound-t { font-weight: 700; color: var(--blue); margin-bottom: 4px; font-size: 12.5px; }
.bound ul { margin: 0; padding-left: 18px; }
.bound li { margin: 2px 0; }
section { margin-top: 32px; }
.sec-h {
  display: flex; align-items: baseline; justify-content: space-between; gap: 12px;
  border-bottom: 1px solid var(--line); padding-bottom: 8px; margin-bottom: 14px;
  break-after: avoid; page-break-after: avoid;
}
.subh {
  margin: 20px 0 10px; font-size: 16px; font-weight: 700; color: var(--tx);
  border-left: 3px solid var(--blue); padding-left: 10px;
  break-after: avoid; page-break-after: avoid;
}
.para { margin: 0 0 12px; font-size: 14.5px; color: var(--tx); line-height: 1.75; }
.sec-h-left { display: flex; align-items: baseline; gap: 10px; }
.sec-no { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 14px; font-weight: 700; color: var(--blue); }
.sec-h h2 { margin: 0; font-size: 20px; font-weight: 700; }
.sec-note { font-size: 12.5px; color: var(--tx3); }
.callout {
  background: var(--panel); border-left: 3px solid var(--teal); border-radius: 6px;
  padding: 10px 14px; margin-bottom: 14px; font-size: 14.5px;
}
.tbl-wrap { border: 1px solid var(--line); border-radius: 10px; overflow-x: auto; margin-bottom: 16px; background: var(--panel); }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--line); }
tr:last-child td { border-bottom: none; }
th { background: var(--panel2); color: var(--tx2); font-weight: 600; font-size: 12.5px; white-space: nowrap; }
tbody tr:hover { background: rgba(255,255,255,.02); }
td { font-variant-numeric: tabular-nums; }
.tag {
  display: inline-block; padding: 2px 8px; border-radius: 999px;
  font-size: 12px; font-weight: 600; white-space: nowrap;
}
.tag.red { background: var(--red-bg); color: var(--red); }
.tag.amber { background: var(--amber-bg); color: var(--amber); }
.tag.teal { background: var(--teal-bg); color: var(--teal); }
.tag.blue { background: var(--blue-bg); color: var(--blue); }
.chain { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 16px; }
.step {
  flex: 1 1 160px; background: var(--panel); border: 1px solid var(--line);
  border-radius: 8px; padding: 10px 12px;
}
.step-k { font-size: 11.5px; color: var(--blue); font-weight: 700; }
.step-t { font-size: 14px; font-weight: 700; margin: 2px 0; }
.step-d { font-size: 12.5px; color: var(--tx2); }
.arrow { color: var(--tx3); font-weight: 700; }
.cards { display: grid; gap: 12px; margin-bottom: 16px; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
.card-t { font-weight: 700; margin-bottom: 6px; }
.strike { color: var(--red); text-decoration: line-through; background: var(--red-bg); padding: 2px 6px; border-radius: 4px; }
.fix { border-left: 3px solid var(--teal); background: var(--teal-bg); padding: 8px 12px; border-radius: 6px; margin-top: 8px; font-size: 14px; }
.script {
  background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
  padding: 16px 18px; white-space: pre-wrap; line-height: 1.95; font-size: 14.5px; margin-bottom: 16px;
}
.bullets { margin: 0 0 16px; padding-left: 20px; }
.bullets li { margin: 5px 0; }
.todo { display: grid; gap: 10px; }
.item {
  display: flex; gap: 12px; align-items: flex-start;
  background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
  padding: 14px 16px; cursor: pointer;
}
.item input[type="checkbox"] { margin-top: 4px; width: 16px; height: 16px; accent-color: var(--teal); }
.item.done { opacity: .55; }
.item.done .act { text-decoration: line-through; }
.act { font-weight: 700; font-size: 15px; margin-bottom: 6px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.det { font-size: 13.5px; color: var(--tx2); line-height: 1.7; }
.who {
  display: inline-block; background: var(--blue-bg); color: var(--blue);
  font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; margin-right: 6px;
}
.when {
  display: inline-block; background: var(--amber-bg); color: var(--amber);
  font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; margin-right: 6px;
}
.accept { display: block; margin-top: 4px; color: var(--teal); font-weight: 500; }
footer { margin-top: 42px; padding-top: 14px; border-top: 1px solid var(--line); font-size: 12px; color: var(--tx3); }
@media (max-width: 760px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
  .nav { display: none; }
  h1 { font-size: 24px; }
}
@media print {
  :root {
    --bg: #ffffff; --panel: #ffffff; --panel2: #f4f6f8; --line: #d0d7de;
    --tx: #111827; --tx2: #4b5563; --tx3: #6b7280;
    --red: #b91c1c; --red-bg: #fee2e2; --amber: #b45309; --amber-bg: #fef3c7;
    --teal: #0f766e; --teal-bg: #ccfbf1; --blue: #1d4ed8; --blue-bg: #dbeafe;
  }
  .topbar { display: none; }
  .wrap { padding: 0; max-width: none; }
  .card, .item, .stat, .verdict, .tbl-wrap { break-inside: avoid; }
}
"""


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def strip_handoff_blocks(md_text: str) -> str:
    """自动剥离专岗草稿末尾的 HANDOFF_BLOCK / FACTS_LOCK 内部协作块，避免外泄。"""
    text = re.sub(r"```(?:ya?ml)?\s*\r?\n\s*HANDOFF_BLOCK:[\s\S]*?```", "", md_text)
    text = re.sub(r"```(?:ya?ml)?\s*\r?\n\s*FACTS_LOCK:[\s\S]*?```", "", text)
    text = re.sub(r"(?m)^#{1,4}\s*HANDOFF_BLOCK[\s\S]*$", "", text)
    text = re.sub(r"(?m)^HANDOFF_BLOCK:\s*[\s\S]*$", "", text)
    return text.strip()


def apply_replacements_to_text(text: str, replacements: List[Dict[str, str]]) -> tuple[str, int]:
    """按合规补丁表原地替换文本，返回 (新文本, 命中替换次数)。"""
    applied = 0
    for rep in replacements:
        src = str(rep.get("from", ""))
        dst = str(rep.get("to", ""))
        if src and src in text:
            applied += text.count(src)
            text = text.replace(src, dst)
    return text, applied


def apply_replacements_to_obj(obj: Any, replacements: List[Dict[str, str]]) -> tuple[Any, int]:
    """递归对 JSON 文本字段应用合规补丁表。"""
    if not replacements:
        return obj, 0
    if isinstance(obj, str):
        return apply_replacements_to_text(obj, replacements)
    if isinstance(obj, list):
        total = 0
        out_list = []
        for it in obj:
            new_it, cnt = apply_replacements_to_obj(it, replacements)
            total += cnt
            out_list.append(new_it)
        return out_list, total
    if isinstance(obj, dict):
        total = 0
        out_dict = {}
        for k, v in obj.items():
            if k == "replacements":
                out_dict[k] = v
                continue
            new_v, cnt = apply_replacements_to_obj(v, replacements)
            total += cnt
            out_dict[k] = new_v
        return out_dict, total
    return obj, 0


def format_inline_md(text: str) -> str:
    """轻量行内 Markdown 渲染（转义后支持加粗、删除线、行内代码）。"""
    s = esc(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"~~([^~]+)~~", r'<span class="strike">\1</span>', s)
    return s


def render_markdown(md_text: str) -> str:
    """将专岗 Markdown 分册直接渲染为符合视觉规范的 HTML 片段（支持表格、勾选框、标题、引用、代码块）。"""
    lines = strip_handoff_blocks(md_text).splitlines()
    out: List[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        # Fenced code / script block
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            out.append(f'<div class="script">{esc(chr(10).join(code_lines))}</div>')
            continue

        # Headings (# / ## / ### / ####)
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            out.append(f'<h3 class="subh">{format_inline_md(hm.group(2).strip())}</h3>')
            i += 1
            continue

        # Blockquote -> callout
        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append(f'<div class="callout">{"<br>".join(format_inline_md(q) for q in q_lines)}</div>')
            continue

        # GFM Pipe Table
        if "|" in stripped and i + 1 < n and re.match(r"^\|?[\s:\-|]+\|?$", lines[i + 1].strip()) and "-" in lines[i + 1]:
            def _split_row(r: str) -> List[str]:
                r = r.strip()
                if r.startswith("|"):
                    r = r[1:]
                if r.endswith("|"):
                    r = r[:-1]
                return [c.strip() for c in r.split("|")]

            headers = _split_row(lines[i])
            i += 2
            rows_html = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                cells = _split_row(lines[i])
                tds = "".join(f"<td>{format_inline_md(c)}</td>" for c in cells)
                rows_html.append(f"<tr>{tds}</tr>")
                i += 1
            ths = "".join(f"<th>{format_inline_md(h)}</th>" for h in headers)
            out.append(f'<div class="tbl-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>')
            continue

        # Interactive task checklist (- [ ] / - [x])
        if re.match(r"^[-*]\s+\[[ xX]\]\s+", stripped):
            c_items = []
            idx = 1
            while i < n and re.match(r"^[-*]\s+\[[ xX]\]\s+", lines[i].strip()):
                m = re.match(r"^[-*]\s+\[([ xX])\]\s+(.*)$", lines[i].strip())
                checked = " checked" if m and m.group(1).lower() == "x" else ""
                done_cls = " done" if checked else ""
                body = format_inline_md(m.group(2).strip()) if m else ""
                c_items.append(
                    f'<label class="item{done_cls}">'
                    f'<input type="checkbox"{checked} onchange="this.closest(\'.item\').classList.toggle(\'done\', this.checked)">'
                    f'<div class="body"><div class="act">{idx}. {body}</div></div></label>'
                )
                idx += 1
                i += 1
            out.append(f'<div class="todo">{"".join(c_items)}</div>')
            continue

        # Bullet / ordered list
        if re.match(r"^(?:[-*]|\d+\.)\s+", stripped):
            is_ol = bool(re.match(r"^\d+\.\s+", stripped))
            li_items = []
            pat = r"^\d+\.\s+(.*)$" if is_ol else r"^[-*]\s+(.*)$"
            while i < n and re.match(pat, lines[i].strip()) and not re.match(r"^[-*]\s+\[[ xX]\]\s+", lines[i].strip()):
                m = re.match(pat, lines[i].strip())
                li_items.append(f"<li>{format_inline_md(m.group(1).strip())}</li>")
                i += 1
            tag = "ol" if is_ol else "ul"
            out.append(f'<{tag} class="bullets">{"".join(li_items)}</{tag}>')
            continue

        # Plain paragraph
        p_lines = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", ">", "```", "---"))
            and not re.match(r"^(?:[-*]|\d+\.)\s+", lines[i].strip())
            and not ("|" in lines[i] and i + 1 < n and re.match(r"^\|?[\s:\-|]+\|?$", lines[i + 1].strip()) and "-" in lines[i + 1])
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f'<p class="para">{"<br>".join(format_inline_md(p) for p in p_lines)}</p>')

    return "".join(out)


def load_markdown_file(path_str: str, base_dir: Path | None) -> str:
    p = Path(path_str)
    if not p.is_absolute() and base_dir is not None:
        cand = base_dir / p
        if cand.exists():
            p = cand
    return p.read_text(encoding="utf-8-sig")


def render_cell(cell: Any) -> str:
    if isinstance(cell, dict) and "tag" in cell:
        tone = cell.get("tone", "blue")
        return f'<span class="tag {esc(tone)}">{esc(cell["tag"])}</span>'
    return esc(cell)


def render_block(block: Dict[str, Any], base_dir: Path | None = None, replacements: List[Dict[str, str]] | None = None) -> str:
    btype = block.get("type", "bullets")
    if btype == "markdown":
        md = str(block.get("content") or block.get("text") or "")
        if replacements:
            md, _ = apply_replacements_to_text(md, replacements)
        return render_markdown(md)
    if btype == "markdown_file":
        md = load_markdown_file(str(block.get("path", "")), base_dir)
        if replacements:
            md, _ = apply_replacements_to_text(md, replacements)
        return render_markdown(md)
    if btype == "subheading":
        return f'<h3 class="subh">{esc(block.get("text") or block.get("title") or "")}</h3>'
    if btype == "paragraph":
        return f'<p class="para">{esc(block.get("text", ""))}</p>'
    if btype == "table":
        headers = "".join(f"<th>{esc(h)}</th>" for h in block.get("headers", []))
        rows_html = []
        for row in block.get("rows", []):
            tds = "".join(f"<td>{render_cell(c)}</td>" for c in row)
            rows_html.append(f"<tr>{tds}</tr>")
        return f'<div class="tbl-wrap"><table><thead><tr>{headers}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>'
    if btype == "chain":
        parts = []
        steps = block.get("steps", [])
        for i, st in enumerate(steps):
            parts.append(
                f'<div class="step"><div class="step-k">{esc(st.get("kicker", f"步骤 {i+1}"))}</div>'
                f'<div class="step-t">{esc(st.get("title", ""))}</div>'
                f'<div class="step-d">{esc(st.get("detail", ""))}</div></div>'
            )
            if i < len(steps) - 1:
                parts.append('<span class="arrow">→</span>')
        return f'<div class="chain">{"".join(parts)}</div>'
    if btype == "cards":
        items = []
        for c in block.get("items", []):
            body = []
            if c.get("title"):
                body.append(f'<div class="card-t">{esc(c["title"])}</div>')
            if c.get("bad"):
                body.append(f'<div>原句：<span class="strike">{esc(c["bad"])}</span></div>')
            if c.get("text"):
                body.append(f'<div>{esc(c["text"])}</div>')
            if c.get("fix"):
                body.append(f'<div class="fix"><strong>直接照念：</strong>{esc(c["fix"])}</div>')
            items.append(f'<div class="card">{"".join(body)}</div>')
        return f'<div class="cards">{"".join(items)}</div>'
    if btype == "script":
        return f'<div class="script">{esc(block.get("text", ""))}</div>'
    if btype == "checklist":
        c_items = []
        for idx, it in enumerate(block.get("items", []), 1):
            if isinstance(it, str):
                c_items.append(
                    f'<label class="item"><input type="checkbox" onchange="this.closest(\'.item\').classList.toggle(\'done\', this.checked)">'
                    f'<div class="body"><div class="act">{idx}. {esc(it)}</div></div></label>'
                )
            else:
                tag_html = f'<span class="tag {esc(it.get("tone", "blue"))}">{esc(it["tag"])}</span> ' if it.get("tag") else ""
                title_txt = esc(it.get("title") or it.get("text") or "")
                roles = "".join(f'<span class="who">{esc(r)}</span>' for r in it.get("roles", []))
                when_html = f'<span class="when">{esc(it["when"])}</span>' if it.get("when") else ""
                trigger_html = f'<strong>触发条件：</strong>{esc(it["trigger"])}；' if it.get("trigger") else ""
                action_html = f'<strong>预设动作：</strong>{esc(it["action"])}' if it.get("action") else ""
                detail_txt = esc(it.get("detail", ""))
                det_inner = f'{roles}{when_html}{trigger_html}{action_html}{detail_txt}'
                det_html = f'<div class="det">{det_inner}</div>' if det_inner else ""
                c_items.append(
                    f'<label class="item"><input type="checkbox" onchange="this.closest(\'.item\').classList.toggle(\'done\', this.checked)">'
                    f'<div class="body"><div class="act">{tag_html}{idx}. {title_txt}</div>{det_html}</div></label>'
                )
        return f'<div class="todo">{"".join(c_items)}</div>'
    items = "".join(f"<li>{esc(it)}</li>" for it in block.get("items", []))
    return f'<ul class="bullets">{items}</ul>'


def render_html(data: Dict[str, Any], base_dir: Path | None = None) -> str:
    replacements: List[Dict[str, str]] = data.get("replacements", [])
    if replacements:
        data, _ = apply_replacements_to_obj(data, replacements)
    title = esc(data.get("title", "直播运营诊断报告"))
    eyebrow = esc(data.get("eyebrow", "直播运营报告"))
    status_color = esc(data.get("status_color", "amber"))
    headline = esc(data.get("headline", title))
    hl = data.get("headline_highlight")
    h1_inner = f'{headline}<span class="hl">{esc(hl)}</span>' if hl else headline

    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in data.get("meta_chips", []))

    verdict = data.get("verdict", {})
    v_pts = "".join(
        f'<li><span class="num-badge">{i+1}</span><span>{esc(pt)}</span></li>'
        for i, pt in enumerate(verdict.get("points", []))
    )
    verdict_html = (
        f'<div class="verdict" id="verdict">'
        f'<div class="verdict-kicker">结论先行 · VERDICT</div>'
        f'<div class="verdict-sum">{esc(verdict.get("summary", ""))}</div>'
        f'<ul class="verdict-pts">{v_pts}</ul></div>'
    )

    kpis_html = "".join(
        f'<div class="stat"><div class="stat-l">{esc(k.get("label", ""))}</div>'
        f'<div class="stat-v tone-{esc(k.get("tone", "blue"))}">{esc(k.get("value", ""))}</div>'
        f'<div class="stat-n">{esc(k.get("note", ""))}</div></div>'
        for k in data.get("kpis", [])
    )
    stats_html = f'<div class="stats">{kpis_html}</div>' if kpis_html else ""

    bounds = data.get("boundaries", [])
    bound_html = ""
    if bounds:
        blist = "".join(f"<li>{esc(b)}</li>" for b in bounds)
        bound_html = f'<div class="bound"><div class="bound-t">数据边界与口径声明</div><ul>{blist}</ul></div>'

    nav_links = ['<a href="#verdict">核心结论</a>']
    sec_htmls = []
    sections = data.get("sections", [])
    for idx, sec in enumerate(sections, 1):
        sid = esc(sec.get("id", f"sec-{idx}"))
        nav_label = esc(sec.get("nav", sec.get("title", f"章节{idx}")))
        nav_links.append(f'<a href="#{sid}">{nav_label}</a>')
        note = f'<div class="sec-note">{esc(sec["note"])}</div>' if sec.get("note") else ""
        callout = f'<div class="callout">{esc(sec["callout"])}</div>' if sec.get("callout") else ""
        md_html = ""
        if sec.get("source_md"):
            raw_md = load_markdown_file(str(sec["source_md"]), base_dir)
            if replacements:
                raw_md, _ = apply_replacements_to_text(raw_md, replacements)
            md_html = render_markdown(raw_md)
        blocks = "".join(render_block(b, base_dir=base_dir, replacements=replacements) for b in sec.get("blocks", []))
        sec_htmls.append(
            f'<section id="{sid}"><div class="sec-h"><div class="sec-h-left">'
            f'<span class="sec-no">{idx:02d}</span><h2>{esc(sec.get("title", ""))}</h2></div>{note}</div>'
            f'{callout}{md_html}{blocks}</section>'
        )

    todos = data.get("todos", [])
    todo_sec = ""
    if todos:
        t_idx = len(sections) + 1
        nav_links.append('<a href="#sec-todo">行动清单</a>')
        t_items = []
        for i, td in enumerate(todos, 1):
            roles = "".join(f'<span class="who">{esc(r)}</span>' for r in td.get("roles", []))
            when = f'<span class="when">{esc(td["when"])}</span>' if td.get("when") else ""
            acc = f'<span class="accept">验收：{esc(td["accept"])}</span>' if td.get("accept") else ""
            t_items.append(
                f'<label class="item">'
                f'<input type="checkbox" onchange="this.closest(\'.item\').classList.toggle(\'done\', this.checked)">'
                f'<div class="body"><div class="act">'
                f'<span class="tag {esc(td.get("tone", "amber"))}">{esc(td.get("priority", "重点动作"))}</span>'
                f'<span>{i}. {esc(td.get("action", ""))}</span></div>'
                f'<div class="det">{roles}{when}{esc(td.get("detail", ""))}{acc}</div></div></label>'
            )
        todo_sec = (
            f'<section id="sec-todo"><div class="sec-h"><div class="sec-h-left">'
            f'<span class="sec-no">{t_idx:02d}</span><h2>可执行行动清单</h2></div>'
            f'<div class="sec-note">支持现场逐条勾选验收</div></div>'
            f'<div class="todo">{"".join(t_items)}</div></section>'
        )

    footer = esc(data.get("footer", "直播运营交付报告 · 单文件离线可读 · 支持打印存 PDF"))

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="brand"><span class="dot {status_color}"></span><span>{title}</span></div>
  <nav class="nav">{"".join(nav_links)}</nav>
  <button class="print-btn" onclick="window.print()">打印 / 存 PDF</button>
</header>
<main class="wrap">
  <div class="eyebrow">{eyebrow}</div>
  <h1>{h1_inner}</h1>
  <div class="meta">{chips}</div>
  {verdict_html}
  {stats_html}
  {bound_html}
  {"".join(sec_htmls)}
  {todo_sec}
  <footer>{footer}</footer>
</main>
</body>
</html>
"""


def scan_leaks(content: str) -> List[str]:
    hits = []
    for token in FORBIDDEN_LEAKS:
        if re.search(re.escape(token), content):
            hits.append(token)
    for en_name in FORBIDDEN_ENGLISH_NAMES:
        if re.search(r"\b" + re.escape(en_name) + r"\b", content, flags=re.IGNORECASE):
            hits.append(en_name)
    return hits


def sanitize_leaks(content: str) -> tuple[str, List[str]]:
    """自动清洗残留的子 Agent 姓名与内部编排词，返回 (清洗后文本, 被清洗词列表)。"""
    cleaned: List[str] = []
    for tok, role in SANITIZE_ROLE_MAP.items():
        pat = (r"\b" + re.escape(tok) + r"\b") if tok.isascii() else re.escape(tok)
        flags = re.IGNORECASE if tok.isascii() else 0
        if re.search(pat, content, flags=flags):
            content = re.sub(pat, role, content, flags=flags)
            cleaned.append(tok)
    for tok in ("_drafts/", "_analysis/", "_facts.json", "team-lead", "HANDOFF_BLOCK", "FACTS_LOCK", "CANONICAL_NUMBERS", "delivery_spec", "compliance_patches", "TeamCreate", "SendMessage", "must_assemble_artifacts", "subagent_type"):
        if tok in content:
            content = content.replace(tok, "")
            cleaned.append(tok)
    return content, cleaned


def validate_max_todos(data: Dict[str, Any], max_todos: int) -> List[str]:
    """校验文末行动清单 todos 数量是否超出用户指定的上限。"""
    todos = data.get("todos", [])
    if max_todos > 0 and len(todos) > max_todos:
        return [f"文末行动清单 todos 共有 {len(todos)} 条，超过上限 {max_todos} 条"]
    return []


def render_block_md(block: Dict[str, Any], base_dir: Path | None = None, replacements: List[Dict[str, str]] | None = None) -> str:
    btype = block.get("type", "bullets")
    if btype == "markdown":
        md = str(block.get("content") or block.get("text") or "")
        if replacements:
            md, _ = apply_replacements_to_text(md, replacements)
        return strip_handoff_blocks(md)
    if btype == "markdown_file":
        md = load_markdown_file(str(block.get("path", "")), base_dir)
        if replacements:
            md, _ = apply_replacements_to_text(md, replacements)
        return strip_handoff_blocks(md)
    if btype == "subheading":
        return f"### {block.get('text') or block.get('title') or ''}"
    if btype == "paragraph":
        return str(block.get("text", ""))
    if btype == "table":
        headers = [str(h) for h in block.get("headers", [])]
        if not headers:
            return ""
        lines = [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
        for row in block.get("rows", []):
            cells = [str(c["tag"]) if isinstance(c, dict) and "tag" in c else str(c) for c in row]
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)
    if btype == "chain":
        steps = block.get("steps", [])
        return "\n".join(
            f"{i}. **{st.get('title', '')}**（{st.get('kicker', f'步骤 {i}')}）：{st.get('detail', '')}"
            for i, st in enumerate(steps, 1)
        )
    if btype == "cards":
        parts = []
        for c in block.get("items", []):
            lines = []
            if c.get("title"):
                lines.append(f"**{c['title']}**")
            if c.get("bad"):
                lines.append(f"- 原句：~~{c['bad']}~~")
            if c.get("text"):
                lines.append(f"- 说明：{c['text']}")
            if c.get("fix"):
                lines.append(f"- 直接照念：{c['fix']}")
            parts.append("\n".join(lines))
        return "\n\n".join(parts)
    if btype == "script":
        return f"```text\n{block.get('text', '')}\n```"
    if btype == "checklist":
        lines = []
        for it in block.get("items", []):
            if isinstance(it, str):
                lines.append(f"- [ ] {it}")
            else:
                tag = f"【{it['tag']}】" if it.get("tag") else ""
                title_txt = it.get("title") or it.get("text") or ""
                meta = []
                if it.get("roles"):
                    meta.append("岗位：" + "/".join(str(r) for r in it["roles"]))
                if it.get("when"):
                    meta.append(f"时机：{it['when']}")
                if it.get("trigger"):
                    meta.append(f"触发条件：{it['trigger']}")
                if it.get("action"):
                    meta.append(f"预设动作：{it['action']}")
                if it.get("detail"):
                    meta.append(str(it["detail"]))
                suffix = f"（{'；'.join(meta)}）" if meta else ""
                lines.append(f"- [ ] {tag}{title_txt}{suffix}")
        return "\n".join(lines)
    return "\n".join(f"- {it}" for it in block.get("items", []))


def render_markdown_report(data: Dict[str, Any], base_dir: Path | None = None) -> str:
    """将轻 JSON + source_md 渲染为单文件 Markdown 交付物（遵从用户显式 Markdown 指令）。"""
    replacements: List[Dict[str, str]] = data.get("replacements", [])
    if replacements:
        data, _ = apply_replacements_to_obj(data, replacements)
    parts: List[str] = []
    title = str(data.get("title", "直播运营诊断报告"))
    headline = str(data.get("headline", title))
    hl = data.get("headline_highlight")
    full_h1 = f"{headline}{hl}" if hl else headline
    parts.append(f"# {full_h1}")

    meta_bits = []
    if data.get("eyebrow"):
        meta_bits.append(str(data["eyebrow"]))
    meta_bits.extend(str(c) for c in data.get("meta_chips", []))
    if meta_bits:
        parts.append("> " + " ｜ ".join(meta_bits))

    verdict = data.get("verdict", {})
    if verdict.get("summary") or verdict.get("points"):
        v_lines = ["## 核心结论"]
        if verdict.get("summary"):
            v_lines.append(f"\n**{verdict['summary']}**\n")
        for i, pt in enumerate(verdict.get("points", []), 1):
            v_lines.append(f"{i}. {pt}")
        parts.append("\n".join(v_lines))

    kpis = data.get("kpis", [])
    if kpis:
        k_lines = ["## 核心指标速览", "", "| 指标 | 数值 | 说明 |", "| --- | --- | --- |"]
        for k in kpis:
            k_lines.append(f"| {k.get('label', '')} | **{k.get('value', '')}** | {k.get('note', '')} |")
        parts.append("\n".join(k_lines))

    bounds = data.get("boundaries", [])
    if bounds:
        b_lines = ["## 数据边界与口径声明", ""]
        b_lines.extend(f"- {b}" for b in bounds)
        parts.append("\n".join(b_lines))

    sections = data.get("sections", [])
    for idx, sec in enumerate(sections, 1):
        sec_parts = [f"## {idx:02d}. {sec.get('title', '')}"]
        if sec.get("callout"):
            sec_parts.append(f"> {sec['callout']}")
        if sec.get("source_md"):
            raw_md = load_markdown_file(str(sec["source_md"]), base_dir)
            if replacements:
                raw_md, _ = apply_replacements_to_text(raw_md, replacements)
            cleaned_md = strip_handoff_blocks(raw_md)
            if cleaned_md:
                sec_parts.append(cleaned_md)
        for blk in sec.get("blocks", []):
            rendered_blk = render_block_md(blk, base_dir=base_dir, replacements=replacements)
            if rendered_blk:
                sec_parts.append(rendered_blk)
        parts.append("\n\n".join(sec_parts))

    todos = data.get("todos", [])
    if todos:
        t_idx = len(sections) + 1
        t_lines = [f"## {t_idx:02d}. 可执行行动清单", ""]
        for i, td in enumerate(todos, 1):
            roles = "/".join(str(r) for r in td.get("roles", []))
            when = f" ｜ {td['when']}" if td.get("when") else ""
            acc = f" ｜ 验收：{td['accept']}" if td.get("accept") else ""
            prio = td.get("priority", "重点动作")
            t_lines.append(
                f"- [ ] **[{prio}] {i}. {td.get('action', '')}**（{roles}{when}）：{td.get('detail', '')}{acc}"
            )
        parts.append("\n".join(t_lines))

    if data.get("footer"):
        parts.append(f"---\n*{data['footer']}*")

    return "\n\n".join(p for p in parts if p).strip() + "\n"


def validate_field_execution_pack(data: Dict[str, Any], rendered_html: str = "", rendered_md: str = "") -> List[str]:
    """通用校验最终交付是否已汇编可勾选的现场执行包（兼容 HTML checklist 与 Markdown `- [ ]` 任务列表，不绑死单一话术词）。"""
    has_json_checklist = any(
        blk.get("type") == "checklist" and bool(blk.get("items"))
        for sec in data.get("sections", [])
        for blk in sec.get("blocks", [])
    )
    if has_json_checklist:
        return []
    if rendered_html:
        # Check only inside <main> excluding #sec-todo (avoid matching CSS input[type="checkbox"])
        main_m = re.search(r"<main\b[\s\S]*?</main>", rendered_html)
        body_area = main_m.group(0) if main_m else rendered_html
        body_without_todo = re.sub(r'<section id="sec-todo">[\s\S]*?</section>', "", body_area)
        if '<input type="checkbox"' in body_without_todo:
            return []
    if rendered_md:
        # Exclude trailing action-list section if present
        body_without_todo = re.split(r"(?m)^##\s+\d+\.\s+可执行行动清单\b", rendered_md, maxsplit=1)[0]
        if re.search(r"(?m)^[-*]\s+\[[ xX]\]\s+", body_without_todo):
            return []
    return ["缺少现场执行包可勾选条目（请在对应章节使用 checklist 区块或 Markdown `- [ ]` 勾选列表）"]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="零依赖单文件报告渲染与终局校验器（支持 HTML/Markdown 自动拼装、补丁替换与泄漏扫描）")
    parser.add_argument("--input", "-i", help="输入结构化 JSON 路径")
    parser.add_argument("--output", "-o", help="输出单文件路径（.md 自动渲染 Markdown，.html 渲染单文件 HTML）")
    parser.add_argument(
        "--format",
        choices=["auto", "html", "md"],
        default="auto",
        help="输出格式：auto 按 --output 后缀自动识别（.md/.markdown -> md，其余 -> html）",
    )
    parser.add_argument(
        "--verify-file",
        help="独立校验/脱敏已落盘的单个交付文件（.md 或 .html），通过后打印 [DELIVERED] 供交付登记",
    )
    parser.add_argument("--schema", action="store_true", help="打印输入 JSON 示例结构")
    parser.add_argument(
        "--require-field-pack",
        action="store_true",
        help="校验最终交付正文已包含可勾选的现场执行包（兼容 JSON checklist 与 Markdown `- [ ]`）",
    )
    parser.add_argument(
        "--max-todos",
        type=int,
        default=0,
        help="可选：校验文末 todos 条数不超过指定上限（如 --max-todos 5）",
    )
    parser.add_argument(
        "--auto-sanitize",
        action="store_true",
        help="可选：自动将残留的子 Agent 姓名替换为真实岗位并清理内部编排词，确保终局原子落盘不阻塞",
    )
    parser.add_argument(
        "--delivery-lock",
        action="store_true",
        help="交付锁定模式：强制自动脱敏、超限 todos 自动裁切、非致命门禁降级为 [WARN]，确保最终文件必落盘并返回 exit 0",
    )
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(SAMPLE_SCHEMA, ensure_ascii=False, indent=2))
        return 0

    if args.verify_file:
        vf = Path(args.verify_file)
        if not vf.exists():
            print(f"[BLOCKED] 待校验交付文件不存在：{vf}", file=sys.stderr)
            return 2
        content = vf.read_text(encoding="utf-8-sig")
        is_md = vf.suffix.lower() in (".md", ".markdown")
        if is_md:
            content = strip_handoff_blocks(content) + "\n"
        warnings: List[str] = []
        field_pack_status = "SKIP"
        if args.require_field_pack:
            missing = validate_field_execution_pack(
                {},
                rendered_html="" if is_md else content,
                rendered_md=content if is_md else "",
            )
            if missing:
                if args.delivery_lock:
                    field_pack_status = "WARN"
                    warnings.extend(missing)
                    print(f"[WARN] 交付锁定模式降级放行（现场执行包）：{'; '.join(missing)}", file=sys.stderr)
                else:
                    print(f"[BLOCKED] 现场执行包校验未通过：{'; '.join(missing)}", file=sys.stderr)
                    return 3
            else:
                field_pack_status = "PASS"
        leaks = scan_leaks(content)
        sanitized_tokens: List[str] = []
        if leaks and (args.auto_sanitize or args.delivery_lock):
            content, sanitized_tokens = sanitize_leaks(content)
            leaks = scan_leaks(content)
        if leaks:
            print(
                f"[BLOCKED] 检测到内部子 Agent 信息外泄：{', '.join(leaks)}\n"
                f"[FIX] 请加 --auto-sanitize 重跑校验，或清理上述词条后重跑。",
                file=sys.stderr,
            )
            return 2
        out_bytes = content.encode("utf-8")
        if sanitized_tokens or is_md:
            vf.write_bytes(out_bytes)
        fmt = "md" if is_md else "html"
        san_note = f" sanitized={len(sanitized_tokens)}" if sanitized_tokens else ""
        lock_note = " mode=delivery-lock" if args.delivery_lock else ""
        warn_note = f" warnings={len(warnings)}" if warnings else ""
        print(
            f"[DELIVERED] path={vf.resolve()} format={fmt} bytes={len(out_bytes)} "
            f"leaks=0 field_pack={field_pack_status}{san_note}{lock_note}{warn_note}"
        )
        return 0

    if not args.input or not args.output:
        parser.error("请提供 --input 与 --output，或使用 --verify-file / --schema")

    in_path = Path(args.input)
    out_path = Path(args.output)
    fmt = args.format
    if fmt == "auto":
        fmt = "md" if out_path.suffix.lower() in (".md", ".markdown") else "html"

    data = json.loads(in_path.read_text(encoding="utf-8-sig"))
    warnings = []
    if args.max_todos > 0:
        todo_errs = validate_max_todos(data, args.max_todos)
        if todo_errs:
            if args.delivery_lock:
                orig_n = len(data.get("todos", []))
                data["todos"] = data.get("todos", [])[: args.max_todos]
                msg = f"交付锁定模式自动裁切 todos：{orig_n} -> {args.max_todos}"
                warnings.append(msg)
                print(f"[WARN] {msg}", file=sys.stderr)
            else:
                print(
                    f"[BLOCKED] 行动清单条数上限校验未通过，已中止写入：{'; '.join(todo_errs)}\n"
                    f"[FIX] 请直接裁剪输入 JSON ({args.input}) 的 todos 数组后重跑本脚本（或加 --delivery-lock 强制落盘），严禁改用手写分片。",
                    file=sys.stderr,
                )
                return 4

    out_text = (
        render_markdown_report(data, base_dir=in_path.parent)
        if fmt == "md"
        else render_html(data, base_dir=in_path.parent)
    )
    field_pack_status = "SKIP"
    if args.require_field_pack:
        missing = validate_field_execution_pack(
            data,
            rendered_html="" if fmt == "md" else out_text,
            rendered_md=out_text if fmt == "md" else "",
        )
        if missing:
            if args.delivery_lock:
                field_pack_status = "WARN"
                warnings.extend(missing)
                print(f"[WARN] 交付锁定模式降级放行（现场执行包）：{'; '.join(missing)}", file=sys.stderr)
            else:
                print(
                    f"[BLOCKED] 现场执行包校验未通过，已中止写入：{'; '.join(missing)}\n"
                    f"[FIX] 请在对应章节加入 source_md（含 `- [ ]` 勾选列表）或 checklist 区块后重跑本脚本（或加 --delivery-lock 强制落盘），严禁改用手写分片。",
                    file=sys.stderr,
                )
                return 3
        else:
            field_pack_status = "PASS"

    leaks = scan_leaks(out_text)
    sanitized_tokens = []
    if leaks:
        if args.auto_sanitize or args.delivery_lock:
            out_text, sanitized_tokens = sanitize_leaks(out_text)
            leaks = scan_leaks(out_text)
        if leaks:
            print(
                f"[BLOCKED] 检测到内部子 Agent 信息外泄，已中止写入：{', '.join(leaks)}\n"
                f"[FIX] 请清理输入 JSON/分册中的上述词条（或加 --auto-sanitize）后重跑本脚本，严禁改用手写分片。",
                file=sys.stderr,
            )
            return 2

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_bytes = out_text.encode("utf-8")
    out_path.write_bytes(out_bytes)
    san_note = f" sanitized={len(sanitized_tokens)}" if sanitized_tokens else ""
    lock_note = " mode=delivery-lock" if args.delivery_lock else ""
    warn_note = f" warnings={len(warnings)}" if warnings else ""
    print(
        f"[DELIVERED] path={out_path.resolve()} format={fmt} bytes={len(out_bytes)} "
        f"sections={len(data.get('sections', []))} todos={len(data.get('todos', []))} "
        f"leaks=0 field_pack={field_pack_status}{san_note}{lock_note}{warn_note}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
