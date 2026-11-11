from __future__ import annotations

import argparse
import csv
from pathlib import Path

from bs4 import BeautifulSoup


REVIEW_IDS = ["R3BF53Z293I0ZY", "R34OM7W3CH8MWQ", "R1TI2SJFAT8HP3"]


SAMPLE_PANEL = """
<div class="panel">
  <h3>本品评论库样本构成（仅描述样本）</h3>
  <div class="sample-star-grid">
    <span><strong>★5</strong>20 · 83.3%</span>
    <span><strong>★4</strong>2 · 8.3%</span>
    <span><strong>★3</strong>2 · 8.3%</span>
    <span><strong>★2</strong>0 · 0.0%</span>
    <span><strong>★1</strong>0 · 0.0%</span>
  </div>
  <p class="note">这是按星级分层抓取后的库内样本结构，只用于说明本报告读了哪些评论，不能解释为产品真实星级分布、好评率或差评率。</p>
</div>
"""


SAMPLE_CSS = """
    .sample-star-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:12px 0}
    .sample-star-grid span{padding:10px;border:1px solid var(--line);background:#f8fafc;text-align:center;font-size:13px}
    .sample-star-grid strong{display:block;font-size:16px;color:#25384a}
    @media(max-width:640px){.sample-star-grid{grid-template-columns:repeat(2,1fr)}}
"""


def load_reviews(csv_path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            review_id = (row.get("亚马逊评论ID") or "").strip()
            if review_id in REVIEW_IDS and review_id not in result:
                result[review_id] = (row.get("评论正文") or "").strip()
    missing = [review_id for review_id in REVIEW_IDS if review_id not in result]
    if missing:
        raise RuntimeError(f"未找到评论原文：{missing}")
    return result


def unwrap_competitor_parts(soup: BeautifulSoup) -> None:
    for details in list(soup.select("#chapter-十三 details.competitor-part")):
        summary = details.find("summary")
        label = soup.new_tag("div")
        label["class"] = ["part-label"]
        label.string = summary.get_text(" ", strip=True) if summary else "竞品证据"
        details.insert_before(label)
        body = details.find("div", class_="competitor-part-body")
        if body:
            for child in list(body.contents):
                details.insert_before(child.extract())
        details.decompose()


def restore_quotes(soup: BeautifulSoup, review_texts: dict[str, str]) -> None:
    section = soup.find("section", id="chapter-四")
    if not section:
        raise RuntimeError("未找到典型用户证据链章节")
    for quote in section.select("blockquote.quote"):
        footer = quote.find("footer")
        code = footer.find("code") if footer else None
        review_id = code.get_text(strip=True) if code else ""
        if review_id in review_texts:
            paragraph = quote.find("p")
            if paragraph:
                paragraph.string = f"“{review_texts[review_id]}”"


def restore_sample_structure(soup: BeautifulSoup) -> None:
    section = soup.find("section", id="chapter-二")
    if not section:
        raise RuntimeError("未找到数据口径章节")
    if section.find("h3", string=lambda value: value and "本品评论库样本构成" in value):
        return
    grid = section.find("div", class_="one-col")
    if not grid:
        boundary_heading = section.find("h3", string=lambda value: value and "子体评论边界" in value)
        grid = boundary_heading.find_parent("div").parent if boundary_heading else None
    if not grid:
        raise RuntimeError("未找到样本结构插入位置")
    grid["class"] = [name for name in (grid.get("class") or []) if name != "one-col"] + ["two-col"]
    panel = BeautifulSoup(SAMPLE_PANEL, "html.parser").find("div")
    grid.insert(0, panel)


def restore(source: Path, destination: Path, csv_path: Path) -> None:
    soup = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")

    switch = soup.find("div", class_="reading-switch")
    if switch:
        switch.decompose()

    quick_summary = soup.find("div", class_="quick-competitor-summary")
    if quick_summary:
        quick_summary.decompose()

    unwrap_competitor_parts(soup)
    restore_quotes(soup, load_reviews(csv_path))
    restore_sample_structure(soup)

    competitor = soup.find("section", id="chapter-十三")
    if competitor:
        title = competitor.find("h2")
        intro = competitor.select_one(".chapter-heading p")
        if title:
            title.string = "竞品VOC分层样本与Q&A深挖"
        if intro:
            intro.string = "完整保留可比层级、逐ASIN失败、场景、规格消耗、成功条件和Q&A证据，避免用单一汇总替代原始证据。"

    style = soup.find("style")
    if style and style.string is not None and ".sample-star-grid" not in style.string:
        style.string = style.string + SAMPLE_CSS

    destination.write_text(str(soup), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--reviews-csv", required=True, type=Path)
    args = parser.parse_args()
    restore(args.source, args.destination, args.reviews_csv)


if __name__ == "__main__":
    main()
