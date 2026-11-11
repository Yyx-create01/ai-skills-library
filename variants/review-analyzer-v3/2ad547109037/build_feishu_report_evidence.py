"""Convert persisted Feishu exports into report-ready Listing, Alexa, and demographic evidence."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


LISTING_PATTERNS = {
    "pack_transparency": ("装箱数量透明", r"package content|includes?\s+\d+|\d+\s*pcs"),
    "material_claim": ("镀锡铜/材料声称", r"tinned copper|copper core"),
    "crimp_strength": ("压接牢固/防拉脱声称", r"secure crimp|strong crimp|prevent.{0,20}pull.?out|firm grip"),
    "heat_environment": ("耐热/海事/户外声称", r"heat resistant|marine|outdoor|waterproof|corrosion"),
    "tool_instruction": ("工具或压接步骤", r"crimping tool|crimper|strip.{0,20}wire"),
    "removable": ("可拆卸连接", r"disconnect|removable|multiple insertions"),
    "color_code": ("颜色与线规识别", r"color.?coded|red.{0,30}blue.{0,30}yellow"),
    "application_stack": ("多场景堆叠", r"automotive|household|boat|trailer|industrial"),
}


def parse_original(row):
    try:
        return json.loads(row.get("_original_fields") or "{}")
    except json.JSONDecodeError:
        return {}


def text_value(value):
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        values = []
        for item in value:
            if isinstance(item, dict):
                values.append(str(item.get("text") or item.get("name") or item.get("url") or ""))
            else:
                values.append(str(item))
        return ", ".join(item for item in values if item)
    if isinstance(value, dict):
        return str(value.get("text") or value.get("name") or value.get("url") or "")
    if isinstance(value, str) and value[:1] in "[{":
        try:
            return text_value(json.loads(value))
        except json.JSONDecodeError:
            pass
    return str(value).strip()


def attachment_meta(value):
    if isinstance(value, str) and value[:1] in "[{":
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []
    if not isinstance(value, list):
        return []
    return [{
        "name": str(item.get("name") or ""),
        "size": int(item.get("size") or 0),
        "file_token": str(item.get("file_token") or ""),
    } for item in value if isinstance(item, dict)]


def number(value):
    try:
        return float(str(value).replace("%", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--listing", required=True)
    parser.add_argument("--alexa", required=True)
    parser.add_argument("--demographics", required=True)
    parser.add_argument("--our-asins", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    our_asins = {item.strip().upper() for item in args.our_asins.split(",") if item.strip()}

    listing_items = []
    pattern_counts = Counter()
    for row in read_csv(args.listing):
        fields = parse_original(row)
        asin = (row.get("asin") or text_value(fields.get("ASIN"))).upper()
        bullets = [text_value(fields.get(f"五点{i}")) for i in range(1, 6)]
        listing_title = text_value(row.get("review_title") or fields.get("标题"))
        combined = " ".join([listing_title, *bullets])
        matched = []
        for pattern_id, (label, pattern) in LISTING_PATTERNS.items():
            if re.search(pattern, combined, re.I):
                matched.append({"pattern_id": pattern_id, "label": label})
                if asin not in our_asins:
                    pattern_counts[pattern_id] += 1
        listing_items.append({
            "asin": asin,
            "is_ours": asin in our_asins,
            "brand": text_value(fields.get("卖家/品牌") or fields.get("品牌")),
            "product_name": text_value(fields.get("品名")),
            "category": text_value(fields.get("品类")),
            "title": listing_title,
            "bullets": [item for item in bullets if item],
            "price": text_value(fields.get("售价")),
            "rating": text_value(row.get("rating") or fields.get("评分")),
            "review_count": text_value(row.get("review_count") or fields.get("评论数")),
            "image_count": number(fields.get("图片数")) or 0,
            "aplus_status": text_value(fields.get("A+内容")),
            "main_image_url": text_value(fields.get("主图URL")),
            "main_preview": attachment_meta(fields.get("主图预览")),
            "secondary_images": attachment_meta(fields.get("副图预览")),
            "aplus_previews": attachment_meta(fields.get("A+图片预览")),
            "matched_patterns": matched,
        })

    competitor_count = sum(not item["is_ours"] for item in listing_items)
    listing_pattern_summary = [{
        "pattern_id": pattern_id,
        "label": label,
        "competitor_count": pattern_counts[pattern_id],
        "competitor_share_pct": round(pattern_counts[pattern_id] / competitor_count * 100, 1) if competitor_count else 0,
    } for pattern_id, (label, _) in LISTING_PATTERNS.items()]
    listing_pattern_summary.sort(key=lambda item: item["competitor_count"], reverse=True)

    alexa_items = []
    for row in read_csv(args.alexa):
        fields = parse_original(row)
        asin = (row.get("asin") or text_value(fields.get("ASIN"))).upper()
        questions = [text_value(fields.get(f"问题{i}")) for i in range(1, 11)]
        alexa_items.append({
            "asin": asin,
            "is_ours": asin in our_asins,
            "brand": text_value(fields.get("品牌")),
            "product_name": text_value(fields.get("品名")),
            "questions": [item for item in questions if item],
        })

    demographic_rows = defaultdict(lambda: defaultdict(list))
    demographic_totals = {}
    for row in read_csv(args.demographics):
        fields = parse_original(row)
        asin = (row.get("asin") or text_value(fields.get("ASIN"))).upper()
        dimension = text_value(fields.get("人口统计类型"))
        segment = text_value(fields.get("人口统计"))
        if not asin or not dimension or not segment:
            continue
        demographic_totals[asin] = int(number(fields.get("买家总数")) or 0)
        demographic_rows[asin][dimension].append({
            "segment": segment,
            "buyer_share_pct": number(fields.get("唯一身份买家：占此人口统计群体的总数的百分比")),
            "buyer_count": int(number(fields.get("独立买家：该客群用户数")) or 0),
            "ordered_units_share_pct": number(fields.get("订购件数：该客群订单总占比%")),
            "ordered_units": int(number(fields.get("订购件数：该细分客群下单量")) or 0),
        })
    demographics = []
    for asin, dimensions in demographic_rows.items():
        for values in dimensions.values():
            values.sort(key=lambda item: item["buyer_share_pct"] or 0, reverse=True)
        demographics.append({
            "asin": asin,
            "buyer_total": demographic_totals.get(asin, 0),
            "dimensions": dict(dimensions),
        })
    demographics.sort(key=lambda item: item["asin"])

    our_listings = [item for item in listing_items if item["is_ours"]]
    secondary_signatures = defaultdict(list)
    for item in our_listings:
        for image in item["secondary_images"]:
            secondary_signatures[(image["name"], image["size"])].append(item["asin"])
    repeated_secondary_assets = [{
        "name": name,
        "size": size,
        "asins": sorted(asins),
    } for (name, size), asins in secondary_signatures.items() if len(asins) > 1]

    output = {
        "methodology": {
            "listing_records": len(listing_items),
            "alexa_records": len(alexa_items),
            "demographic_rows": sum(len(values) for dims in demographic_rows.values() for values in dims.values()),
            "boundary": "Listing rating and review_count are the product-level values recorded in Feishu. The review corpus is a star-stratified sample, so its star distribution, sample mean, and low-star share must not replace these product-level values. Listing and Alexa describe information architecture; demographics describe buyer composition and do not establish purchase causality or task demand.",
        },
        "our_listings": our_listings,
        "competitor_listings": [item for item in listing_items if not item["is_ours"]],
        "listing_pattern_summary": listing_pattern_summary,
        "our_visual_reuse": {
            "repeated_secondary_assets": repeated_secondary_assets,
            "boundary": "Matching filename and file size indicate likely asset reuse; visual identity still requires image inspection.",
        },
        "our_alexa": [item for item in alexa_items if item["is_ours"]],
        "competitor_alexa": [item for item in alexa_items if not item["is_ours"]],
        "our_product_demographics": demographics,
    }
    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
