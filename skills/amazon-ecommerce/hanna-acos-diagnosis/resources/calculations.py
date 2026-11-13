#!/usr/bin/env python3
"""离线广告测算。本次实现约定；金额须同币种，CVR/份额以0–1小数输入。

python calculations.py aggregate --input rows.json
python calculations.py budget --input scenario.json
python calculations.py inventory --input inventory.json
python calculations.py pi --input shares.json
python calculations.py bid --input placement.json

只读取JSON、输出JSON；不连接广告账户。缺值/负值/非有限值报错，零分母返回null。
aggregate: [{clicks, orders, spend, sales}]；不得混入重复汇总行或不同归因范围。
budget: {daily_orders, order_scope:"total"|"ad", ad_share(仅total), cvr, cpc, buffer}
inventory: {available_units, daily_units, days_to_restock}
pi: {purchase_share, impression_share}
bid: {base_bid, placement_adjustment}；仅固定竞价下的位置调整，不预测实际CPC。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def number(value, name, *, positive=False, share=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}须为数值")
    if not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f"{name}须为有限{'正' if positive else '非负'}数")
    if share and value > 1:
        raise ValueError(f"{name}须用0–1小数")
    return value


def ratio(a, b):
    return a / b if b else None


def aggregate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("aggregate须提供非空行数组")
    totals = {k: 0 for k in ("clicks", "orders", "spend", "sales")}
    for idx, row in enumerate(rows):
        for key in totals:
            totals[key] += number(row[key], f"row{idx}.{key}")
    c, o, p, s = (totals[k] for k in ("clicks", "orders", "spend", "sales"))
    return {**totals, "cvr": ratio(o, c), "cpc": ratio(p, c),
            "acos": ratio(p, s), "cpa": ratio(p, o),
            "clicks_per_order": ratio(c, o),
            "units": {"cvr": "orders/click", "cpc": "currency/click",
                      "acos": "ratio", "cpa": "currency/order",
                      "clicks_per_order": "clicks/order"}}


def budget(data):
    orders = number(data["daily_orders"], "daily_orders")
    scope = data["order_scope"]
    if scope not in ("total", "ad"):
        raise ValueError("order_scope须为total或ad")
    share = number(data["ad_share"], "ad_share", share=True) if scope == "total" else 1
    cvr = number(data["cvr"], "cvr", positive=True, share=True)
    cpc = number(data["cpc"], "cpc")
    buffer = number(data["buffer"], "buffer", positive=True)
    if buffer < 1:
        raise ValueError("buffer须>=1；削减预算请另列情景")
    ad_orders = orders * share
    clicks = ad_orders / cvr
    return {"ad_orders_per_day": ad_orders, "clicks_per_day": clicks,
            "clicks_per_order": 1 / cvr, "expected_cpa": cpc / cvr,
            "daily_budget": clicks * cpc * buffer,
            "unit": "currency/day", "status": "scenario_not_guarantee"}


def inventory(data):
    stock = number(data["available_units"], "available_units")
    velocity = number(data["daily_units"], "daily_units")
    days = number(data["days_to_restock"], "days_to_restock", positive=True)
    cover = ratio(stock, velocity)
    return {"coverage_days": cover,
            "projected_gap_days": max(0, days - cover) if cover is not None else None,
            "sustainable_daily_units": stock / days,
            "status": "requires_no_other_inbound_or_stock_changes"}


def pi(data):
    purchase = number(data["purchase_share"], "purchase_share", share=True)
    impression = number(data["impression_share"], "impression_share", share=True)
    return {"pi": ratio(purchase, impression), "unit": "share_ratio",
            "status": "undefined" if not impression else "descriptive_not_causal"}


def bid(data):
    base = number(data["base_bid"], "base_bid")
    adjustment = number(data["placement_adjustment"], "placement_adjustment")
    return {"adjusted_bid": base * (1 + adjustment), "unit": "currency/click",
            "status": "fixed_bid_scenario_not_actual_cpc"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("aggregate", "budget", "inventory", "pi", "bid"))
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = globals()[args.operation](data)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
