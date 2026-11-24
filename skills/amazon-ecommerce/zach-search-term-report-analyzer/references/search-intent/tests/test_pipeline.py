#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检：跑一遍演示数据，验证分类规则没跑偏。用法 python3 tests/test_pipeline.py

不依赖 pytest，退出码 0 = 全过，1 = 有失败项。
"""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

import intent_split as IS  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}  {detail}")
        FAILS.append(name)


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    demo = os.path.join(HERE, "demo", "demo_search_terms.csv")
    if not os.path.exists(demo):
        subprocess.run([sys.executable, os.path.join(HERE, "demo", "make_demo.py")], check=True)
    out = os.path.join(HERE, "out_test")
    subprocess.run([sys.executable, os.path.join(HERE, "scripts", "intent_split.py"),
                    "--demo"], check=True)

    demo_out = os.path.join(HERE, "out_demo")
    put = load_csv(os.path.join(demo_out, "01_target_words.csv"))
    deny = load_csv(os.path.join(demo_out, "02_negative_words.csv"))
    watch = load_csv(os.path.join(demo_out, "03_watchlist.csv"))
    cfg = json.load(open(os.path.join(HERE, "demo", "demo_config.json"), encoding="utf-8"))

    print("\n[1] 三张表不重不漏")
    terms = {r["搜索词"] for r in put} | {r["搜索词"] for r in deny} | {r["搜索词"] for r in watch}
    total = len(put) + len(deny) + len(watch)
    check("每个聚合词恰好出现在一张表里", total == len(terms), f"{total} 行 / {len(terms)} 词")
    check("三张表都非空", all([put, deny, watch]), f"{len(put)}/{len(deny)}/{len(watch)}")

    print("\n[2] 否定表必须满足双条件")
    bad = []
    for r in deny:
        spend = float(r["花费"])
        clicks = int(r["点击"])
        if not (int(r["订单"]) == 0 and spend >= cfg["aov"] * cfg["stop_loss_spend_multiple"]
                and clicks >= cfg["stop_loss_min_clicks"]):
            bad.append(r["搜索词"])
    check("否定词表全部满足「0 单 + 花费过线 + 点击达标」", not bad, bad[:3])

    print("\n[3] 投放表必须有依据")
    bad = []
    for r in put:
        ok = (r["意图"] == "买" and int(r["订单"]) >= 1) or r["建议动作"].startswith("放量候选")
        if not ok:
            bad.append(r["搜索词"])
    check("投放词表每条都是「买意图已出单」或「放量候选」", not bad, bad[:3])

    print("\n[4] 词根匹配：长词根优先")
    buy = IS.load_roots(os.path.join(HERE, "rules", "buy_roots.csv"))
    browse = IS.load_roots(os.path.join(HERE, "rules", "browse_roots.csv"))
    intent, root, _ = IS.tag_intent("nugget ice maker stainless steel", buy, browse, 2)
    check("「nugget ice maker stainless steel」命中长词根 stainless steel",
          intent == "买" and root == "stainless steel", f"实际 {intent}/{root}")

    print("\n[5] 冲突时买 > 逛")
    intent, root, why = IS.tag_intent("best ice maker 44 lb", buy, browse, 2)
    check("「best ice maker 44 lb」判买（买根优先）", intent == "买", f"实际 {intent}/{root}")
    check("判据里写明了冲突的两个词根", "冲突" in why or "买根" in why, why)

    print("\n[6] 弱信号不单独定意图")
    intent, root, _ = IS.tag_intent("ice maker for kitchen", buy, browse, 2)
    check("「for kitchen」权重 1，不单独判逛", intent == "待定", f"实际 {intent}/{root}")

    print("\n[7] 品牌词被单独摘出")
    brand_terms = [r["搜索词"] for r in watch if r["意图"] == "品牌"]
    check("品牌词进观察表且标为「品牌」", len(brand_terms) > 0, brand_terms)

    print("\n[8] 中文列名与英文列名结果一致")
    import tempfile
    temp_root = tempfile.mkdtemp(prefix="intent-split-check-")
    cn = os.path.join(temp_root, "test_cn.csv")
    m = {"Campaign Name": "广告活动名称", "Ad Group Name": "广告组名称", "Targeting": "投放",
         "Match Type": "匹配类型", "Customer Search Term": "客户搜索词",
         "Impressions": "曝光量", "Clicks": "点击量", "Spend": "花费",
         "7 Day Total Sales": "7天总销售额", "7 Day Total Orders (#)": "7天总订单量"}
    with open(demo, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        rows = list(rd)
        fields = rd.fieldnames
    with open(cn, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[m.get(f, f) for f in fields])
        w.writeheader()
        for r in rows:
            w.writerow({m.get(k, k): v for k, v in r.items()})
    p = subprocess.run([sys.executable, os.path.join(HERE, "scripts", "intent_split.py"),
                        "--input", cn, "--outdir", os.path.join(temp_root, "out_cn"),
                        "--config", os.path.join(HERE, "demo", "demo_config.json")],
                       capture_output=True, text=True)
    check("中文列名跑通", p.returncode == 0, p.stderr[-200:])
    cn_put = load_csv(os.path.join(temp_root, "out_cn", "01_target_words.csv"))
    check("中英文列名结果条数一致", len(cn_put) == len(put),
          f"中文 {len(cn_put)} vs 英文 {len(put)}")

    print()
    if FAILS:
        print(f"✗ {len(FAILS)} 项失败：{FAILS}")
        return 1
    print("✓ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
