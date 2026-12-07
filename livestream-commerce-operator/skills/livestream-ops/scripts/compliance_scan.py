#!/usr/bin/env python3
"""
Livestream Script & Clip Compliance Scanner (v3.0.0)
Zero external dependencies (Python 3 standard library only).
"""

import argparse
import json
import re
import sys
from typing import Dict, Any, List, Tuple


RULES: List[Dict[str, Any]] = [
    {
        "id": "ULTRA_LOW_PRICE",
        "category": "超低价诱导 / 价格欺诈",
        "severity": "CRITICAL",
        "patterns": [
            r"[一二三四五六七八九十1-9]块[钱]?(?:要不要|拿走|带走|抢)",
            r"改[成]?(?:一|二|三|四|五|1|2|3|5|9\.9)块",
            r"跟不要钱似的|白送|赔钱卖|亏本清仓|血亏|跳楼价",
        ],
        "suggestion": "绑定具体链接与规格报真实活动价，如「1号链接这款6斤冬被今天活动价XX元，限量XX单，拍完恢复日常价」。",
    },
    {
        "id": "ELDERLY_TARGETING",
        "category": "针对老年/特定年龄人群筛选",
        "severity": "CRITICAL",
        "patterns": [
            r"(?:只给|专给|仅限).{0,6}(?:[45678][05]岁|[四五六七八]十[五]?岁|老人|老年人|中老年|叔叔阿姨|大爷大妈)",
            r"年轻人别抢|小姑娘别拍|只卖给(?:老人|中老年|五十岁|六十岁)",
        ],
        "suggestion": "删除所有年龄/性别销售筛选表述，改为「有需要的朋友直接看1号链接规格下单」。",
    },
    {
        "id": "MEDICAL_EFFICACY",
        "category": "医疗术语 / 功效断言",
        "severity": "HIGH",
        "patterns": [
            r"治好|根治|断根|消炎|抗癌|降血糖|降血压|治糖尿病|替代药|医院推荐|处方级|疗程见效",
            r"(?:三天|当天|7天|七天|一周|立竿见影).{0,4}(?:见效|美白|祛斑|去皱|瘦|淡斑|生发)",
            r"永不反弹|无任何副作用|100%有效|包治|矫正脚型|酸性水转碱性水",
        ],
        "suggestion": "严禁涉医或功效承诺，改为描述客观成分、工艺与正常使用的体感体验（特殊化妆品须有特证且不超范围）。",
    },
    {
        "id": "SUPERLATIVE",
        "category": "广告法极限词 / 绝对化用语",
        "severity": "HIGH",
        "patterns": [
            r"全网最低|史上最低|史无前例|绝无仅有|国家级|世界级|最高级|第一品牌|销量第一|唯一",
            r"零风险|绝对有效|一定瘦|保证通过|闭眼入|顶级品质",
        ],
        "suggestion": "删除极限词与绝对化表达，改为可验证的具体表述（如「今天直播间到手价」「本场活动价」）。",
    },
    {
        "id": "FAKE_PRICE_COMPARE",
        "category": "虚构原价 / 模糊价格表述",
        "severity": "HIGH",
        "patterns": [
            r"(?:线下|专柜|商场|实体店).{0,4}(?:卖|要|原价)\d+",
            r"批发价(?:带回家|拿走)|出厂价拿走",
        ],
        "suggestion": "改用「成本拆分法」与「价格+规格绑定」，不与无法举证历史成交记录的线下/专柜价对比。",
    },
    {
        "id": "FAKE_SCARCITY_VIEWERS",
        "category": "虚构在线人数 / 虚假稀缺恐吓",
        "severity": "MEDIUM_HIGH",
        "patterns": [
            r"直播间[一二三四五六七八九十\d]+万多人",
            r"最后[一二两123]件.{0,6}(?:以后不做了|绝版|再也没有)",
            r"往后只会越来越贵|马上涨价|不买就亏|再不抢就没了|老板.{0,8}再多送",
        ],
        "suggestion": "不虚报人数、不演戏加库存，按后台真实可售库存与真实活动截止时间平实播报。",
    },
    {
        "id": "INDUCED_INTERACTION",
        "category": "诱导互动刷屏",
        "severity": "MEDIUM",
        "patterns": [
            r"打(?:三个|3个)?[1-9五一].{0,4}(?:报名|领|给价|才发)",
            r"扣[1-9].{0,4}(?:给价|降价|发福利|才能买)",
            r"不点赞不发货|点赞(?:到|过)[一1]万发红包|关注到\d+人发红包",
        ],
        "suggestion": "改为自愿互动与平台合规福袋/优惠券工具，不将点赞、评论或关注与价格/发货强绑定。",
    },
    {
        "id": "EVASION_TACTIC",
        "category": "恶意规避审核（谐音/拆词/AABB）",
        "severity": "HIGH",
        "patterns": [
            r"美什么白|美-白|美美白白|祛什么斑|瘦什么身",
            r"\d+(?:\.\d+)?\s*米(?:带走|拿走|秒杀|抢|到手|直接拍)",
        ],
        "suggestion": "严禁拼音、拆词、AABB叠词或谐音代称避审（识别后从重处罚），直接做合规语义改述。",
    },
    {
        "id": "MATERIAL_FRAUD_OR_OFFSITE",
        "category": "自创材质名 / 站外导流",
        "severity": "HIGH",
        "patterns": [
            r"羽绒棉",
            r"加我?微信|私下转账|支付宝转账|扫(?:一下)?二维码领",
        ],
        "suggestion": "使用国家标准材质名并确保与商详检测报告一致；严禁任何形式的站外交易或微信号引导。",
    },
]

