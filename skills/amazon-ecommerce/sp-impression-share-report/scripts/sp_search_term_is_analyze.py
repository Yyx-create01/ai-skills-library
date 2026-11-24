#!/usr/bin/env python3
"""
SP Search Term Impression Share 报告 -> 词级透视 + 反推大盘 + 三问体检

用法:
    python3 sp_search_term_is_analyze.py <报告.csv> [--out 输出目录]
    python3 sp_search_term_is_analyze.py <报告.csv> --check     # 只跑开工前 4 项预检

输出:
    <out>/搜索词透视表_含反推大盘.csv   （词级：聚合值 + 派生指标 + IS/ISR + 市场曝光）
    并在 stdout 打印：透视核对 / 分档覆盖率 / 过度投放检查 / 曝光质量 / 卡方检验

退出码:
    0 = 正常（--check 模式即预检全通过）；1 = 参数缺失或 --check 有硬失败

依赖: pandas numpy（math 为标准库，不依赖 scipy）

口径要点（详见 references/search-term-impression-share-pivot.md）:
  * IS / ISR 是**品牌级、每词唯一**的值，与由哪个 Campaign 投出无关
    -> 流量/钱/转化按词**求和**，IS/ISR 每词**取一个值**
  * IS 是百分数（"0.420%" -> 0.42，即 0.42%），不是小数比例
  * 市场曝光 = 我们的曝光 / (IS/100)，仅在 IS > 0 时成立
  * 反推的是「我们出现过的词」的曝光池，**不是全站大盘**（覆盖率是上限）
"""
import sys, os, re, math
import numpy as np
import pandas as pd

BINS = [0, 0.1, 0.5, 1, 5, 25, 50, 100.01]
LABELS = ["<0.1%", "0.1-0.5%", "0.5-1%", "1-5%", "5-25%", "25-50%", ">=50%"]
TARGET_ACOS = 35.0          # ⚠ 占位阈值，应替换为真实盈亏平衡 ACoS（= 定价毛利率）


def num(s):
    """'$30.24' / '2.170%' / '$0.0' -> float"""
    return pd.to_numeric(s.astype(str).str.replace(r"[$,%]", "", regex=True).str.strip(),
                         errors="coerce")


def chi2_2x2(a, b, c, d):
    """2x2 卡方 -> (chi2, p)。a/b = A组 成功/失败, c/d = B组 成功/失败"""
    n = a + b + c + d
    den = (a + b) * (c + d) * (a + c) * (b + d)
    if den == 0:
        return float("nan"), float("nan")
    chi2 = n * (a * d - b * c) ** 2 / den
    return chi2, math.erfc(math.sqrt(chi2 / 2))       # 1 自由度


def ci95(p, n):
    if n == 0:
        return 0.0, 0.0
    se = math.sqrt(p * (1 - p) / n)
    return p - 1.96 * se, p + 1.96 * se


def load(path):
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]       # 列名带尾随空格是常态
    df["Term"] = (df["Customer Search Term"].astype(str).str.strip().str.lower()
                  .str.replace(r"\s+", " ", regex=True))
    df["IS"] = num(df["Search Term Impression Share"])
    df["ISR"] = num(df["Search Term Impression Rank"])
    for c in ["Impressions", "Clicks", "Spend", "7 Day Total Orders (#)", "7 Day Total Sales"]:
        df[c] = num(df[c])
    return df


