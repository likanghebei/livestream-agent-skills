#!/usr/bin/env python3
"""
Livestream Commerce Deterministic ROI, Break-Even & Inventory Calculator (v3.0.0)
Zero external dependencies (Python 3 standard library only).
"""

import argparse
import json
import math
import sys
from typing import Dict, Any, List, Optional


def ceil_or_inf(numerator: float, denominator: float) -> Optional[int]:
    if denominator <= 0:
        return None
    return math.ceil(numerator / denominator)


def calc_scenario(
    name: str,
    aov: float,
    daily_orders: float,
    days: int,
    gross_margin: float,
    return_rate: float,
    return_loss_ratio: float,
    daily_ad_spend: float,
    monthly_fixed_cost: float,
    extra_fee_rate: float,
) -> Dict[str, Any]:
    monthly_gmv = aov * daily_orders * days
    monthly_gross = monthly_gmv * gross_margin
    monthly_return_loss = monthly_gmv * return_rate * return_loss_ratio
    monthly_extra_fees = monthly_gmv * extra_fee_rate
    monthly_ad = daily_ad_spend * days
    net_profit = (
        monthly_gross
        - monthly_return_loss
        - monthly_extra_fees
        - monthly_ad
        - monthly_fixed_cost
    )
    net_margin = (net_profit / monthly_gmv) if monthly_gmv > 0 else 0.0
    operating_roi = (monthly_gmv / monthly_ad) if monthly_ad > 0 else None
    max_ad_spend = (
        monthly_gross - monthly_return_loss - monthly_extra_fees - monthly_fixed_cost
    )

    if net_profit < 0:
        status = "RED_LOSS"
    elif net_margin < 0.10:
        status = "YELLOW_WARN"
    else:
        status = "GREEN_OK"

    return {
        "scenario": name,
        "daily_orders": daily_orders,
        "daily_ad_spend": round(daily_ad_spend, 2),
        "monthly_gmv": round(monthly_gmv, 2),
        "monthly_gross_profit": round(monthly_gross, 2),
        "monthly_return_loss": round(monthly_return_loss, 2),
        "monthly_extra_fees": round(monthly_extra_fees, 2),
        "monthly_ad_spend": round(monthly_ad, 2),
        "net_profit": round(net_profit, 2),
        "net_margin_pct": round(net_margin * 100, 2),
        "operating_roi": round(operating_roi, 2) if operating_roi is not None else None,
        "max_affordable_monthly_ad": round(max_ad_spend, 2),
        "recommended_safe_monthly_ad_60_70pct": [
            round(max(0.0, max_ad_spend * 0.60), 2),
            round(max(0.0, max_ad_spend * 0.70), 2),
        ],
        "status": status,
    }


def stock_alert(days_left: float) -> str:
    if days_left < 7:
        return "RED_CRITICAL"
    if days_left < 12:
        return "YELLOW_WARN"
    return "GREEN_OK"


