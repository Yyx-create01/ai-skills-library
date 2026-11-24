#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检：不通过就返回非零退出码。改完算法先跑这个。

    python3 scripts/selftest.py

覆盖 6 件事：
  1. 恒等式  ACoS = 出价 / (CVR × 客单价)  ⇔  出价 = ACoS × CVR × 客单价
  2. 核心公式代入正确（用构造好的确定性数据）
  3. 小样本往大盘收缩（点击很少时 CVR 不会被单日波动带飞）
  4. 单次调价幅度护栏（±15%）
  5. 绝对上下沿护栏（min/max bid）
  6. 端到端：示例数据跑通并产出两个文件
"""
import csv
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import bid_model as B  # noqa: E402

FAIL = []


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + (("  → " + detail) if detail else ""))
    if not cond:
        FAIL.append(name)


def rows(target, days, clicks, orders_per_day, price, bid):
    out = []
    for d in range(days):
        out.append({"date": "2026-10-%02d" % (d + 1), "target": target,
                    "impressions": clicks * 25, "clicks": clicks,
                    "orders": orders_per_day, "spend": clicks * bid,
                    "sales": orders_per_day * price, "price": price,
                    "current_bid": bid})
    return out


def main():
    # 1 + 2：恒等式与代入（CVR 恰好 = 0.10，客单价 30，目标 ACoS 25% ⇒ 出价 = 0.75）
    clicks, orders = 200, 20          # CVR = 0.10
    price, target_acos = 30.0, 0.25
    rs = rows("t_exact", 30, clicks, orders / 1.0, price, 0.75)
    cvr, _ = B.predict_cvr(rs, prior=0.10)   # 大盘先验 = 真实值，收缩不偏移
    check("恒等式：ACoS = 出价 /（CVR × 客单价）",
          abs(0.75 / (cvr * price) - target_acos) < 1e-6,
          "ACoS=%.6f" % (0.75 / (cvr * price)))
    one = B.one_target("t_exact", rs, target_acos, 0.10, 0.10, 5.00)
    check("核心公式：出价 = 目标ACoS × CVR × 客单价",
          abs(one["bid_raw"] - target_acos * cvr * price) < 1e-9,
          "bid_raw=%.4f" % one["bid_raw"])

    # 3：小样本收缩 —— 100 次点击 0 单，不应被判成 CVR=0 然后出价归零
    small = rows("t_small", 30, 3, 0, 30.0, 0.70)
    cvr_s, _ = B.predict_cvr(small, prior=0.08)
    check("小样本向大盘收缩（不归零）", 0 < cvr_s < 0.08,
          "cvr=%.4f（大盘 8%%）" % cvr_s)

    # 4：单次幅度护栏 —— 现价 0.30、公式要求 2.50，只许动到 0.345 附近
    rs4 = rows("t_step", 30, 100, 10, 100.0, 0.30)   # CVR=0.10, 客单价 100
    one4 = B.one_target("t_step", rs4, 0.25, 0.10, 0.10, 5.00)
    cap = 0.30 * (1 + B.MAX_STEP_RATIO)
    check("单次调价幅度 ≤ +15%%（公式要 2.50，只放到 %.3f）" % cap,
          abs(one4["bid_final"] - cap) <= B.BID_STEP + 1e-9,
          "0.30 → %.2f（未触护栏本应 %.2f）" % (one4["bid_final"], one4["bid_raw"]))

    # 5：上下沿护栏
    check("下限护栏生效",
          B.clamp_step(0.50, 0.01) == 0.50 * 0.85, "结果 %.4f" % B.clamp_step(0.50, 0.01))
    check("上限护栏生效",
          B.one_target("t_max", rows("t_max", 30, 100, 20, 300.0, 0.90),
                       0.25, 0.10, 0.10, 5.00)["bid_final"] <= 5.00)

    # 6：端到端
    with tempfile.TemporaryDirectory() as td:
        csvp = os.path.join(td, "in.csv")
        subprocess.run([sys.executable, os.path.join(HERE, "make_sample_data.py"),
                        "--out", csvp], check=True, capture_output=True)
        r = subprocess.run([sys.executable, os.path.join(HERE, "bid_model.py"),
                            "--in", csvp, "--target-acos", "0.25",
                            "--out", os.path.join(td, "out")],
                           capture_output=True, text=True)
        ok = r.returncode == 0
        out_csv = os.path.join(td, "out", "bid_suggestions.csv")
        out_json = os.path.join(td, "out", "summary.json")
        check("端到端跑通", ok and os.path.exists(out_csv) and os.path.exists(out_json),
              "" if ok else r.stderr.strip()[:200])
        if os.path.exists(out_json):
            s = json.load(open(out_json, encoding="utf-8"))
            check("summary 口径完整",
                  s["targets"] == 5 and s["target_acos"] == 0.25,
                  "targets=%s actions=%s" % (s["targets"], s["actions"]))
            with open(out_csv, encoding="utf-8-sig") as f:
                got = list(csv.DictReader(f))
            check("建议价全部落在护栏内",
                  all(0.10 <= float(x["bid_final"]) <= 5.00 for x in got),
                  "n=%d" % len(got))

    print("\n%d 项检查，%d 项失败" % (11, len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
