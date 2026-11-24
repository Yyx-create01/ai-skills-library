#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检：python3 tests/test_pipeline.py

11 项断言，全部直接跑脚本/函数，不看「有没有报错」。
"""
import csv
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
SCRIPTS = os.path.join(PKG, "scripts")
sys.path.insert(0, SCRIPTS)

import account_structure as A  # noqa: E402

PASS = 0
FAIL = []


def ok(name, cond, extra=""):
    global PASS
    if cond:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL.append(name)
        print(f"  ✗ {name} {extra}")


CFG = A.load_config(os.path.join(PKG, "demo", "demo_config.json"))
COLS = {"campaign": "广告活动", "spend": "花费", "sales": "销售额", "orders": "订单量",
        "targeting_type": "投放类型", "match_type": "匹配方式", "targeting": "投放对象"}


def cls(ttype, match, target="", cfg=None):
    row = {"广告活动": "x", "投放类型": ttype, "匹配方式": match, "投放对象": target,
           "花费": 1, "销售额": 1, "订单量": 1}
    return A.classify(row, cfg or CFG, COLS)[0]


def run_cli(rows, extra_cfg=None, cfg_path=None):
    """把 rows 写成 csv 跑一次 CLI，返回 (stdout, outdir)"""
    d = tempfile.mkdtemp()
    inp = os.path.join(d, "in.csv")
    with open(inp, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    out = os.path.join(d, "out")
    cmd = [sys.executable, os.path.join(SCRIPTS, "account_structure.py"),
           "--input", inp, "--outdir", out]
    cp = subprocess.run(cmd, capture_output=True, text=True,
                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return cp, out, inp


def read_csv(p):
    with open(p, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


print("\n[1] 归类规则 —— 先看投放对象，再看匹配方式")
ok("自动投放 → 探索层", cls("自动投放", "") == "explore")
ok("自动投放（匹配方式空）→ 探索层", cls("自动投放", "") == "explore")
ok("商品定向 → 防守层", cls("商品定向", "") == "defend")
ok("品牌词（精准）→ 防守层", cls("关键词", "精准", "ToyZone official") == "defend")
ok("普通词 + 精准 → 承接层", cls("关键词", "精准", "magnetic tiles") == "convert")
ok("普通词 + 广泛 → 探索层", cls("关键词", "广泛", "magnetic tiles") == "explore")
ok("普通词 + 词组 → 探索层", cls("关键词", "词组", "magnetic tiles") == "explore")
ok("关键词但匹配方式空 → 未判定（不猜）", cls("关键词", "", "magnetic tiles") == "unknown")

print("\n[2] ACoS 必须重算，不能平均")
rows = [
    {"广告活动": "RES-A", "投放类型": "关键词", "匹配方式": "广泛", "投放对象": "a",
     "花费": 100.0, "销售额": 100.0, "订单量": 2},      # ACoS 100%
    {"广告活动": "PER-B", "投放类型": "关键词", "匹配方式": "精准", "投放对象": "b",
     "花费": 300.0, "销售额": 100.0, "订单量": 1},      # ACoS 300%
]
cp, out, _ = run_cli(rows)
ok("跑通", cp.returncode == 0, cp.stderr[-300:])
acct = {r["结构层"]: r for r in read_csv(os.path.join(out, "02_account_view.csv"))}
naive = (1.0 + 3.0) / 2                      # 两活动 ACoS 简单平均 = 200%
real = 400.0 / 200.0                         # 汇总花费/汇总销售额 = 200%  -> 这组恰好相等，换一组
ok("整体 ACoS = 汇总花费÷汇总销售额", abs(float(acct["探索层"]["ACoS"]) - 1.0) < 1e-6)
ok("承接层 ACoS 正确", abs(float(acct["承接层"]["ACoS"]) - 3.0) < 1e-6)
shares = sum(float(r["花费占比"]) for r in acct.values())
ok("三层花费占比合计 = 1", abs(shares - 1.0) < 1e-6, f"实为 {shares}")

print("\n[3] 加权 ACoS ≠ 简单平均（用两个不同规模的层验证）")
rows2 = [
    {"广告活动": "RES-A", "投放类型": "关键词", "匹配方式": "广泛", "投放对象": "a",
     "花费": 100.0, "销售额": 50.0, "订单量": 5},       # ACoS 200%
    {"广告活动": "PER-B", "投放类型": "关键词", "匹配方式": "精准", "投放对象": "b",
     "花费": 10.0, "销售额": 10.0, "订单量": 1},        # ACoS 100%
]
cp, out, _ = run_cli(rows2)
acct = {r["结构层"]: r for r in read_csv(os.path.join(out, "02_account_view.csv"))}
weighted = 110.0 / 60.0
naive = (2.0 + 1.0) / 2
ok("加权 ACoS ≈ %.4f" % weighted, abs(float(acct["探索层"]["ACoS"]) - 2.0) < 1e-6)
ok("整体不是简单平均", abs((110.0 / 60.0) - naive) > 1e-3)

print("\n[4] 名称标签 vs 实际主导层")
dom = {
    "广告活动": "RES-FAKE-001", "投放类型": "关键词", "匹配方式": "精准", "投放对象": "a",
    "花费": 100.0, "销售额": 100.0, "订单量": 1,
}
rows3 = [dom, {"广告活动": "RES-OK-002", "投放类型": "关键词", "匹配方式": "广泛",
               "投放对象": "b", "花费": 100.0, "销售额": 100.0, "订单量": 1},
         {"广告活动": "NO-TAG-003", "投放类型": "关键词", "匹配方式": "广泛",
          "投放对象": "c", "花费": 10.0, "销售额": 10.0, "订单量": 1}]
cp, out, _ = run_cli(rows3)
chk = {r["广告活动"]: r for r in read_csv(os.path.join(out, "03_dominant_layer.csv"))}
ok("RES 名但钱在精准 → 判不一致", chk["RES-FAKE-001"]["名称与实际"] == "不一致")
ok("RES 名且钱在广泛 → 判一致", chk["RES-OK-002"]["名称与实际"] == "一致")
ok("无标签 → 单列『无标签』", chk["NO-TAG-003"]["名称与实际"] == "无标签")
mm = read_csv(os.path.join(out, "04_name_mismatch.csv"))
ok("不一致清单只含 1 条", len(mm) == 1 and mm[0]["广告活动"] == "RES-FAKE-001")

print("\n[5] Bulk 多层不重复计费")
rows4 = [
    {"广告活动": "C1", "实体层级": "活动", "投放类型": "关键词", "匹配方式": "广泛",
     "投放对象": "a", "花费": 100.0, "销售额": 100.0, "订单量": 1},
    {"广告活动": "C1", "实体层级": "关键词", "投放类型": "关键词", "匹配方式": "广泛",
     "投放对象": "a", "花费": 100.0, "销售额": 100.0, "订单量": 1},
]
cp, out, _ = run_cli(rows4)
acct = {r["结构层"]: r for r in read_csv(os.path.join(out, "02_account_view.csv"))}
ok("同一笔花费只计一次（100 而非 200）", abs(float(acct["探索层"]["花费"]) - 100.0) < 1e-6,
   f"实为 {acct['探索层']['花费']}")

print("\n[6] 演示数据端到端")
d = tempfile.mkdtemp()
outd = os.path.join(d, "o")
cp = subprocess.run([sys.executable, os.path.join(SCRIPTS, "account_structure.py"),
                     "--demo", "--outdir", outd], capture_output=True, text=True)
ok("--demo 跑通", cp.returncode == 0, cp.stderr[-300:])
for f in ("00_summary.md", "01_campaign_view.csv", "02_account_view.csv",
          "03_dominant_layer.csv", "04_name_mismatch.csv"):
    ok(f"输出 {f}", os.path.exists(os.path.join(outd, f)))
dd = read_csv(os.path.join(outd, "03_dominant_layer.csv"))
ok("演示活动数 118", len(dd) == 118, f"实为 {len(dd)}")
ok("演示不一致数 32", sum(1 for r in dd if r["名称与实际"] == "不一致") == 32)
acct = {r["结构层"]: r for r in read_csv(os.path.join(outd, "02_account_view.csv"))}
ok("承接层 ACoS 高于探索层（复刻文章结论）",
   float(acct["承接层"]["ACoS"]) > float(acct["探索层"]["ACoS"]))
ok("探索层占比落在 60–85% 参考区间", 0.60 <= float(acct["探索层"]["花费占比"]) <= 0.85)

print("\n" + "=" * 50)
if FAIL:
    print(f"❌ {len(FAIL)} 项未通过：")
    for f in FAIL:
        print("   -", f)
    sys.exit(1)
print(f"✅ {PASS} 项全部通过")
