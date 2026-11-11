from __future__ import annotations

import argparse
from pathlib import Path

from bs4 import BeautifulSoup


TAGS = [
    ("品类共性", "neutral"),
    ("场景一致", "neutral"),
    ("P0验证", "danger"),
    ("P0验证", "danger"),
    ("方向证据", "warn"),
    ("价值成立", "good"),
    ("稳定疑问", "info"),
]


CSS = """
    .cross-theme-table{min-width:1180px;table-layout:fixed}
    .cross-theme-table col.theme-col{width:12%}
    .cross-theme-table col.own-col,.cross-theme-table col.competitor-col{width:22%}
    .cross-theme-table col.summary-col{width:25%}
    .cross-theme-table col.boundary-col{width:19%}
    .cross-theme-table th.summary-head{background:#dcefe6;color:#15543e;border-bottom-color:#9bc9b5}
    .cross-theme-table th.boundary-head{background:#eef2f5;color:#536170}
    .cross-theme-table td.theme-cell{background:#fbfcfd;color:#22364a}
    .cross-theme-table td.comparison-summary{background:#edf8f2;border-left:4px solid #2b8a63;color:#173f32;font-weight:700;line-height:1.65}
    .cross-theme-table td.comparison-boundary{background:#f7f9fb;color:#617080;font-size:13px;line-height:1.65}
    .comparison-tag{display:inline-block;margin:0 0 7px;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:900;letter-spacing:.03em}
    .comparison-tag.neutral{background:#e5eef8;color:#25587d}
    .comparison-tag.danger{background:#fde9e7;color:#a42c25}
    .comparison-tag.warn{background:#fff0d9;color:#90550c}
    .comparison-tag.good{background:#dcefe6;color:#176447}
    .comparison-tag.info{background:#ece8f8;color:#5b4390}
    .comparison-text{display:block}
"""


def transform(source: Path, destination: Path) -> None:
    soup = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")
    table = soup.select_one("#chapter-十三 table.cross-theme-table")
    if not table:
        raise RuntimeError("未找到主题交叉验证表")

    old_colgroup = table.find("colgroup")
    if old_colgroup:
        old_colgroup.decompose()
    colgroup = soup.new_tag("colgroup")
    for class_name in ["theme-col", "own-col", "competitor-col", "summary-col", "boundary-col"]:
        col = soup.new_tag("col")
        col["class"] = [class_name]
        colgroup.append(col)
    table.insert(0, colgroup)

    headers = table.select("thead th")
    if len(headers) == 5:
        headers[3]["class"] = list(dict.fromkeys((headers[3].get("class") or []) + ["summary-head"]))
        headers[4]["class"] = list(dict.fromkeys((headers[4].get("class") or []) + ["boundary-head"]))

    rows = table.select("tbody tr")
    if len(rows) != len(TAGS):
        raise RuntimeError(f"交叉验证主题数量异常：{len(rows)}")
    for row, (label, status) in zip(rows, TAGS):
        cells = row.find_all("td", recursive=False)
        if len(cells) != 5:
            raise RuntimeError("交叉验证表列数异常")
        cells[0]["class"] = list(dict.fromkeys((cells[0].get("class") or []) + ["theme-cell"]))
        summary = cells[3]
        boundary = cells[4]
        summary["class"] = list(dict.fromkeys((summary.get("class") or []) + ["comparison-summary"]))
        boundary["class"] = list(dict.fromkeys((boundary.get("class") or []) + ["comparison-boundary"]))

        for old_tag in summary.select(".comparison-tag"):
            old_tag.decompose()
        original_html = "".join(str(child) for child in summary.contents)
        summary.clear()
        badge = soup.new_tag("span")
        badge["class"] = ["comparison-tag", status]
        badge.string = label
        text = soup.new_tag("span")
        text["class"] = ["comparison-text"]
        fragment = BeautifulSoup(original_html, "html.parser")
        for child in list(fragment.contents):
            text.append(child.extract())
        summary.append(badge)
        summary.append(text)

    style = soup.find("style")
    if not style or style.string is None:
        raise RuntimeError("未找到报告样式")
    if ".cross-theme-table td.comparison-summary" not in style.string:
        style.string = style.string + CSS

    destination.write_text(str(soup), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    transform(args.source, args.destination)


if __name__ == "__main__":
    main()
