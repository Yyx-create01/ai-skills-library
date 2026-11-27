"""Join a niche workbook and same-week Amazon Brand Analytics exports. Python 3 + openpyxl."""
import argparse
import csv
import os
import tempfile
from pathlib import Path

from openpyxl import load_workbook


COUNTS = {
    "曝光": ("Impressions", "曝光：曝光总量", "曝光: 曝光品牌数量"),
    "点击": ("Clicks", "点击量：总次数", "点击量：点击的品牌数"),
    "加购": ("Cart Adds", "购物车添加：总数", "加入购物车：涉及品牌数"),
    "购买": ("Purchases", "购买：下单总数", "购买次数：品牌数量"),
}
TOP_ZH = [
    ("点击量第1的商品：ASIN", "点击量最高的商品：点击份额", "点击量第1的商品：转化贡献占比"),
    ("点击量第2的商品：ASIN", "点击量第二的商品：点击份额", "热门点击商品第2名：转化贡献占比"),
    ("点击量第三的商品：ASIN", "点击量第三的商品：点击份额", "点击量第3的商品：转化贡献占比"),
]


def number(value):
    if value is None or str(value).strip() in ("", "—", "-"):
        return None
    return float(str(value).strip().replace(",", "").rstrip("%"))


def rate(n, d):
    return n / d if n is not None and d is not None and d > 0 else None


def column(headers, *aliases):
    for name in aliases:
        if name in headers:
            return name
    raise ValueError(f"缺字段 {aliases}；请按字段含义映射表头后重试。")


def niche(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(book["Niche源数据"].values)
        headers = list(next(rows))
        keys = ["搜索词", "搜索量（过去 360 天）", "搜索转化率（过去 360 天）"]
        idx = [headers.index(k) for k in keys]
        data = {}
        for row in rows:
            term, volume, cvr = (row[i] for i in idx)
            if not term:
                continue
            term = str(term).strip()
            if term in data:
                raise ValueError(f"细分市场搜索词重复：{term}")
            volume = number(volume)
            # Excel percentages are stored as fractions; text ending in % is in points.
            frac = number(cvr)
            if isinstance(cvr, str) and cvr.strip().endswith("%"):
                frac /= 100
            if frac is not None and not 0 <= frac <= 1:
                raise ValueError(f"搜索转化率单位错误：{term}")
            data[term] = {"细分搜索量360天": volume, "估算购买360天":
                          volume * frac if volume is not None and frac is not None else None}
        if not data:
            raise ValueError("细分市场搜索词为空")
        return data
    finally:
        book.close()


def match_export(path, terms, day, kind):
    if path.suffix.lower() != ".csv":
        raise ValueError("请使用下载完成的 CSV")
    matches = {}
    scanned = 0
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, strict=True)
        headers = next(reader)
        query_names = ("搜索查询", "Search Query") if kind == "sqp" else ("搜索词", "Search Term")
        if not set(query_names).intersection(headers):
            headers = next(reader)
        query = headers.index(column(headers, *query_names))
        date = headers.index(column(headers, "报告日期", "Reporting Date", "Report Date"))
        fields = {}
        if kind == "sqp":
            for label, (en, total, brand) in COUNTS.items():
                fields["市场"+label] = column(headers, total, f"{en}: Total Count")
                fields["品牌"+label] = column(headers, brand, f"{en}: Brand Count")
        else:
            for i, zh in enumerate(TOP_ZH, 1):
                for label, local, en in zip(("ASIN", "点击份额%", "转化份额%"), zh,
                                            ("ASIN", "Click Share", "Conversion Share")):
                    fields[f"TOP{i}{label}"] = column(headers, local, f"点击量最高的商品 #{i}："+label.rstrip("%"),
                        f"#{i} Clicked ASIN" if en == "ASIN" else f"#{i} {en}", f"Top Clicked Product #{i}: {en}")
        indices = {k: headers.index(v) for k, v in fields.items()}
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers) or row[date].strip() != day:
                raise ValueError(f"{path.name} 第 {reader.line_num} 行字段数或报告日期不符")
            scanned += 1
            term = row[query].strip()
            if term not in terms:
                continue
            if term in matches:
                raise ValueError(f"{path.name} 同词同期重复：{term}")
            matches[term] = {k: row[j] if k.endswith("ASIN") else number(row[j]) for k,j in indices.items()}
    if not scanned:
        raise ValueError(f"{path.name} 没有明细")
    return matches, scanned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("niche","sqp","out"):
        parser.add_argument("--"+key, required=True, type=Path)
    parser.add_argument("--top", type=Path)
    parser.add_argument("--week-end", required=True, help="YYYY-MM-DD")
    args = parser.parse_args()
    sources = [args.niche,args.sqp] + ([args.top] if args.top else [])
    if args.out.resolve() in [p.resolve() for p in sources]:
        parser.error("输出路径不能覆盖输入")
    terms = niche(args.niche)
    sq, n = match_export(args.sqp, terms, args.week_end, "sqp")
    top, m = match_export(args.top, terms, args.week_end, "top") if args.top else ({}, 0)
    rows = []
    for q, market in terms.items():
        r = {"搜索词":q,"周末":args.week_end,**market,"SQP覆盖":q in sq,
             "热门词覆盖":("已展示" if q in top else "未展示") if args.top else "未提供",
             **sq.get(q,{}),**top.get(q,{})}
        for scope in ("品牌","市场"):
            r[scope+"点击/曝光"] = rate(r.get(scope+"点击"),r.get(scope+"曝光"))
            r[scope+"购买/点击"] = rate(r.get(scope+"购买"),r.get(scope+"点击"))
        for col, label in [("点击/曝光","相对点击率A"),("购买/点击","相对点击后购买率B")]:
            r[label] = rate(r["品牌"+col],r["市场"+col])
        r["同点击量购买差距参考"] = (r["品牌点击"]*r["市场购买/点击"]-r["品牌购买"]
            if r.get("品牌点击") is not None and r.get("品牌购买") is not None and r["市场购买/点击"] is not None else None)
        rows.append(r)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    headers = list(dict.fromkeys(key for row in rows for key in row))
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8-sig",newline="",dir=args.out.parent,delete=False) as fh:
        writer = csv.DictWriter(fh,fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(fh.name,args.out)
    print(f"词池 {len(terms)}；SQP {len(sq)}/{n} 行；热门词 {len(top)}/{m} 行；三表交集 {len(sq.keys() & top.keys())}")


if __name__ == "__main__":
    main()