CATEGORY_REQUIRED_FIELDS: Dict[str, List[Tuple[str, str]]] = {
    "home_textile": [
        ("面料成分", r"棉|麻|丝|聚酯|涤纶|天丝|面料|成分"),
        ("填充物/克重", r"填充|克重|\d+\s*[斤g克]"),
        ("执行标准", r"GB/T|GB\s*\d+|执行标准"),
        ("安全类别", r"[ABC]类|安全类别"),
        ("洗护方式", r"水洗|机洗|手洗|干洗|洗护"),
    ],
    "apparel": [
        ("面料成分", r"棉|麻|羊毛|羊绒|涤纶|氨纶|面料|成分"),
        ("版型/尺码", r"版型|尺码|码数|均码|[SMLX]{1,3}码"),
        ("洗涤方式", r"水洗|机洗|手洗|干洗|洗涤"),
    ],
    "food": [
        ("配料表", r"配料|原料|成分"),
        ("净含量", r"净含量|\d+\s*[g克ml毫升斤]"),
        ("保质期", r"保质期|\d+\s*[天月年]"),
        ("储存条件", r"常温|冷藏|冷冻|阴凉|避光|储存"),
    ],
    "beauty": [
        ("核心成分", r"成分|烟酰胺|玻尿酸|维C|神经酰胺|植物提取"),
        ("适用肤质", r"干皮|油皮|混油|敏感肌|肤质|所有肌肤"),
        ("使用方法", r"早晚|涂抹|洁面后|使用|步骤"),
    ],
}


def scan_text(text: str, category: str) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    hit_ids = set()

    for rule in RULES:
        matches = []
        for pat in rule["patterns"]:
            for m in re.finditer(pat, text):
                matches.append(m.group(0))
        if matches:
            unique_matches = list(dict.fromkeys(matches))
            hit_ids.add(rule["id"])
            findings.append(
                {
                    "rule_id": rule["id"],
                    "category": rule["category"],
                    "severity": rule["severity"],
                    "matches": unique_matches,
                    "suggestion": rule["suggestion"],
                }
            )

    severity_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM_HIGH": 2, "MEDIUM": 3}
    findings.sort(key=lambda x: severity_rank.get(x["severity"], 99))

    combo_alerts = []
    if "ULTRA_LOW_PRICE" in hit_ids and "ELDERLY_TARGETING" in hit_ids:
        combo_alerts.append(
            "【最高危死亡组合】同时命中「超低价诱导」+「针对老年人群定向」，机审+人审触发重罚/封播概率极高，必须彻底重写！"
        )

    missing_fields = []
    if category in CATEGORY_REQUIRED_FIELDS:
        for field_name, pat in CATEGORY_REQUIRED_FIELDS[category]:
            if not re.search(pat, text):
                missing_fields.append(field_name)

    overall_status = "PASS"
    if combo_alerts or any(f["severity"] == "CRITICAL" for f in findings):
        overall_status = "CRITICAL_BLOCK"
    elif any(f["severity"] in ("HIGH", "MEDIUM_HIGH") for f in findings):
        overall_status = "HIGH_RISK"
    elif findings or missing_fields:
        overall_status = "WARN_NEEDS_FIX"

    return {
        "overall_status": overall_status,
        "category_checked": category,
        "combo_alerts": combo_alerts,
        "findings_count": len(findings),
        "findings": findings,
        "missing_required_fields": missing_fields,
    }


def render_markdown(res: Dict[str, Any]) -> str:
    status_label = {
        "PASS": "通过（未检出已知高危违禁项）",
        "WARN_NEEDS_FIX": "需补充/微调",
        "HIGH_RISK": "高风险（开播前必须改写）",
        "CRITICAL_BLOCK": "极高危阻断（禁止直接口播/投放）",
    }[res["overall_status"]]

    lines = [
        "# 直播话术合规扫描报告（compliance_scan.py）",
        "",
        f"- 综合判定：**{status_label}**",
        f"- 命中违规类别数：`{res['findings_count']}` ｜ 类目核验：`{res['category_checked']}`",
        "",
    ]

    if res["combo_alerts"]:
        lines.append("## 最高危组合预警")
        for alert in res["combo_alerts"]:
            lines.append(f"- {alert}")
        lines.append("")

    if res["findings"]:
        lines.extend(
            [
                "## 违规命中明细",
                "",
                "| 风险等级 | 违规类别 | 命中原文 | 合规改述方向 |",
                "|---|---|---|---|",
            ]
        )
        for f in res["findings"]:
            ms = "、".join(f"「{m}」" for m in f["matches"])
            lines.append(f"| {f['severity']} | {f['category']} | {ms} | {f['suggestion']} |")
        lines.append("")

    if res["missing_required_fields"]:
        lines.extend(
            [
                "## 类目必讲信息缺失提醒",
                "",
                f"- 当前文本未检出以下必讲要素：**{'、'.join(res['missing_required_fields'])}**，请补充进手卡与口播。",
                "",
            ]
        )

    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Scan livestream script/clip text for compliance risks.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", type=str, help="待扫描话术文本")
    group.add_argument("--file", type=str, help="待扫描文本文件路径（UTF-8）")
    parser.add_argument(
        "--category",
        choices=["general", "home_textile", "apparel", "food", "beauty"],
        default="general",
        help="类目必讲信息核验（默认 general）",
    )
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="输出格式")

    args = parser.parse_args()
    if args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            content = fh.read()
    else:
        content = args.text

    res = scan_text(content, args.category)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
