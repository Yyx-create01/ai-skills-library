#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阿波罗 AI 调价算法 —— 滑动窗口预测转化率，再回代公式算出该出的价。

核心恒等式（ACoS 的定义推出来，不需要拟合）：

    ACoS = 花费 / 销售额
         = (点击 × 出价) / (订单 × 客单价)
         = 出价 / (转化率 × 客单价)

    移项  ⇒  出价 = 目标 ACoS × 转化率 × 客单价

所以「该出多少钱」这件事里，目标 ACoS 是我们自己定的、客单价是商品属性，
唯一不确定的量就是 **转化率**。调价 = 把转化率估准，然后代公式。

用法:
    python3 scripts/bid_model.py --in data/sample_targeting_30d.csv \
        --target-acos 0.25 --out out/

输入 CSV 必需列（一行 = 一个投放 × 一天）:
    date,target,impressions,clicks,orders,spend,sales,price,current_bid
    其中 price/current_bid 只需要在该投放的每行重复即可（脚本取最后一行）。

输出:
    out/bid_suggestions.csv   每个投放的建议出价与动作
    out/summary.json          本次运行的口径与统计

零第三方依赖，只用标准库。
"""
import argparse
import csv
import json
import os
import statistics
import sys

# ---------- 可调参数（全部集中在这里，方便按账户改） ----------
WINDOWS = (7, 14, 30)          # 滑动窗口天数
WINDOW_WEIGHTS = (0.5, 0.3, 0.2)  # 近端窗口权重更高：越近越像当下
PRIOR_STRENGTH = 40            # 贝叶斯平滑的伪点击数：小样本往大盘 CVR 收
MIN_CLICKS_30D = 30            # 30 天点击太少 → 预测不可信，判「继续观察」
MAX_STEP_RATIO = 0.15          # 单次调价幅度上限 ±15%（防止一天跳价）
BID_STEP = 0.01                # 亚马逊出价最小刻度
DEFAULT_MIN_BID = 0.10         # 护栏下沿
DEFAULT_MAX_BID = 5.00         # 护栏上沿


def read_rows(path):
    """读 CSV → list[dict]，数值列转 float。"""
    num = ("impressions", "clicks", "orders", "spend", "sales", "price", "current_bid")
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        need = {"date", "target", "clicks", "orders", "price"}
        miss = need - set(reader.fieldnames or [])
        if miss:
            raise SystemExit("输入缺少必需列: %s（现有列: %s）"
                             % (",".join(sorted(miss)), ",".join(reader.fieldnames or [])))
        for r in reader:
            if not r.get("date") or not r.get("target"):
                continue
            d = {"date": r["date"].strip(), "target": r["target"].strip()}
            for k in num:
                v = (r.get(k) or "").strip()
                d[k] = float(v) if v not in ("", "-") else 0.0
            rows.append(d)
    if not rows:
        raise SystemExit("输入没有任何数据行")
    return rows


def split_window(rows_of_target, days):
    """按日期倒序取最近 days 天的行（数据行按天一条）。"""
    s = sorted(rows_of_target, key=lambda r: r["date"])
    return s[-days:] if len(s) > days else s


def pooled_cvr(all_rows):
    """大盘 CVR = 全账户订单 / 全账户点击，作为小样本的收缩目标。"""
    clicks = sum(r["clicks"] for r in all_rows)
    orders = sum(r["orders"] for r in all_rows)
    return (orders / clicks) if clicks > 0 else 0.0


def shrunk_cvr(clicks, orders, prior):
    """贝叶斯收缩：样本越少越向大盘靠。

    cvr = (orders + k·prior) / (clicks + k)
    k = PRIOR_STRENGTH 伪点击；clicks >> k 时几乎等于原始 CVR。
    """
    return (orders + PRIOR_STRENGTH * prior) / (clicks + PRIOR_STRENGTH)


def predict_cvr(rows_of_target, prior):
    """多窗口加权预测下一期转化率。

    选「多窗口加权」而不是「单日 CVR」的原因：
    单日 CVR 在订单个位数时方差极大（0/3 和 3/3 差一倍），
    直接代公式会算出剧烈跳动的出价。多窗口取平均 + 收缩，把噪音压住。
    """
    pieces, detail = [], {}
    for days, w in zip(WINDOWS, WINDOW_WEIGHTS):
        win = split_window(rows_of_target, days)
        clicks = sum(r["clicks"] for r in win)
        orders = sum(r["orders"] for r in win)
        cvr = shrunk_cvr(clicks, orders, prior)
        detail["d%d" % days] = {
            "clicks": round(clicks, 1), "orders": round(orders, 2),
            "cvr": round(cvr, 6), "weight": w,
        }
        if clicks > 0:
            pieces.append((cvr, w))
    if not pieces:
        return 0.0, detail
    wsum = sum(w for _, w in pieces)
    return sum(c * w for c, w in pieces) / wsum, detail


def price_of(rows_of_target):
    """客单价：优先用输入 price，缺失则用历史销售额/订单反推。"""
    for r in reversed(sorted(rows_of_target, key=lambda x: x["date"])):
        if r["price"] > 0:
            return r["price"]
    sales = sum(r["sales"] for r in rows_of_target)
    orders = sum(r["orders"] for r in rows_of_target)
    return (sales / orders) if orders > 0 else 0.0


def clamp_step(current, target, ratio=MAX_STEP_RATIO):
    """单次调价幅度限制：最多动 ±ratio。"""
    if current <= 0:
        return target
    lo, hi = current * (1 - ratio), current * (1 + ratio)
    return min(max(target, lo), hi)


def one_target(name, rows_of_target, target_acos, prior,
               min_bid, max_bid):
    clicks30 = sum(r["clicks"] for r in split_window(rows_of_target, 30))
    cvr, detail = predict_cvr(rows_of_target, prior)
    price = price_of(rows_of_target)
    current = rows_of_target[-1]["current_bid"]
    out = {
        "target": name,
        "clicks_30d": round(clicks30, 1),
        "cvr_pred": round(cvr, 6),
        "price": round(price, 2),
        "current_bid": current,
        "windows": detail,
    }
    if cvr <= 0 or price <= 0:
        out.update(bid_raw=0.0, bid_final=current, action="数据不足，保持原价")
        return out

    raw = target_acos * cvr * price                      # ← 核心公式
    guarded = min(max(raw, min_bid), max_bid)            # 护栏：绝对上下沿
    stepped = clamp_step(current, guarded)               # 护栏：单次幅度
    final = round(stepped / BID_STEP) * BID_STEP         # 对齐到 0.01
    final = round(min(max(final, min_bid), max_bid), 2)
    out.update(bid_raw=round(raw, 4), bid_final=final)

    if clicks30 < MIN_CLICKS_30D:
        out["action"] = "继续观察（30 天点击不足 %d）" % MIN_CLICKS_30D
    elif final > current + BID_STEP:
        out["action"] = "上调"
    elif final < current - BID_STEP:
        out["action"] = "下调"
    else:
        out["action"] = "维持"
    out["delta_pct"] = round((final / current - 1) * 100, 1) if current else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True, help="输入 CSV")
    ap.add_argument("--target-acos", type=float, required=True,
                    help="目标 ACoS，小数形式（0.25 = 25%%）")
    ap.add_argument("--out", default="out", help="输出目录")
    ap.add_argument("--min-bid", type=float, default=DEFAULT_MIN_BID)
    ap.add_argument("--max-bid", type=float, default=DEFAULT_MAX_BID)
    a = ap.parse_args()

    if not (0 < a.target_acos < 1):
        raise SystemExit("--target-acos 用小数：0.25 表示 25%")

    rows = read_rows(a.inp)
    prior = pooled_cvr(rows)
    by_target = {}
    for r in rows:
        by_target.setdefault(r["target"], []).append(r)

    results = [one_target(t, rs, a.target_acos, prior, a.min_bid, a.max_bid)
               for t, rs in sorted(by_target.items())]

    os.makedirs(a.out, exist_ok=True)
    cols = ["target", "clicks_30d", "cvr_pred", "price", "current_bid",
            "bid_raw", "bid_final", "action", "delta_pct"]
    with open(os.path.join(a.out, "bid_suggestions.csv"), "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in results:
            w.writerow(r)

    summary = {
        "input": a.inp,
        "rows": len(rows),
        "targets": len(results),
        "target_acos": a.target_acos,
        "pooled_cvr": round(prior, 6),
        "windows": {"days": list(WINDOWS), "weights": list(WINDOW_WEIGHTS)},
        "guards": {"prior_strength": PRIOR_STRENGTH,
                   "min_clicks_30d": MIN_CLICKS_30D,
                   "max_step_ratio": MAX_STEP_RATIO,
                   "min_bid": a.min_bid, "max_bid": a.max_bid},
        "actions": {},
    }
    for r in results:
        summary["actions"][r["action"]] = summary["actions"].get(r["action"], 0) + 1
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("口径：目标 ACoS %.0f%%  大盘 CVR %.2f%%  窗口 %s  权重 %s"
          % (a.target_acos * 100, prior * 100,
             "/".join(str(x) for x in WINDOWS), WINDOW_WEIGHTS))
    print("%-18s %8s %8s %8s %8s %8s  %s" %
          ("投放", "点击30d", "预测CVR", "客单价", "现价", "建议价", "动作"))
    for r in results:
        print("%-18s %8.0f %7.2f%% %8.2f %8.2f %8.2f  %s" %
              (r["target"][:18], r["clicks_30d"], r["cvr_pred"] * 100,
               r["price"], r["current_bid"], r["bid_final"], r["action"]))
    print("\n明细 → %s" % os.path.join(a.out, "bid_suggestions.csv"))


if __name__ == "__main__":
    main()
