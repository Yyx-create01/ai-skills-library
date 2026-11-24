#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""断言校验：演示数据跑出来的结果必须符合预期。

    python3 tests/test_rules.py
"""
import csv
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
FAILED = []


def check(name, cond, detail=""):
    if cond:
        print("  ok   %s" % name)
    else:
        print("  FAIL %s  %s" % (name, detail))
        FAILED.append(name)


def rows(path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main():
    outdir = tempfile.mkdtemp(prefix="diag_test_")
    r = subprocess.run([PY, os.path.join(ROOT, "scripts", "report_diag.py"),
                        "--demo", "--outdir", outdir],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise SystemExit("脚本运行失败")

    top = rows(os.path.join(outdir, "01_todo_list.csv"))
    allh = rows(os.path.join(outdir, "02_all_hits.csv"))
    watch = rows(os.path.join(outdir, "03_watchlist.csv"))
    summary = read_text(os.path.join(outdir, "00_summary.md"))

    print("\n[1] 算例复刻（活动 $200 / ACoS 25% / 客单价 30 / 毛利 35%）")
    check("主活动复刻 花费$200 / 销售额$800 / ACoS 25.00%",
          "花费 $200.00 / 销售额 $800.00 / ACoS 25.00%" in r.stdout,
          [l for l in r.stdout.split("\n") if "SP-精准" in l][:1])

    a = [x for x in allh if x["对象"] == "pan organizer under cabinet"]
    check("A 命中 R1 高花费零订单", bool(a) and "R1" in a[0]["规则编号"],
          a[0]["规则编号"] if a else "未命中")
    check("A 占活动花费 31%", bool(a) and a[0]["活动花费占比"].startswith("31"),
          a[0]["活动花费占比"] if a else "")
    check("A 花费 $62", bool(a) and a[0]["花费"] == "62.00", a[0]["花费"] if a else "")
    check("A 在清单第 1 位", bool(top) and top[0]["对象"] == "pan organizer under cabinet",
          top[0]["对象"] if top else "")

    b = [x for x in allh if x["对象"] == "pot and pan organizer"]
    check("B 命中 R2", bool(b) and "R2" in b[0]["规则编号"],
          b[0]["规则编号"] if b else "未命中")
    check("B ACoS 58.8%", bool(b) and b[0]["ACoS"].startswith("58.8"),
          b[0]["ACoS"] if b else "")

    print("\n[2] 放量机会与样本门槛")
    c = [x for x in allh if x["对象"] == "pan rack for cabinet"]
    check("C 命中 R4 被埋没的好词", bool(c) and "R4" in c[0]["规则编号"],
          c[0]["规则编号"] if c else "未命中")
    check("C 是「机会」不是「高风险」", bool(c) and c[0]["等级"] == "机会",
          c[0]["等级"] if c else "")
    check("C 的判据写明 CVR 12.5%", bool(c) and "CVR=12.5%" in c[0]["判据"],
          c[0]["判据"][:40] if c else "")
    check("C 的判据写明曝光占比 6.0%", bool(c) and "曝光占比=6.0%" in c[0]["判据"],
          c[0]["判据"][:40] if c else "")

    d = [x for x in watch if x["对象"] == "pots and pans organizer drawer"]
    check("D（4 点击 1 单）进观察池", bool(d), "不在观察池")
    check("D 的判据提示样本太小", bool(d) and "样本太小" in d[0]["判据"],
          d[0]["判据"][:40] if d else "")
    check("D 不在待办清单里", not any(x["对象"] == "pots and pans organizer drawer" for x in top))

    e = [x for x in watch if x["对象"] == "cabinet pan storage rack"]
    check("E（$12 / 9 点击 / 0 单）进观察池", bool(e), "不在观察池")
    check("E 的判据提示暂不判断", bool(e) and "暂不判断" in e[0]["判据"],
          e[0]["判据"][:40] if e else "")

    print("\n[3] 结构问题与缺数据源")
    r7 = [x for x in allh if "R7" in x["规则编号"]]
    check("R7 命中广泛匹配活动", bool(r7) and "SP-广泛-厨房-14d" == r7[0]["对象"],
          r7[0]["对象"] if r7 else "未命中")
    check("R7 的 Top3 占比 66%", bool(r7) and "Top3占比=66.0%" in r7[0]["判据"],
          r7[0]["判据"][:40] if r7 else "")
    for rid, label in [("R5", "位置靠后但出单"), ("R8", "单 ASIN 集中度过高"), ("R9", "广告位溢价待评估")]:
        line = [l for l in summary.split("\n") if l.startswith("| %s |" % rid)]
        check("%s %s 被标记跳过（缺数据源）" % (rid, label),
              bool(line) and "跳过" in line[0], line[0] if line else "")
    check("摘要写清 R9 需要广告位报告", "广告位报告" in summary)

    print("\n[4] 清单形态")
    check("待办清单 7 条", len(top) == 7, "实际 %d 条" % len(top))
    check("优先级从 1 连续编号", [x["优先级"] for x in top] == [str(i) for i in range(1, len(top) + 1)],
          [x["优先级"] for x in top])
    check("每条都有验证时点", all(x["验证时点"] for x in top))
    check("每条都有建议动作", all(x["建议动作"] for x in top))
    check("排序按花费×权重（首位是 $62 的 A）", top[0]["花费"] == "62.00", top[0]["花费"])
    check("观察池列出了条数说明", "观察池另有" in summary)

    print("\n[5] 配置可覆盖")
    cfg = json.load(open(os.path.join(ROOT, "rules", "config.json"), encoding="utf-8"))
    for k in ("aov", "gross_margin", "min_clicks", "max_actions", "brand_words", "watch_cap"):
        check("config 含 %s" % k, k in cfg)
    cfg2 = dict(cfg)
    cfg2["aov"] = 100
    cfg2["max_actions"] = 3
    p = os.path.join(outdir, "cfg2.json")
    json.dump(cfg2, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    out2 = os.path.join(outdir, "out2")
    subprocess.run([PY, os.path.join(ROOT, "scripts", "report_diag.py"),
                    "--demo", "--outdir", out2, "--config", p],
                   capture_output=True, text=True)
    top2 = rows(os.path.join(out2, "01_todo_list.csv"))
    check("客单价改成 100 后 A($62) 不再触发 R1",
          not any(x["对象"] == "pan organizer under cabinet" and "R1" in x["规则编号"] for x in top2))
    check("max_actions=3 生效", len(top2) == 3, "实际 %d 条" % len(top2))

    print("\n" + ("全部通过" if not FAILED else "失败 %d 项：%s" % (len(FAILED), FAILED)))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
