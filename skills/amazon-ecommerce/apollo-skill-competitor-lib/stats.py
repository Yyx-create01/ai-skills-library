#!/usr/bin/env python3
"""汇总文章要用的真实读数（全部来自本次实跑，不估算）。"""
import json
from collections import Counter

d = json.load(open("out/competitors_scored.json"))
raw = json.load(open("out/competitors_raw.json"))
s, st = d["scored"], raw["stats"]
n = len(s)

print("=" * 62)
print("【输入】")
print("  自家 ASIN :", st["asin"], "|", st["own"]["brand"], "|", st["own"]["category"])
print("  价格      : $", st["own"]["price"], "| 评分", st["own"]["rating"])
print("  核心词    :", "、".join(d["keywords"]))
print("\n【采集】")
print("  BSR 类目节点 :", st["bsr_node"], f"| BSR 前 2 页 = {st['bsr_count']} 条")
print("  搜索页       :", f"{len(d['keywords'])} 词 × 5 页 = {st['serp_cards']} 张卡片")
print("  原始命中合计 :", st["serp_cards"] + st.get("bsr_count", 0))
print("  去重后候选   :", st["pool_size"], f"，重复率 {(1 - st['pool_size']/(st['serp_cards']+st['bsr_count']))*100:.1f}%")
print("\n【打分】")
hi = [r for r in s if (r["relevance"] or 0) >= 7]
mid = [r for r in s if 5 <= (r["relevance"] or 0) < 7]
lo = [r for r in s if (r["relevance"] or 0) < 5]
print(f"  高相关 ≥7 : {len(hi):3d}  ({len(hi)/n*100:.1f}%)")
print(f"  中相关 5-7: {len(mid):3d}  ({len(mid)/n*100:.1f}%)")
print(f"  低相关 <5 : {len(lo):3d}  ({len(lo)/n*100:.1f}%)")
print("  分类分布  :")
for k, v in Counter(r["klass"] for r in s).most_common():
    print(f"      {k:8s} {v:3d}  ({v/n*100:.1f}%)")

print("\n【噪声有多少】")
noise = [r for r in s if r["klass"] in ("配件耗材", "替代方案", "无关")]
print(f"  配件/替代/无关 = {len(noise)} 个，占 {len(noise)/n*100:.1f}%  ← 手动扒会全部混进名单")
same_brand = [r for r in s if r["klass"] == "同品牌家族"]
print(f"  同品牌家族     = {len(same_brand)} 个（{', '.join(r['asin'] for r in same_brand[:6])}）")

print("\n【来源结构】")
bsr_only = [r for r in s if (r.get("best_pos") or 999) >= 999]
print(f"  仅来自 BSR（搜索没命中）: {len(bsr_only)} 个")
multi = [r for r in s if (r.get("n_hits") or 0) >= 3]
print(f"  被 ≥3 次命中（多词多页重复出现）: {len(multi)} 个 —— 这些才是真对手")

print("\n【价格区间】")
pr = sorted(r["price"] for r in s if r.get("price"))
if pr:
    print(f"  候选价 {pr[0]} ~ {pr[-1]} | 中位 {pr[len(pr)//2]} | 自家 ${st['own']['price']}")
print("=" * 62)