def build_report(args: argparse.Namespace) -> Dict[str, Any]:
    aov = args.aov
    daily_orders = args.daily_orders
    days = args.days
    gm = args.gross_margin
    rr = args.return_rate
    rlr = args.return_loss_ratio
    daily_ad = args.daily_ad_spend
    fixed = args.monthly_fixed_cost
    pf = args.platform_fee
    hc = args.host_commission
    sf = args.shipping_fee

    base_monthly_gmv = aov * daily_orders * days
    base_monthly_ad = daily_ad * days
    ad_ratio = (base_monthly_ad / base_monthly_gmv) if base_monthly_gmv > 0 else 0.0

    effective_margin_no_fee = gm - rr * rlr

    # Six break-even daily order thresholds
    unit_prop_1 = aov * (effective_margin_no_fee - ad_ratio)
    unit_fix_2 = aov * effective_margin_no_fee
    unit_prop_3 = aov * (effective_margin_no_fee - ad_ratio - (pf + hc))
    unit_fix_4 = aov * (effective_margin_no_fee - (pf + hc))
    unit_prop_5 = aov * (effective_margin_no_fee - ad_ratio - (pf + hc + sf))
    unit_fix_6 = aov * (effective_margin_no_fee - (pf + hc + sf))

    break_even = [
        {
            "id": 1,
            "name": "比例口径（日常看板）",
            "assumption": f"投放占 GMV 固定 {ad_ratio*100:.1f}%，不含三项扣费",
            "unit_contribution": round(unit_prop_1, 2),
            "daily_orders": ceil_or_inf(fixed, unit_prop_1 * days),
        },
        {
            "id": 2,
            "name": "固定口径（预算审批）",
            "assumption": f"日投放 {daily_ad:,.0f} 元锁死，不含三项扣费",
            "unit_contribution": round(unit_fix_2, 2),
            "daily_orders": ceil_or_inf(fixed + base_monthly_ad, unit_fix_2 * days),
        },
        {
            "id": 3,
            "name": f"比例 + 平台{pf*100:.0f}% + 提成{hc*100:.0f}%",
            "assumption": "投放等比缩放，计入平台与提成",
            "unit_contribution": round(unit_prop_3, 2),
            "daily_orders": ceil_or_inf(fixed, unit_prop_3 * days),
        },
        {
            "id": 4,
            "name": f"固定 + 平台{pf*100:.0f}% + 提成{hc*100:.0f}%",
            "assumption": "投放锁死，计入平台与提成",
            "unit_contribution": round(unit_fix_4, 2),
            "daily_orders": ceil_or_inf(fixed + base_monthly_ad, unit_fix_4 * days),
        },
        {
            "id": 5,
            "name": f"最严比例（+{pf*100:.0f}%+{hc*100:.0f}%+{sf*100:.0f}%）",
            "assumption": "投放等比缩放，计入全部三项扣费（对外汇报压力测试）",
            "unit_contribution": round(unit_prop_5, 2),
            "daily_orders": ceil_or_inf(fixed, unit_prop_5 * days),
        },
        {
            "id": 6,
            "name": f"最严固定（+{pf*100:.0f}%+{hc*100:.0f}%+{sf*100:.0f}%）",
            "assumption": "投放锁死，计入全部三项扣费（极端兜底底线）",
            "unit_contribution": round(unit_fix_6, 2),
            "daily_orders": ceil_or_inf(fixed + base_monthly_ad, unit_fix_6 * days),
        },
    ]

    # Five scenarios
    cons_orders = round(daily_orders * 0.5)
    cons_ad = round(daily_ad * (3000 / 4600), 2) if daily_ad > 0 else 0.0
    opt_orders = round(daily_orders * 1.75)
    opt_ad = round(daily_ad * (6500 / 4600), 2) if daily_ad > 0 else 0.0

    scenarios = [
        calc_scenario("① 保守（0.5x单量）", aov, cons_orders, days, gm, rr, rlr, cons_ad, fixed, 0.0),
        calc_scenario("② 基准", aov, daily_orders, days, gm, rr, rlr, daily_ad, fixed, 0.0),
        calc_scenario("③ 乐观（1.75x单量）", aov, opt_orders, days, gm, rr, rlr, opt_ad, fixed, 0.0),
        calc_scenario("④ 基准+平台&提成", aov, daily_orders, days, gm, rr, rlr, daily_ad, fixed, pf + hc),
        calc_scenario("⑤ 最严口径（全扣费）", aov, daily_orders, days, gm, rr, rlr, daily_ad, fixed, pf + hc + sf),
    ]

    # Inventory & sell-through warning
    inventory: List[Dict[str, Any]] = []
    if args.stock_total and args.stock_total > 0:
        for label, o in [
            ("保守情景", cons_orders),
            ("基准情景", daily_orders),
            ("乐观情景", opt_orders),
        ]:
            daily_units = o * args.attach_rate
            total_days = args.stock_total / daily_units if daily_units > 0 else 0.0
            hero_days = None
            if args.stock_hero and args.stock_hero > 0 and args.hero_share > 0 and o > 0:
                hero_days = args.stock_hero / (o * args.hero_share)
            min_days = min(total_days, hero_days) if hero_days is not None else total_days
            inventory.append(
                {
                    "scenario": label,
                    "daily_orders": o,
                    "daily_outbound_units": round(daily_units, 1),
                    "total_stock_days": round(total_days, 1),
                    "hero_stock_days": round(hero_days, 1) if hero_days is not None else None,
                    "alert": stock_alert(min_days),
                }
            )

    # Session hourly decay budget (30 / 25 / 25 / 15 / 5)
    session_split = []
    if args.session_budget and args.session_budget > 0:
        slots = [
            ("开播 0-30min", 0.30, "破冷启动、拉起基础在线"),
            ("开播 30-60min", 0.25, "承接首波自然推流"),
            ("第 2 小时", 0.25, "配合 B/F 款冲 GMV 峰值"),
            ("第 3 小时", 0.15, "稳流速、吃 C/D/E 利润款"),
            ("收尾阶段", 0.05, "防掉流，下播前 30min 逐步关计划"),
        ]
        for slot_name, pct, purpose in slots:
            session_split.append(
                {
                    "slot": slot_name,
                    "ratio_pct": int(pct * 100),
                    "amount": round(args.session_budget * pct, 2),
                    "purpose": purpose,
                }
            )

    # Break-even Operating ROI (without fixed cost vs full cost at base volume)
    be_roi_variable = (
        round(1.0 / (effective_margin_no_fee - (pf + hc + sf)), 2)
        if (effective_margin_no_fee - (pf + hc + sf)) > 0
        else None
    )

    return {
        "inputs": {
            "aov": aov,
            "daily_orders": daily_orders,
            "days": days,
            "gross_margin_pct": round(gm * 100, 2),
            "return_rate_pct": round(rr * 100, 2),
            "return_loss_ratio_pct": round(rlr * 100, 2),
            "effective_margin_after_return_pct": round(effective_margin_no_fee * 100, 2),
            "daily_ad_spend": daily_ad,
            "ad_to_gmv_ratio_pct": round(ad_ratio * 100, 2),
            "monthly_fixed_cost": fixed,
            "extra_fees_pct": {
                "platform": round(pf * 100, 2),
                "host_commission": round(hc * 100, 2),
                "shipping_packaging": round(sf * 100, 2),
            },
            "variable_breakeven_roi_strict": be_roi_variable,
        },
        "break_even_six_metrics": break_even,
        "five_scenarios": scenarios,
        "inventory_warning": inventory,
        "session_budget_split": session_split,
    }


