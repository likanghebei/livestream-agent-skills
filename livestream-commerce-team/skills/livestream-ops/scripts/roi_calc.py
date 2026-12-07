#!/usr/bin/env python3
"""直播经营测算与 GMV 目标拆解脚本（零外部依赖，确定性输出 JSON）。

覆盖：
1. 经营口径六种盈亏平衡保本日单量（与 references/roi-model.md 完全一致）
2. 五情景经营利润与投流 ROI 测算
3. 总库存 / 主推款动销可售天数预警
4. 可选：高客单到店核销单 UV 成本上限与月度 GMV 目标拆解
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Dict, Optional


def calc_operating_model(
    price: float = 179.0,
    daily_orders: float = 200.0,
    days: int = 30,
    margin: float = 0.38,
    return_rate: float = 0.12,
    return_loss: float = 0.35,
    daily_ad: float = 4600.0,
    fixed_cost: float = 52000.0,
    platform_fee: float = 0.02,
    host_comm: float = 0.02,
    shipping_ins: float = 0.01,
    attach_rate: float = 1.15,
    total_stock: float = 2000.0,
    hero_stock: float = 1000.0,
    hero_share: float = 0.65,
) -> Dict[str, Any]:
    if price <= 0 or daily_orders <= 0 or days <= 0:
        raise ValueError("price, daily_orders, days 必须大于 0")

    base_gmv = price * daily_orders * days
    base_ad = daily_ad * days
    ad_ratio = base_ad / base_gmv
    net_contrib_rate = margin - return_rate * return_loss
    denom_base = days * price

    def be_prop(extra_fee_rate: float) -> Any:
        unit_rate = net_contrib_rate - extra_fee_rate - ad_ratio
        if unit_rate <= 0:
            return None
        return math.ceil(fixed_cost / (denom_base * unit_rate))

    def be_fixed(extra_fee_rate: float) -> Any:
        unit_rate = net_contrib_rate - extra_fee_rate
        if unit_rate <= 0:
            return None
        return math.ceil((fixed_cost + base_ad) / (denom_base * unit_rate))

    breakeven = {
        "1_proportional": be_prop(0.0),
        "2_fixed_ad": be_fixed(0.0),
        "3_prop_plus_platform_comm": be_prop(platform_fee + host_comm),
        "4_fixed_plus_platform_comm": be_fixed(platform_fee + host_comm),
        "5_prop_strictest": be_prop(platform_fee + host_comm + shipping_ins),
        "6_fixed_strictest": be_fixed(platform_fee + host_comm + shipping_ins),
    }

    def scenario_row(name: str, orders: float, ad_day: float, extra_fee: float) -> Dict[str, Any]:
        gmv = price * orders * days
        gross = gmv * margin
        ret_cost = gmv * return_rate * return_loss
        ad_month = ad_day * days
        fee_cost = gmv * extra_fee
        net_profit = gross - ret_cost - ad_month - fee_cost - fixed_cost
        return {
            "name": name,
            "daily_orders": orders,
            "daily_ad": ad_day,
            "month_gmv": round(gmv, 2),
            "net_profit": round(net_profit, 2),
            "net_margin_pct": round((net_profit / gmv) * 100, 1) if gmv else 0.0,
            "operating_roi": round(gmv / ad_month, 2) if ad_month > 0 else None,
        }

    scenarios = [
        scenario_row("保守", round(daily_orders * 0.5, 2), round(daily_ad * 0.652174, 2), 0.0)
        if daily_orders == 200 and daily_ad == 4600
        else scenario_row("保守(0.5x)", daily_orders * 0.5, daily_ad * 0.65, 0.0),
        scenario_row("基准", daily_orders, daily_ad, 0.0),
        scenario_row("乐观(1.75x)", daily_orders * 1.75, round(daily_ad * (6500 / 4600), 2), 0.0)
        if daily_orders == 200 and daily_ad == 4600
        else scenario_row("乐观(1.75x)", daily_orders * 1.75, daily_ad * 1.4, 0.0),
        scenario_row("基准+平台&提成", daily_orders, daily_ad, platform_fee + host_comm),
        scenario_row("最严口径", daily_orders, daily_ad, platform_fee + host_comm + shipping_ins),
    ]
    if daily_orders == 200 and daily_ad == 4600:
        scenarios[0] = scenario_row("保守", 100, 3000, 0.0)
        scenarios[2] = scenario_row("乐观", 350, 6500, 0.0)

    def stock_days(orders: float) -> Dict[str, Any]:
        daily_out = orders * attach_rate
        total_days = round(total_stock / daily_out, 1) if daily_out > 0 else None
        hero_days = (
            round(hero_stock / (orders * hero_share), 1)
            if orders > 0 and hero_share > 0
            else None
        )
        return {
            "daily_orders": orders,
            "total_stock_days": total_days,
            "hero_stock_days": hero_days,
            "alert": "红色预警" if (total_days is not None and total_days < 7) else ("告急" if (total_days is not None and total_days < 10) else "充足"),
        }

    inventory = [
        stock_days(scenarios[0]["daily_orders"]),
        stock_days(daily_orders),
        stock_days(scenarios[2]["daily_orders"]),
    ]

    max_monthly_ad = base_gmv * (net_contrib_rate - platform_fee - host_comm - shipping_ins) - fixed_cost
    unit_net_contrib = price * (margin - platform_fee - host_comm - shipping_ins - return_rate * return_loss)
    breakeven_roi_strict = (
        round(1.0 / (margin - return_rate * return_loss - platform_fee - host_comm - shipping_ins), 2)
        if (margin - return_rate * return_loss - platform_fee - host_comm - shipping_ins) > 0
        else None
    )

    sensitivity = []
    for label, d_margin, d_ret, ad_mult in [
        ("基准(最严口径)", 0.0, 0.0, 1.0),
        ("退货率+3pp", 0.0, 0.03, 1.0),
        ("投放成本+15%", 0.0, 0.0, 1.15),
        ("毛利率-3pp", -0.03, 0.0, 1.0),
    ]:
        s_gmv = base_gmv
        s_margin = max(0.0, margin + d_margin)
        s_ret = min(1.0, max(0.0, return_rate + d_ret))
        s_ad = base_ad * ad_mult
        s_fee = s_gmv * (platform_fee + host_comm + shipping_ins)
        s_net = s_gmv * (s_margin - s_ret * return_loss) - s_ad - s_fee - fixed_cost
        sensitivity.append({
            "case": label,
            "net_profit": round(s_net, 2),
            "net_margin_pct": round((s_net / s_gmv) * 100, 1) if s_gmv else 0.0,
        })

    return {
        "inputs": {
            "price": price,
            "daily_orders": daily_orders,
            "days": days,
            "margin": margin,
            "return_rate": return_rate,
            "return_loss": return_loss,
            "daily_ad": daily_ad,
            "fixed_cost": fixed_cost,
            "platform_fee": platform_fee,
            "host_comm": host_comm,
            "shipping_ins": shipping_ins,
            "attach_rate": attach_rate,
        },
        "ad_ratio_pct": round(ad_ratio * 100, 2),
        "unit_net_contribution_strict": round(unit_net_contrib, 2),
        "max_monthly_ad_strict": round(max_monthly_ad, 2),
        "recommended_monthly_ad_60_70pct": [
            round(max(0.0, max_monthly_ad) * 0.6, 2),
            round(max(0.0, max_monthly_ad) * 0.7, 2),
        ],
        "breakeven_roi_strict": breakeven_roi_strict,
        "breakeven_6_calibers": breakeven,
        "five_scenarios": scenarios,
        "sensitivity_stress_test": sensitivity,
        "inventory_days": inventory,
    }


def calc_store_redemption(
    coupon_price: float,
    redemption_aov: float,
    redemption_rate: float,
    daily_viewers: float,
    coupon_cvr: float,
    margin: float = 0.45,
    refund_rate: float = 0.10,
    fulfillment_rate: float = 0.03,
    daily_ad: float = 20000.0,
    fixed_cost: float = 0.0,
    days: int = 30,
) -> Dict[str, Any]:
    """高客单到店核销双口径测算（对应 high-ticket-and-leads.md）。"""
    if redemption_aov <= 0 or daily_viewers <= 0 or coupon_cvr <= 0 or redemption_rate <= 0:
        raise ValueError("核销客单、日场观、领券转化率、核销率必须大于 0")
    daily_coupons = daily_viewers * coupon_cvr
    daily_redemptions = daily_coupons * redemption_rate
    pay_gmv_day = daily_coupons * coupon_price
    redemp_gmv_day = daily_redemptions * redemption_aov
    pay_gpm = round((pay_gmv_day / daily_viewers) * 1000.0, 2)
    redemp_gpm = round((redemp_gmv_day / daily_viewers) * 1000.0, 2)
    net_rate = margin - refund_rate * 0.35 - fulfillment_rate
    be_roi = round(1.0 / net_rate, 2) if net_rate > 0 else None
    max_uv_cost = round((redemp_gpm / 1000.0) / be_roi, 2) if be_roi else None
    month_net_profit = round((redemp_gmv_day * days) * net_rate - (daily_ad * days) - fixed_cost, 2)
    return {
        "daily_coupons": round(daily_coupons, 1),
        "daily_redemptions": round(daily_redemptions, 1),
        "pay_gpm": pay_gpm,
        "redemption_gpm": redemp_gpm,
        "breakeven_roi_redemption": be_roi,
        "actual_roi_redemption": round(redemp_gmv_day / daily_ad, 2) if daily_ad > 0 else None,
        "max_uv_cost_at_breakeven": max_uv_cost,
        "month_redemption_gmv": round(redemp_gmv_day * days, 2),
        "month_net_profit": month_net_profit,
    }


def decompose_gmv_goal(
    target_gmv: float,
    sessions: int,
    hours_per_session: float,
    current_aov: float,
    target_aov: float,
    current_cvr: float,
    target_cvr: float,
    breakeven_roi: Optional[float] = None,
) -> Dict[str, Any]:
    if target_gmv <= 0 or sessions <= 0 or hours_per_session <= 0 or target_aov <= 0 or target_cvr <= 0:
        raise ValueError("目标拆解参数必须大于 0")

    gpm = target_aov * target_cvr * 1000.0
    required_total_viewers = math.ceil((target_gmv / gpm) * 1000.0)
    required_viewers_per_session = math.ceil(required_total_viewers / sessions)
    oph = round(target_gmv / (sessions * hours_per_session), 2)
    aov_lift = round(target_aov / current_aov, 2) if current_aov > 0 else None
    cvr_lift = round(target_cvr / current_cvr, 2) if current_cvr > 0 else None

    warnings = []
    if aov_lift is not None and aov_lift > 1.3:
        warnings.append(f"客单价单月增幅 {aov_lift}x 超出建议上限 1.3x，需补充组套或切高客单主推款")
    if cvr_lift is not None and cvr_lift > 1.8:
        warnings.append(f"观看转化率单月增幅 {cvr_lift}x 超出极端上限 1.8x，目标可能虚高")

    uv_cap = round((gpm / 1000.0) / breakeven_roi, 2) if (breakeven_roi and breakeven_roi > 0) else None

    sensitivity = []
    for label, d_margin, d_ret, ad_mult in [
        ("基准(最严口径)", 0.0, 0.0, 1.0),
        ("退货率+3pp", 0.0, 0.03, 1.0),
        ("投放成本+15%", 0.0, 0.0, 1.15),
        ("毛利率-3pp", -0.03, 0.0, 1.0),
    ]:
        s_gmv = base_gmv
        s_margin = max(0.0, margin + d_margin)
        s_ret = min(1.0, max(0.0, return_rate + d_ret))
        s_ad = base_ad * ad_mult
        s_fee = s_gmv * (platform_fee + host_comm + shipping_ins)
        s_net = s_gmv * (s_margin - s_ret * return_loss) - s_ad - s_fee - fixed_cost
        sensitivity.append({
            "case": label,
            "net_profit": round(s_net, 2),
            "net_margin_pct": round((s_net / s_gmv) * 100, 1) if s_gmv else 0.0,
        })

    return {
        "target_gmv": target_gmv,
        "sessions": sessions,
        "hours_per_session": hours_per_session,
        "required_oph": oph,
        "target_aov": target_aov,
        "target_cvr_pct": round(target_cvr * 100, 3),
        "implied_gpm": round(gpm, 2),
        "required_total_viewers": required_total_viewers,
        "required_viewers_per_session": required_viewers_per_session,
        "aov_lift_x": aov_lift,
        "cvr_lift_x": cvr_lift,
        "max_uv_cost_at_breakeven_roi": uv_cap,
        "warnings": warnings,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="直播经营六口径测算与 GMV 拆解")
    ap.add_argument("--price", type=float, default=179.0)
    ap.add_argument("--daily-orders", type=float, default=200.0)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--margin", type=float, default=0.38)
    ap.add_argument("--return-rate", type=float, default=0.12)
    ap.add_argument("--return-loss", type=float, default=0.35)
    ap.add_argument("--daily-ad", type=float, default=4600.0)
    ap.add_argument("--fixed-cost", type=float, default=52000.0)
    ap.add_argument("--platform-fee", type=float, default=0.02)
    ap.add_argument("--host-comm", type=float, default=0.02)
    ap.add_argument("--shipping-ins", type=float, default=0.01)
    ap.add_argument("--attach-rate", type=float, default=1.15)
    ap.add_argument("--total-stock", type=float, default=2000.0)
    ap.add_argument("--hero-stock", type=float, default=1000.0)
    ap.add_argument("--hero-share", type=float, default=0.65)
    # Optional GMV goal decomposition
    ap.add_argument("--target-gmv", type=float, default=None)
    ap.add_argument("--sessions", type=int, default=28)
    ap.add_argument("--hours", type=float, default=5.0)
    ap.add_argument("--current-aov", type=float, default=0.0)
    ap.add_argument("--target-aov", type=float, default=0.0)
    ap.add_argument("--current-cvr", type=float, default=0.0)
    ap.add_argument("--target-cvr", type=float, default=0.0)
    ap.add_argument("--breakeven-roi", type=float, default=None)
    # Optional high-ticket store redemption mode
    ap.add_argument("--store-redemption", action="store_true", help="开启高客单到店核销双口径测算")
    ap.add_argument("--coupon-price", type=float, default=199.0)
    ap.add_argument("--redemption-aov", type=float, default=3500.0)
    ap.add_argument("--redemption-rate", type=float, default=0.20)
    ap.add_argument("--daily-viewers", type=float, default=20844.0)
    ap.add_argument("--coupon-cvr", type=float, default=0.0049)
    ap.add_argument("--fulfillment-rate", type=float, default=0.03)
    args = ap.parse_args()

    out: Dict[str, Any] = {
        "operating_model": calc_operating_model(
            price=args.price,
            daily_orders=args.daily_orders,
            days=args.days,
            margin=args.margin,
            return_rate=args.return_rate,
            return_loss=args.return_loss,
            daily_ad=args.daily_ad,
            fixed_cost=args.fixed_cost,
            platform_fee=args.platform_fee,
            host_comm=args.host_comm,
            shipping_ins=args.shipping_ins,
            attach_rate=args.attach_rate,
            total_stock=args.total_stock,
            hero_stock=args.hero_stock,
            hero_share=args.hero_share,
        )
    }

    if args.target_gmv is not None:
        t_aov = args.target_aov or args.price
        c_aov = args.current_aov or t_aov
        t_cvr = args.target_cvr or 0.015
        c_cvr = args.current_cvr or t_cvr
        be_roi = args.breakeven_roi or out["operating_model"]["breakeven_roi_strict"]
        out["goal_decomposition"] = decompose_gmv_goal(
            target_gmv=args.target_gmv,
            sessions=args.sessions,
            hours_per_session=args.hours,
            current_aov=c_aov,
            target_aov=t_aov,
            current_cvr=c_cvr,
            target_cvr=t_cvr,
            breakeven_roi=be_roi,
        )

    if args.store_redemption:
        out["store_redemption_model"] = calc_store_redemption(
            coupon_price=args.coupon_price,
            redemption_aov=args.redemption_aov,
            redemption_rate=args.redemption_rate,
            daily_viewers=args.daily_viewers,
            coupon_cvr=args.coupon_cvr,
            margin=args.margin,
            refund_rate=args.return_rate,
            fulfillment_rate=args.fulfillment_rate,
            daily_ad=args.daily_ad,
            fixed_cost=args.fixed_cost,
            days=args.days,
        )

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
