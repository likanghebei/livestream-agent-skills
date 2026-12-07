#!/usr/bin/env python3
"""零依赖单文件 HTML 报告渲染器（Python 3.8+）。

严格对齐 skills/livestream-ops/references/html-report-spec.md 全部 6 项视觉与口径规范：
1. 零子 Agent 外泄自动扫描（拦截 9 个内部姓名与 Agent ID）
2. 首屏黄金三件套（结论先行拆点卡 + 4 格 KPI 墙 + 默认独立数据边界框，传 `"boundaries": []` 自动隐藏）
3. 顶部粘性导航条（Sticky Topbar）+ 打印/存 PDF 按钮 + 编号章节头
4. 去竖线高扫视度表格（.tbl-wrap）、语义色标胶囊（.tag）与章节内可勾选点检/触发卡（`checklist` block）
5. 可勾选纯岗位行动清单（.todo > .item）
6. 单文件自包含（无外链 CDN）+ @media print 白底打印样式 + 移动端自适应

用法：
  python render_html_report.py --input report.json --output report.html
  python render_html_report.py --input report.json --output report.html --require-field-pack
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
    "must_assemble_artifacts",
    "subagent_type",
    "小李",
]

FORBIDDEN_ENGLISH_NAMES = [
    "Li Kang", "Li Feng", "Li Lin", "Li Tao", "Li Yue",
    "Li Chen", "Li Zheng", "Li Hang", "Li Rui",
]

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


def render_cell(cell: Any) -> str:
    if isinstance(cell, dict) and "tag" in cell:
        tone = cell.get("tone", "blue")
        return f'<span class="tag {esc(tone)}">{esc(cell["tag"])}</span>'
    return esc(cell)


def render_block(block: Dict[str, Any]) -> str:
    btype = block.get("type", "bullets")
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


def render_html(data: Dict[str, Any]) -> str:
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
        blocks = "".join(render_block(b) for b in sec.get("blocks", []))
        sec_htmls.append(
            f'<section id="{sid}"><div class="sec-h"><div class="sec-h-left">'
            f'<span class="sec-no">{idx:02d}</span><h2>{esc(sec.get("title", ""))}</h2></div>{note}</div>'
            f'{callout}{blocks}</section>'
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


def validate_max_todos(data: Dict[str, Any], max_todos: int) -> List[str]:
    """校验文末行动清单 todos 数量是否超出用户指定的上限。"""
    todos = data.get("todos", [])
    if max_todos > 0 and len(todos) > max_todos:
        return [f"文末行动清单 todos 共有 {len(todos)} 条，超过上限 {max_todos} 条"]
    return []


def validate_field_execution_pack(data: Dict[str, Any]) -> List[str]:
    """校验最终交付 JSON 是否完整汇编现场执行包勾选触发卡及三项必落地合规条款。"""
    missing: List[str] = []
    checklist_blocks: List[Dict[str, Any]] = []
    paired_trigger_actions = 0
    checklist_corpus_parts: List[str] = []

    for sec in data.get("sections", []):
        for blk in sec.get("blocks", []):
            if blk.get("type") == "checklist":
                checklist_blocks.append(blk)
                for it in blk.get("items", []):
                    if isinstance(it, dict):
                        if str(it.get("trigger", "")).strip() and str(it.get("action", "")).strip():
                            paired_trigger_actions += 1
                        checklist_corpus_parts.append(json.dumps(it, ensure_ascii=False))
                    else:
                        checklist_corpus_parts.append(str(it))

    if not checklist_blocks:
        missing.append("缺少现场执行包 checklist 勾选区块（sections[].blocks[type='checklist']）")
        return missing

    if paired_trigger_actions == 0:
        missing.append("缺少带 trigger 与 action 成对绑定的盯盘救场触发卡条目")

    corpus = "\n".join(checklist_corpus_parts)
    if not re.search(r"预设动作|预设救场", corpus):
        missing.append("未落地合规条款：掉量救场只动预设动作")
    if not re.search(r"真实可售|分批播报|真实库存", corpus):
        missing.append("未落地合规条款：库存按真实可售分批播报")
    if not re.search(r"15\s*分钟", corpus):
        missing.append("未落地合规条款：每 15 分钟盯盘阈值与救场动作成对")

    return missing


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="零依赖单文件 HTML 报告渲染器")
    parser.add_argument("--input", "-i", help="输入结构化 JSON 路径")
    parser.add_argument("--output", "-o", help="输出单文件 HTML 路径")
    parser.add_argument("--schema", action="store_true", help="打印输入 JSON 示例结构")
    parser.add_argument(
        "--require-field-pack",
        action="store_true",
        help="强制校验最终交付已汇编现场执行包勾选触发卡及三项合规条款",
    )
    parser.add_argument(
        "--max-todos",
        type=int,
        default=0,
        help="可选：校验文末 todos 条数不超过指定上限（如 --max-todos 5）",
    )
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(SAMPLE_SCHEMA, ensure_ascii=False, indent=2))
        return 0

    if not args.input or not args.output:
        parser.error("请提供 --input 与 --output，或使用 --schema 查看 JSON 结构")

    data = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    if args.require_field_pack:
        missing = validate_field_execution_pack(data)
        if missing:
            print(
                f"[BLOCKED] 现场执行包强制汇编校验未通过，已中止写入：{'; '.join(missing)}",
                file=sys.stderr,
            )
            return 3
    if args.max_todos > 0:
        todo_errs = validate_max_todos(data, args.max_todos)
        if todo_errs:
            print(
                f"[BLOCKED] 行动清单条数上限校验未通过，已中止写入：{'; '.join(todo_errs)}",
                file=sys.stderr,
            )
            return 4
    out_html = render_html(data)
    leaks = scan_leaks(out_html)
    if leaks:
        print(f"[BLOCKED] 检测到内部子 Agent 信息外泄，已中止写入：{', '.join(leaks)}", file=sys.stderr)
        return 2

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    print(f"[OK] HTML 报告已生成并通过零外泄扫描：{out_path} ({len(out_html)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