def render_markdown(data: Dict[str, Any]) -> str:
    inp = data["inputs"]
    lines = [
        "# 直播经营测算结果（roi_calc.py 确定性验算）",
        "",
        f"- 客单价：`{inp['aov']}` 元 ｜ 基准日单量：`{inp['daily_orders']}` 单 ｜ 周期：`{inp['days']}` 天",
        f"- 综合毛利率：`{inp['gross_margin_pct']}%` ｜ 退货率：`{inp['return_rate_pct']}%`（损失系数 `{inp['return_loss_ratio_pct']}%`）｜ 扣退货后有效毛利率：`{inp['effective_margin_after_return_pct']}%`",
        f"- 日投放预算：`{inp['daily_ad_spend']:,.0f}` 元（占基准 GMV `{inp['ad_to_gmv_ratio_pct']}%`）｜ 月固定成本：`{inp['monthly_fixed_cost']:,.0f}` 元",
        f"- 最严变动保本 ROI（不含固定成本）：`{inp['variable_breakeven_roi_strict']}`",
        "",
        "## 一、六口径盈亏平衡日单量",
        "",
        "| 口径 | 前提假设 | 单均净贡献(元) | 保本日单量 |",
        "|---|---|---|---|",
    ]
    for b in data["break_even_six_metrics"]:
        do = f"**{b['daily_orders']} 单**" if b["daily_orders"] is not None else "**不可打平（单均亏损）**"
        lines.append(f"| {b['id']}. {b['name']} | {b['assumption']} | {b['unit_contribution']} | {do} |")

    lines.extend(
        [
            "",
            "## 二、五情景月度经营净利对比",
            "",
            "| 情景 | 日单量 | 日投放(元) | 月 GMV(元) | 经营净利(元) | 净利率 | 经营 ROI | 可承受最大月投放(元) | 状态 |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
    )
    status_map = {"GREEN_OK": "健康", "YELLOW_WARN": "预警(<10%)", "RED_LOSS": "亏损(禁放量)"}
    for s in data["five_scenarios"]:
        roi_str = f"{s['operating_roi']}" if s["operating_roi"] is not None else "—"
        lines.append(
            f"| {s['scenario']} | {s['daily_orders']} | {s['daily_ad_spend']:,.0f} | "
            f"{s['monthly_gmv']:,.0f} | {s['net_profit']:,.0f} | {s['net_margin_pct']}% | "
            f"{roi_str} | {s['max_affordable_monthly_ad']:,.0f} | {status_map[s['status']]} |"
        )

    if data["inventory_warning"]:
        lines.extend(
            [
                "",
                "## 三、备货与动销预警",
                "",
                "| 情景 | 日单量 | 日均出库(件) | 总库存可售(天) | 主推款可售(天) | 预警级别 |",
                "|---|---|---|---|---|---|",
            ]
        )
        alert_map = {
            "GREEN_OK": "充足(≥12天)",
            "YELLOW_WARN": "预警(7-12天，启动滚动补单)",
            "RED_CRITICAL": "红色告急(<7天，立即补货)",
        }
        for inv in data["inventory_warning"]:
            hd = f"{inv['hero_stock_days']}" if inv["hero_stock_days"] is not None else "—"
            lines.append(
                f"| {inv['scenario']} | {inv['daily_orders']} | {inv['daily_outbound_units']} | "
                f"{inv['total_stock_days']} | {hd} | {alert_map[inv['alert']]} |"
            )

    if data["session_budget_split"]:
        lines.extend(
            [
                "",
                "## 四、单场分时衰减投放预算（30/25/25/15/5）",
                "",
                "| 时段 | 占比 | 金额(元) | 核心目的 |",
                "|---|---|---|---|",
            ]
        )
        for sp in data["session_budget_split"]:
            lines.append(f"| {sp['slot']} | {sp['ratio_pct']}% | {sp['amount']:,.0f} | {sp['purpose']} |")

    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Livestream commerce ROI, 6 break-even & inventory calculator.")
    parser.add_argument("--aov", type=float, required=True, help="客单价（元）")
    parser.add_argument("--daily-orders", type=float, required=True, help="基准日均订单量")
    parser.add_argument("--gross-margin", type=float, required=True, help="综合毛利率（小数，如 0.38）")
    parser.add_argument("--return-rate", type=float, default=0.12, help="退货率（小数，如 0.12）")
    parser.add_argument("--return-loss-ratio", type=float, default=0.35, help="单件退货损失占售价系数（默认 0.35）")
    parser.add_argument("--daily-ad-spend", type=float, required=True, help="基准日投放预算（元）")
    parser.add_argument("--monthly-fixed-cost", type=float, required=True, help="月度固定成本（元）")
    parser.add_argument("--days", type=int, default=30, help="每月经营天数（默认 30）")
    parser.add_argument("--platform-fee", type=float, default=0.02, help="平台服务费率（默认 0.02）")
    parser.add_argument("--host-commission", type=float, default=0.02, help="主播/团队提成率（默认 0.02）")
    parser.add_argument("--shipping-fee", type=float, default=0.01, help="运费险与包材费率（默认 0.01）")
    parser.add_argument("--attach-rate", type=float, default=1.15, help="连带率（件/单，默认 1.15）")
    parser.add_argument("--stock-total", type=float, default=0.0, help="总备货件数（可选）")
    parser.add_argument("--stock-hero", type=float, default=0.0, help="主推款备货件数（可选）")
    parser.add_argument("--hero-share", type=float, default=0.65, help="主推款订单占比（默认 0.65）")
    parser.add_argument("--session-budget", type=float, default=0.0, help="单场投放预算（可选，输出分时表）")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="输出格式")

    args = parser.parse_args()
    report = build_report(args)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
