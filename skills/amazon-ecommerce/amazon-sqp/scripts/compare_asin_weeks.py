"""Compare two adjacent weeks of Chinese Amazon ASIN-view CSV exports (one marketplace)."""
import argparse
import csv
import hashlib
import os
import re
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

PAIRS = {
    "曝光": ("曝光：曝光总量", "曝光量：ASIN 计数"),
    "点击": ("点击量：总次数", "点击量：ASIN 数量"),
    "加购": ("购物车添加：总数", "加购：ASIN 数量"),
    "购买": ("购买：下单总数", "下单成交：ASIN 数量"),
}
PRICES = {"市场购买中位价": "购买次数：价格（中位数）", "本品购买中位价": "购买：ASIN 价格（中位数）"}
RATIOS = {"点击/曝光": ("点击", "曝光"), "加购/点击": ("加购", "点击"),
          "购买/加购": ("购买", "加购"), "购买/点击": ("购买", "点击")}


def numeric(value, count=True):
    value = value.strip().replace(",", "")
    if value in ("", "-", "—", "N/A"):
        return None
    n = Decimal(value)
    if not n.is_finite() or n < 0 or (count and n != n.to_integral_value()):
        raise ValueError(f"无效数值 {value}")
    return int(n) if count else n


def ratio(x, y):
    return None if x is None or y in (None, 0) else round(x / y, 8)


def load_export(path, market, weeks):
    if path.suffix.lower() != ".csv" or not path.name.upper().startswith(market + "_"):
        raise ValueError(f"{path.name} 请使用同站点、保留站点前缀的官方 CSV")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        banner = fh.readline()
        ident = re.search(r'\bASIN\s*=\s*\[\s*"([A-Z0-9]{10})"\s*\]', banner)
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", banner)
        if not ident or len(dates) != 2:
            raise ValueError(f"{path.name} 缺少单一 ASIN 或完整周期")
        start, end = map(date.fromisoformat, dates)
        if end not in weeks or start != end - timedelta(days=6):
            raise ValueError(f"{path.name} 不是指定的完整周")
        reader = csv.DictReader(fh, strict=True)
        required = {"报告日期", "搜索查询", "搜索查询量", *(s for v in PAIRS.values() for s in v)}
        missing = required.difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name} 缺少字段 {sorted(missing)}")
        records = {}
        for raw in reader:
            if None in raw or None in raw.values() or raw["报告日期"].strip() != end.isoformat():
                raise ValueError(f"{path.name} 行 {reader.line_num + 1} 列数或期间不一致")
            term = raw["搜索查询"].strip()
            if not term or term in records:
                raise ValueError(f"{path.name} 空词或重复词 {term!r}")
            row = {"查询量": numeric(raw["搜索查询量"])}
            for stage, (whole, own) in PAIRS.items():
                row["市场" + stage] = numeric(raw[whole])
                row["本品" + stage] = numeric(raw[own])
                row[stage + "份额"] = ratio(row["本品" + stage], row["市场" + stage])
            for name, header in PRICES.items():
                row[name] = numeric(raw.get(header, ""), count=False)
            for side in ("本品", "市场"):
                for metric, (n, d) in RATIOS.items():
                    row[side + metric] = ratio(row[side + n], row[side + d])
            records[term] = row
    return (ident[1], end), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--market", required=True)
    parser.add_argument("--week-end", type=date.fromisoformat, required=True)
    parser.add_argument("--expected-asin", action="append", default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    weeks = [args.week_end - timedelta(days=7), args.week_end]
    if args.week_end.weekday() != 5:
        parser.error("周报截止日须为周六")
    if args.out.resolve() in {f.resolve() for f in args.files}:
        parser.error("输出不能覆盖输入")
    exports, fingerprints = {}, set()
    for path in args.files:
        digest = hashlib.sha256(path.read_bytes()).digest()
        if digest in fingerprints:
            continue
        fingerprints.add(digest)
        key, rows = load_export(path, args.market.upper(), weeks)
        if key in exports and exports[key] != rows:
            parser.error(f"{key} 存在两个不同版本，请指定要用的导出")
        exports[key] = rows

    candidates = sorted(set(args.expected_asin) | {asin for asin, _ in exports})
    fields = ["查询量", *(side + k for k in PAIRS for side in ("市场", "本品")),
              *(k + "份额" for k in PAIRS), *PRICES,
              *(side + k for side in ("本品", "市场") for k in RATIOS)]
    headers = ["站点", "ASIN", "搜索查询", "上期截止", "本期截止", "上期状态", "本期状态",
               *(p + f for p in ("上期", "本期") for f in fields), "购买份额变化_百分点"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with temp.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=headers)
            writer.writeheader()
            for asin in candidates:
                pair = [exports.get((asin, w)) for w in weeks]
                print(asin, *(f"{w} {'未提供' if r is None else str(len(r)) + ' 词'}" for w, r in zip(weeks, pair)))
                terms = set(pair[0] or {}).union(pair[1] or {})
                for term in sorted(terms) or [""]:
                    result = dict(zip(headers[:5], [args.market.upper(), asin, term, *weeks]))
                    for p, report in zip(("上期", "本期"), pair):
                        if report is None:
                            status = "未提供报表"
                        elif not report:
                            status = "报表无明细"
                        elif term not in report:
                            status = "该词未展示"
                        else:
                            status = "已展示"
                            result.update({p + k: v for k, v in report[term].items()})
                        result[p + "状态"] = status
                    a, b = (result.get(p + "购买份额") for p in ("上期", "本期"))
                    if a is not None and b is not None:
                        result["购买份额变化_百分点"] = round((b-a)*100, 6)
                    writer.writerow(result)
        os.replace(temp, args.out)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

