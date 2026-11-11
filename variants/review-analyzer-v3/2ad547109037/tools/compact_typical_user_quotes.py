from __future__ import annotations

import argparse
from pathlib import Path

from bs4 import BeautifulSoup


CARDS = {
    "R3BF53Z293I0ZY": {
        "quote": "I did use good wire strippers, and a color coded crimper ... They all crimped down very well ... trying to pull apart the connection, and it held the whole time.",
        "cn": "使用匹配的剥线钳和颜色钳口压接三种线规；压接点与公母连接在手动拉扯时均未脱落。",
    },
    "R34OM7W3CH8MWQ": {
        "quote": "1 out of three ... dislodge from their cap when disconnecting, so they become useless for connections that require repeated connect/disconnect applications.",
        "cn": "反复断开时，约三分之一的套管会从连接端脱离，导致端子无法继续用于需要维护的连接；该用户同时记录红色消耗明显快于蓝色。",
    },
    "R1TI2SJFAT8HP3": {
        "quote": "A few connectors deformed slightly during crimping ... The insulation also slides a little ... I wouldn’t rely on it for more demanding or professional applications.",
        "cn": "即使使用正确压线钳，部分金属筒仍发生轻微变形、绝缘套滑动，用户因此只愿用于轻型和偶发DIY任务。",
    },
}


CSS = """
    .quote-evidence-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
    .quote-evidence-grid article{padding:13px 14px;border:1px solid var(--line);background:#fff}
    .quote-evidence-grid article.cn-evidence{background:#f4f8fb;border-color:#cbd9e5}
    .quote-evidence-grid span{display:block;margin-bottom:5px;font-size:12px;font-weight:900;color:#557087}
    .quote-evidence-grid p{margin:0;line-height:1.65}
    .quote footer{margin-top:10px}
    .quote details.full-review{margin-top:10px;background:#fff}
    .quote details.full-review summary{font-size:13px;color:#526474;background:#f7f9fb}
    .quote details.full-review p{padding:12px 14px;margin:0;color:#4e5b68;font-size:13px;line-height:1.7}
    .quote-boundary-common{margin-top:20px}
    @media(max-width:640px){.quote-evidence-grid{grid-template-columns:1fr}}
"""


def transform(source: Path, destination: Path) -> None:
    soup = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")
    section = soup.find("section", id="chapter-四")
    if not section:
        raise RuntimeError("未找到典型用户证据链章节")

    processed = 0
    for blockquote in section.select("blockquote.quote"):
        footer = blockquote.find("footer")
        code = footer.find("code") if footer else None
        review_id = code.get_text(strip=True) if code else ""
        if review_id not in CARDS:
            continue

        paragraph = blockquote.find("p", recursive=False)
        if not paragraph:
            raise RuntimeError(f"缺少评论原文：{review_id}")
        full_text = paragraph.get_text(" ", strip=True).strip("“”")
        footer.extract()
        blockquote.clear()

        grid = soup.new_tag("div")
        grid["class"] = ["quote-evidence-grid"]
        key_article = soup.new_tag("article")
        key_article["class"] = ["key-quote"]
        key_label = soup.new_tag("span")
        key_label.string = "关键英文原话"
        key_text = soup.new_tag("p")
        key_text.string = f"“{CARDS[review_id]['quote']}”"
        key_article.append(key_label)
        key_article.append(key_text)

        cn_article = soup.new_tag("article")
        cn_article["class"] = ["cn-evidence"]
        cn_label = soup.new_tag("span")
        cn_label.string = "中文证据结论"
        cn_text = soup.new_tag("p")
        cn_text.string = CARDS[review_id]["cn"]
        cn_article.append(cn_label)
        cn_article.append(cn_text)
        grid.append(key_article)
        grid.append(cn_article)
        blockquote.append(grid)
        blockquote.append(footer)

        details = soup.new_tag("details")
        details["class"] = ["full-review"]
        summary = soup.new_tag("summary")
        summary.string = "查看完整英文原文"
        full_paragraph = soup.new_tag("p")
        full_paragraph.string = f"“{full_text}”"
        details.append(summary)
        details.append(full_paragraph)
        blockquote.append(details)
        processed += 1

    for boundary in section.select("blockquote.quote .boundary"):
        boundary.decompose()

    old_common = section.find("div", class_="quote-boundary-common")
    if old_common:
        old_common.decompose()
    common = soup.new_tag("div")
    common["class"] = ["scope-warning", "quote-boundary-common"]
    strong = soup.new_tag("strong")
    strong.string = "三条证据的共同边界："
    common.append(strong)
    common.append("均为评论库中的单次用户行为证据，用于解释成功条件和失败机制，不代表全部批次、全部子体或真实市场发生率。")
    last_chain = section.find_all("div", class_="chain")[-1]
    last_chain.insert_after(common)

    if processed != len(CARDS):
        raise RuntimeError(f"典型用户证据处理数量异常：{processed}")

    style = soup.find("style")
    if not style or style.string is None:
        raise RuntimeError("未找到报告样式")
    if ".quote-evidence-grid" not in style.string:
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