def pivot(df):
    p = df.groupby("Term").agg(
        曝光=("Impressions", "sum"), 点击=("Clicks", "sum"), 花费=("Spend", "sum"),
        订单=("7 Day Total Orders (#)", "sum"), 销售额=("7 Day Total Sales", "sum"),
        IS=("IS", "max"), ISR=("ISR", "min"),
        覆盖Campaign=("Campaign Name", "nunique"),
        覆盖AdGroup=("Ad Group Name", "nunique"),
    ).reset_index()
    p["CPC"] = np.where(p["点击"] > 0, p["花费"] / p["点击"], np.nan)
    p["CTR"] = np.where(p["曝光"] > 0, p["点击"] / p["曝光"] * 100, np.nan)
    p["CVR"] = np.where(p["点击"] > 0, p["订单"] / p["点击"] * 100, np.nan)
    p["ACoS"] = np.where(p["销售额"] > 0, p["花费"] / p["销售额"] * 100, np.nan)
    p["ROAS"] = np.where(p["花费"] > 0, p["销售额"] / p["花费"], np.nan)
    p["AOV"] = np.where(p["订单"] > 0, p["销售额"] / p["订单"], np.nan)
    p["市场曝光"] = np.where(p["IS"] > 0, p["曝光"] / (p["IS"] / 100), np.nan)
    p["未拿曝光"] = p["市场曝光"] - p["曝光"]
    p["is_asin"] = p["Term"].str.match(re.compile(r"^b0[a-z0-9]{8}$", re.I), na=False)
    p["band"] = pd.cut(p["IS"], BINS, labels=LABELS, right=False)
    p["词数_"] = p["Term"].str.split().str.len()
    return p


