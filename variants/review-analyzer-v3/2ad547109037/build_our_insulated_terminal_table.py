import csv
import json
from pathlib import Path

import build_insulated_terminal_competitor_table as insulated


base = insulated.base
OUTPUT_DIR = base.ROOT / "output" / "our-insulated-terminal-selling-points-20260724"
INPUT_CSV = OUTPUT_DIR / "自有产品绝缘接线端子_listing数据.csv"


def text_value(value):
    if value is None:
        return ""
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or item.get("name") or ""))
            else:
                parts.append(str(item))
        return ",".join(part for part in parts if part)
    if isinstance(value, dict):
        return str(value.get("text") or value.get("name") or "")
    return str(value)


def build_input_csv():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    records = json.loads(base.RAW_JSON.read_text(encoding="utf-8"))
    fields_to_export = [
        "卖家/品牌", "ASIN", "品名", "品类", "listing标签", "售价", "原价", "标题",
        "五点1", "五点2", "五点3", "五点4", "五点5", "主图预览", "副图预览",
        "A+图片预览", "Amazon链接", "评分", "评论数", "BSR大类排名", "子类目",
        "子类排名", "图片数", "A+内容", "主图URL", "Coupon/Deal", "抓取时间", "日期",
        "品牌", "父记录",
    ]
    selected = []
    for record in records:
        fields = record.get("fields", {})
        tags = text_value(fields.get("listing标签"))
        brand = (text_value(fields.get("品牌")) + " " + text_value(fields.get("卖家/品牌"))).upper()
        if "绝缘接线端子" not in tags or "HAISSTRONICA" not in brand:
            continue
        row = {key: text_value(fields.get(key)) for key in fields_to_export}
        row["listing标签"] = "绝缘接线端子"
        selected.append(row)
    selected.sort(key=lambda row: (row.get("品类", ""), row.get("品名", ""), row.get("ASIN", "")))
    with INPUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields_to_export)
        writer.writeheader()
        writer.writerows(selected)
    return len(selected)


def main():
    count = build_input_csv()
    base.CATEGORY_LABEL = "绝缘接线端子"
    base.RECORD_LABEL = "自有产品"
    base.TABLE_SHEET_NAME = "自有产品卖点表"
    base.SOURCE_CSV = INPUT_CSV
    base.OUTPUT_DIR = OUTPUT_DIR
    base.OUTPUT_XLSX = OUTPUT_DIR / f"自有产品绝缘接线端子_{count}个ASIN卖点表.xlsx"
    base.OUTPUT_CSV = OUTPUT_DIR / f"自有产品绝缘接线端子_{count}个ASIN卖点表.csv"
    base.main()


if __name__ == "__main__":
    main()