def preflight(df, p):
    """开工前 4 项预检。返回 0 = 全通过，1 = 有硬失败。"""
    print("=" * 78)
    print("开工前预检（任何一项硬失败，先别往下做）")
    print("=" * 78)
    hard = 0
    if df.empty or p.empty:
        print("FAIL: 报表没有数据，不能分析")
        return 1
    for column in ("IS", "ISR", "Impressions", "Clicks", "Spend", "7 Day Total Orders (#)", "7 Day Total Sales"):
        if df[column].isna().any() or (df[column] < 0).any():
            print(f"FAIL: {column} 存在缺失、不可解析或负数；先核输入")
            hard = 1
    if (df["IS"] > 100).any():
        hard = 1

    nrow, nword = len(df), len(p)
    print(f"[1] 行数 {nrow:,} / 词数 {nword:,}（差 {nrow - nword:,}）")
    print("    行多是「同词被不同投放分别命中」-> 记账口径，**与竞争无关**")
    print("    透视必须：按词求和 + 比率用聚合后分子分母重算 + IS/ISR 每词取唯一值")

    g = df.groupby("Term").agg(n_is=("IS", "nunique"), n_isr=("ISR", "nunique"))
    bad_is, bad_isr = int((g["n_is"] > 1).sum()), int((g["n_isr"] > 1).sum())
    if bad_is == 0 and bad_isr == 0:
        print(f"[2] IS/ISR 唯一性 OK —— {nword:,} 词全部只有一个 IS / ISR 值")
    else:
        hard = 1
        print(f"[2] FAIL: IS 多值词 {bad_is} / ISR 多值词 {bad_isr} —— 必须都是 0")
        print("    说明字段口径变了或列错位，先查列名映射")

    mx = float(p["IS"].max())
    if mx <= 100.01:
        print(f"[3] IS 量纲 OK —— 最大 {mx:.3f}（百分数口径，'0.420%' -> 0.42）")
    else:
        hard = 1
        print(f"[3] FAIL: IS 最大 {mx:.3f} > 100 —— 很可能把百分数读成小数，检查 num()")

    bad = []
    for cn, en in [("曝光", "Impressions"), ("点击", "Clicks"), ("花费", "Spend"),
                   ("订单", "7 Day Total Orders (#)"), ("销售额", "7 Day Total Sales")]:
        if abs(p[cn].sum() - df[en].sum()) >= 0.01:
            bad.append(cn)
    if not bad:
        print("[4] 透视对账 OK —— 五列合计与原表完全一致")
    else:
        hard = 1
        print(f"[4] FAIL: 对账不一致 {bad} —— 聚合漏行或重复计行，先回头查")

    print("\n" + ("FAIL: 有硬失败，先修数据" if hard else "PASS: 全部通过，可以开始分析"))
    return hard


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "out"

    df = load(path)
    p = pivot(df)

    result = preflight(df, p)
    if "--check" in sys.argv or result:
        sys.exit(result)
    os.makedirs(out, exist_ok=True)

    OUR, SPEND, SALES = p["曝光"].sum(), p["花费"].sum(), p["销售额"].sum()
    MKT = p["市场曝光"].sum()

    print("=" * 78)
    print(f"时间窗 {df['Start Date'].iloc[0] if 'Start Date' in df else '未知'} ~ "
          f"{df['End Date'].iloc[0] if 'End Date' in df else '未知'} | "
          f"{df['Country'].iloc[0] if 'Country' in df else '未知'}")
    print(f"行 {len(df):,} -> 词 {len(p):,} | 花费 ${SPEND:,.0f} | 订单 {p['订单'].sum():,.0f} | "
          f"销售额 ${SALES:,.0f} | ACoS {SPEND/SALES*100:.1f}%")

    # ---- 核对（透视不丢数）----
    print("\n[核对] 透视 vs 原表")
    for cn, en in [("曝光", "Impressions"), ("点击", "Clicks"), ("花费", "Spend"),
                   ("订单", "7 Day Total Orders (#)"), ("销售额", "7 Day Total Sales")]:
        ok = abs(p[cn].sum() - df[en].sum()) < 0.01
        print(f"  {cn:<4}{p[cn].sum():>14,.2f} vs {df[en].sum():>14,.2f}  {'OK' if ok else 'MISMATCH'}")

    # ---- 唯一性校验（核心假设）----
    g = df.groupby("Term").agg(n_is=("IS", "nunique"), n_isr=("ISR", "nunique"))
    print(f"\n[假设校验] 有多个 IS 值的词 {int((g['n_is']>1).sum())} / 多个 ISR 值的词 "
          f"{int((g['n_isr']>1).sum())}  <- 必须都是 0")

    # ---- Q1 曝光覆盖 ----
    band = p.groupby("band", observed=False).agg(
        词数=("曝光", "size"), 我们曝光=("曝光", "sum"), 市场曝光=("市场曝光", "sum"),
        花费=("花费", "sum"), 销售额=("销售额", "sum"))
    band["覆盖率%"] = band["我们曝光"] / band["市场曝光"] * 100
    band["我们曝光占比%"] = band["我们曝光"] / OUR * 100
    band["ACoS%"] = band["花费"] / band["销售额"] * 100
    print("\n[Q1] 曝光覆盖（反推大盘）")
    print(f"  市场曝光池(仅我们出现过的词) {MKT:,.0f} | 我们 {OUR:,.0f} | "
          f"整体覆盖率 {OUR/MKT*100:.3f}%  <- 上限，真实更低")
    print(f"  曝光加权平均份额 Σ(impr*IS)/Σimpr = {(p['曝光']*p['IS']).sum()/OUR:.2f}% | "
          f"词级中位份额 {p['IS'].median():.2f}%")
    print(band.round(2).to_string())

    # ---- Q2 过度投放 ----
    zero = p[p["订单"] == 0]
    print("\n[Q2] 过度投放检查")
    print(f"  零单词 {len(zero):,} ({len(zero)/len(p)*100:.0f}%) | 曝光 {zero['曝光'].sum()/OUR*100:.1f}% | "
          f"花费 ${zero['花费'].sum():,.0f} ({zero['花费'].sum()/SPEND*100:.1f}%)")
    h = p[(p["IS"] >= 25) & (p["ACoS"] > TARGET_ACOS)]
    h0 = p[(p["IS"] >= 25) & (p["订单"] == 0)]
    print(f"  IS>=25% 且 ACoS>{TARGET_ACOS}%: {len(h)} 词 / ${h['花费'].sum():,.0f}  <- 系统性过度投放信号")
    print(f"  IS>=25% 且零单: {len(h0):,} 词 / ${h0['花费'].sum():,.0f}  <- 买到位置没买到转化")
    cb = pd.cut(p["覆盖Campaign"], [0, 1, 2, 4, 9, 10 ** 9],
                labels=["1个", "2个", "3-4个", "5-9个", "10+个"])
    icc = p.groupby(cb, observed=False).agg(词数=("曝光", "size"), 曝光=("曝光", "sum"),
                                            花费=("花费", "sum"), 点击=("点击", "sum"),
                                            销售额=("销售额", "sum"))
    icc["CPC"] = icc["花费"] / icc["点击"]
    icc["ACoS%"] = icc["花费"] / icc["销售额"] * 100
    print("  同词多投放的**行数分布**（描述性统计，解释「行数≠词数」，与竞争无关）:")
    print(icc.round(2).to_string())
    print("  🔴 红线：同一个词放在多个投放里**不会产生内部竞争**（Amazon 不让同一广告主自己跟自己竞价）。"
          "禁止把这组数字写成内部竞争 / 自己跟自己抢；也禁止拿 CPC 随分桶上升当证据"
          "（混淆变量：多活动覆盖的词天然是核心大词，本来就贵）。只当描述性统计用。")

    # ---- Q3 曝光质量 ----
    print("\n[Q3] 曝光质量")
    for lbl, gg in [("文字搜索词", p[~p["is_asin"]]), ("ASIN商品页", p[p["is_asin"]])]:
        print(f"  {lbl:<10} {len(gg):>5}词 | 曝光 {gg['曝光'].sum()/OUR*100:>5.1f}% | "
              f"花费 ${gg['花费'].sum():>7.0f} | ACoS {gg['花费'].sum()/gg['销售额'].sum()*100:>5.1f}% | "
              f"CVR {gg['订单'].sum()/gg['点击'].sum()*100:>5.2f}%")
    for lbl, m in [("主导 IS>=50%", p["IS"] >= 50), ("混战 1-50%", (p["IS"] >= 1) & (p["IS"] < 50)),
                   ("路过 <1%", p["IS"] < 1)]:
        gg = p[m]
        print(f"  {lbl:<14} 曝光 {gg['曝光'].sum()/OUR*100:>5.1f}% | 销售额 "
              f"{gg['销售额'].sum()/SALES*100:>5.1f}% | ACoS {gg['花费'].sum()/gg['销售额'].sum()*100:>5.1f}%")

    # ---- 排名 vs 份额（赢家通吃）----
    rb = pd.cut(p["ISR"], [0, 1, 3, 10, 20, 50, 10 ** 9],
                labels=["1", "2-3", "4-10", "11-20", "21-50", ">50"])
    R = p.groupby(rb, observed=False).agg(词数=("曝光", "size"), 均份额=("IS", "mean"),
                                          曝光=("曝光", "sum"), 点击=("点击", "sum"),
                                          花费=("花费", "sum"), 销售额=("销售额", "sum"))
    R["ACoS%"] = R["花费"] / R["销售额"] * 100
    R["CVR%"] = p.groupby(rb, observed=False).apply(
        lambda x: x["订单"].sum() / x["点击"].sum() * 100, include_groups=False)
    print("\n[排名 vs 份额] 份额是否赢家通吃")
    print(R.round(2).to_string())

    # ---- 位置诊断：市场地位四象限 ----
    mt = p[p["市场曝光"] > 0]["市场曝光"].quantile(0.75)   # 中位数太低(实测仅 32)，必须用 P75
    QUAD = {"大市场·高份额(护城河)": (p["市场曝光"] >= mt) & (p["IS"] >= 25),
            "大市场·低份额(打不进)": (p["市场曝光"] >= mt) & (p["IS"] < 25),
            "小市场·高份额(利基主导)": (p["市场曝光"] < mt) & (p["IS"] >= 25),
            "小市场·低份额(陪跑)": (p["市场曝光"] < mt) & (p["IS"] < 25)}
    print(f"\n[市场地位四象限] 阈值 市场P75={mt:,.0f} × 份额25%")
    for n, m in QUAD.items():
        gg = p[m]
        if not len(gg):
            continue
        print(f"  {n:<22} 词{len(gg):>5} 占市场{gg['市场曝光'].sum()/MKT*100:>5.1f}% "
              f"份额{gg['曝光'].sum()/gg['市场曝光'].sum()*100:>6.2f}% "
              f"花费{gg['花费'].sum()/SPEND*100:>5.1f}% "
              f"销售额{gg['销售额'].sum()/SALES*100:>5.1f}% "
              f"ACoS {gg['花费'].sum()/gg['销售额'].sum()*100:>5.1f}%")

    # ---- 覆盖缺口（按市场规模五分位）----
    qq = pd.qcut(p["市场曝光"], 5, labels=["Q1最小", "Q2", "Q3", "Q4", "Q5最大"])
    QG = p.groupby(qq, observed=False).apply(lambda g: pd.Series({
        "词数": len(g), "占市场%": g["市场曝光"].sum() / MKT * 100,
        "份额%": g["曝光"].sum() / g["市场曝光"].sum() * 100 if g["市场曝光"].sum() else np.nan,
        "花费%": g["花费"].sum() / SPEND * 100,
        "ACoS%": g["花费"].sum() / g["销售额"].sum() * 100 if g["销售额"].sum() else np.nan}),
        include_groups=False)
    print("\n[覆盖缺口] 按市场规模五分位 —— 份额单调递减即「市场越大份额越低」")
    print(QG.round(2).to_string())

    # ---- 资源错位（⚠ 基准是规范性假设，不是客观事实）----
    print("\n[资源错位] 应得花费 = 总花费 × 该词销售额占比")
    print("  ⚠ 「按销售额占比分配」是规范性假设，真实目标应是边际利润最大化 ->")
    print("     换基准数字差异巨大，只能写「参考量级」，不能写成「错误金额」")
    for nm, w in [("按销售额占比", p["销售额"]), ("按订单数占比", p["订单"]),
                  ("按点击占比", p["点击"])]:
        mis = (p["花费"] - SPEND * w / w.sum()).clip(lower=0).sum()
        print(f"    {nm:<12} 需重分配 ${mis:>9,.0f}  ({mis/SPEND*100:>5.1f}%)")
    p["错位"] = p["花费"] - SPEND * p["销售额"] / SALES
    mb = p.groupby(pd.cut(p["IS"], BINS, labels=LABELS, right=False),
                   observed=False)["错位"].sum()
    print("  按份额档（正=超投 负=欠投）: " +
          " | ".join(f"{k} ${v:,.0f}" for k, v in mb.items()))

    # ---- 竞价机会 ----
    opportun = p[(p["IS"] < 5) & (p["订单"] >= 1) & (p["ACoS"] <= TARGET_ACOS)]
    print(f"\n[竞价机会] 低份额(IS<5%)+有单+ACoS<={TARGET_ACOS}%: {len(opportun)} 词 | "
          f"花费 ${opportun['花费'].sum():,.0f} | 订单 {opportun['订单'].sum():,.0f} | "
          f"销售额 ${opportun['销售额'].sum():,.0f} | ACoS "
          f"{opportun['花费'].sum()/opportun['销售额'].sum()*100:.1f}%")
    print("  ⚠ 若要外推增量，必须标注为【情景估算非预测】（新增曝光质量更差，实际打折）")

    # ---- 过度投放 vs 无效投放（用词纪律，勿混）----
    print("\n[用词纪律] 「无效投放」(waste) 本报告能直接证；「过度投放」需要盈亏平衡 ACoS")
    print("  = 定价毛利率。缺它就写「判定不了」，并给敏感性表：")
    for m_ in [0.25, 0.30, 0.35, 0.45]:
        over = p[(p["ACoS"] > m_ * 100)].fillna({"ACoS": 1e9})
        sp_ = over["花费"].sum() + zero["花费"].sum()
        print(f"    毛利率 {m_*100:.0f}% -> 超线花费占比 {sp_/SPEND*100:>5.1f}%")
    print("  ⚠ CPC 也有选择偏差: 分母只含「赢到的点击」，输掉的高价流量不可见 -> "
          "不能由「CPC 各档持平」推出「不是买不起、是转化问题」")

    # ---- 曝光质量：三类战场 + 商品页 ----
    print("\n[三类战场明细] 占用度 vs 产出 vs 流量质量")
    for lbl, m in [("主导 IS>=50%", p["IS"] >= 50), ("混战 1-50%", (p["IS"] >= 1) & (p["IS"] < 50)),
                   ("路过 <1%", p["IS"] < 1)]:
        gg = p[m]
        if not gg["点击"].sum():
            continue
        print(f"  {lbl:<14} 曝光{gg['曝光'].sum()/OUR*100:>5.1f}% 销售额{gg['销售额'].sum()/SALES*100:>5.1f}% "
              f"CTR{gg['点击'].sum()/gg['曝光'].sum()*100:>5.2f}% "
              f"CVR{gg['订单'].sum()/gg['点击'].sum()*100:>6.2f}% "
              f"CPC${gg['花费'].sum()/gg['点击'].sum():>5.3f} "
              f"AOV${gg['销售额'].sum()/gg['订单'].sum() if gg['订单'].sum() else 0:>6.2f}")

    # ---- 显著性（把"方向性"升级为"已证实"）----
    print("\n[显著性检验] 观察性比例差异，不能证明因果或业务有效")
    pairs = [("主导(IS>=50%) vs 路过(IS<1%)", p[p["IS"] >= 50], p[p["IS"] < 1]),
             ("文字词 vs ASIN商品页", p[~p["is_asin"]], p[p["is_asin"]]),
             ("含pack vs 不含pack", p[p["Term"].str.contains(r"\bpack", case=False, na=False)],
              p[~p["Term"].str.contains(r"\bpack", case=False, na=False)])]
    for name, ga, gb in pairs:
        ca, ia = int(ga["订单"].sum()), int(ga["点击"].sum())
        cb_, ib = int(gb["订单"].sum()), int(gb["点击"].sum())
        if ia <= 0 or ib <= 0 or not (0 <= ca <= ia and 0 <= cb_ <= ib):
            print(f"  {name}: 样本缺失或订单不适合作为二项成功计数，跳过")
            continue
        _, pv = chi2_2x2(ca, ia - ca, cb_, ib - cb_)
        la, ua = ci95(ca / ia, ia)
        lb, ub = ci95(cb_ / ib, ib)
        verdict = "观察性差异显著（非因果）" if pv < 0.05 else "不显著"
        print(f"  {name:<28} CVR {ca/ia*100:5.2f}% [{la*100:.2f},{ua*100:.2f}] vs "
              f"{cb_/ib*100:5.2f}% [{lb*100:.2f},{ub*100:.2f}]  p={pv:.2e}  {verdict}")

    # ---- 导出 ----
    dest = os.path.join(out, "搜索词透视表_含反推大盘.csv")
    p.sort_values("花费", ascending=False).to_csv(dest, index=False, encoding="utf-8-sig")
    print(f"\n已导出: {dest}")
    print("⚠ 局限: 反推仅覆盖「我们出现过的词」；IS 为 2 位小数，低份额档相对误差大；"
          f"ACoS 目标线 {TARGET_ACOS}% 为占位值，应替换为真实盈亏平衡 ACoS")


if __name__ == "__main__":
    main()
