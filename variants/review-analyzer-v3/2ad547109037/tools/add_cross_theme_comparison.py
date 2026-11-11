from __future__ import annotations

import argparse
from pathlib import Path

from bs4 import BeautifulSoup


CROSS_THEME_HTML = """
<div class="cross-theme-comparison">
  <div class="table-wrap"><table class="cross-theme-table">
    <thead><tr><th>共同主题</th><th>本品证据</th><th>竞品证据</th><th>比较总结</th><th>证据边界</th></tr></thead>
    <tbody>
      <tr>
        <td><strong>选型与核心任务</strong></td>
        <td>评论认可三线规、公母组合和工具箱常备价值；本品Q&amp;A集中询问线规、工具与正确压接。</td>
        <td>全形态样本中82条把线规、颜色和规格匹配列为成功条件，64条强调常用规格和公母端随手可用。</td>
        <td>“快速选对并一次压好”是品类共同任务，不是本品独有卖点。</td>
        <td>只能证明选型信息重要，不能证明当前颜色或数量比例最优。</td>
      </tr>
      <tr>
        <td><strong>使用场景</strong></td>
        <td>本品24条均识别出主场景，其中汽车/拖车/摩托6条、船舶5条、通用电气5条。</td>
        <td>全形态竞品已识别场景中，通用DIY接线326条、汽车维修85条、船舶/潮湿环境65条。</td>
        <td>本品主要使用任务与市场场景一致，汽车、通用维修和船舶场景都有交叉支持。</td>
        <td>两边都是分层样本，场景数量和比例不能直接比较市场规模。</td>
      </tr>
      <tr>
        <td><strong>压接可靠性</strong></td>
        <td>本品出现压接后滑脱、连接失效及金属筒变形/绝缘滑动，已进入P0/P1验证。</td>
        <td>核心可比竞品中压接后拉脱55条、金属偏软或压接变形23条。</td>
        <td>本品问题与品类核心失败机制一致，应优先验证端子、导线、钳口和压接窗口。</td>
        <td>竞品样本频次不能证明本品与某个品牌谁更严重。</td>
      </tr>
      <tr>
        <td><strong>插合、断开与维护</strong></td>
        <td>本品有评论描述反复断开时套管或连接端脱离，导致连接器失去维护价值。</td>
        <td>核心可比竞品中公母端过紧、过松或不匹配22条，尼龙套管滑动或脱离10条。</td>
        <td>“可拆卸”只有在插拔力和套管保持稳定时才构成真实价值。</td>
        <td>仍需插入力、拔出力、套管保持及多次循环测试。</td>
      </tr>
      <tr>
        <td><strong>规格消耗与配比</strong></td>
        <td>仅1条直接记录红色使用90%、蓝色不到50%；本品尚无稳定公母偏向证据。</td>
        <td>竞品提取11条可用信号，同时出现更多母端、红蓝对半、更多大规格、更小线规以及大小包装等相反方向。</td>
        <td>消耗结构取决于任务与使用频率，市场不存在由评论即可推出的统一最佳比例。</td>
        <td>精确配比必须结合独立销量、成本和真实任务消耗记录。</td>
      </tr>
      <tr>
        <td><strong>成功条件与用户价值</strong></td>
        <td>本品正向证据支持混合规格常备、正确条件下压接牢固和可拆维护价值。</td>
        <td>竞品中82条支持规格匹配、46条支持牢固且可维护的插合，167条支持多规格常备价值。</td>
        <td>盒装价值成立，但前提是选型、压接和插合稳定完成；数量本身不能替代可靠性。</td>
        <td>正向评论证明任务进展，不代表所有批次或全部规格都稳定。</td>
      </tr>
      <tr>
        <td><strong>工具、环境与买前疑问</strong></td>
        <td>本品Q&amp;A询问压线钳兼容、线规、湿环境、耐腐蚀、可拆方式和适用场景。</td>
        <td>竞品Q&amp;A中耐久/温度17问，工具8问，线规8问，安装/复用8问，潮湿/防水7问。</td>
        <td>工具兼容、环境边界和正确操作是稳定的品类信息需求，也是样品验证主题。</td>
        <td>Q&amp;A只能证明买家关心，不能替代材料、电气、环境或寿命测试。</td>
      </tr>
    </tbody>
  </table></div>
  <div class="insight-box"><strong>交叉验证结论</strong><p>本品没有表现出完全不同于市场的任务结构；当前最需要优先验证的是压接夹持、插拔与套管保持。规格比例存在方向信号，但评论支持的是“按任务验证”，不是直接批准某个固定配比。</p></div>
</div>
"""


PART_ORDER = [1, 5, 3, 4, 6, 7, 8, 2, 9]
PART_TITLES = {
    1: "Part 1 · 可比范围与样本边界",
    5: "Part 2 · 使用场景 × 痛点",
    3: "Part 3 · 失败模式与根因链",
    4: "Part 4 · 失败后果与用户补救行为",
    6: "Part 5 · 规格消耗、缺数与配比信号",
    7: "Part 6 · 成功条件与用户实际取得的价值",
    8: "Part 7 · 竞品Alexa犹豫点",
    2: "Part 8 · 逐ASIN任务失败与独有风险",
    9: "Part 9 · 证据边界与审计文件",
}


def part_number(label) -> int:
    text = label.get_text(" ", strip=True)
    marker = text.split("Part ", 1)[1].split(" ", 1)[0]
    return int(marker)


def collect_part_wrappers(soup: BeautifulSoup, section) -> dict[int, object]:
    wrappers = {}
    labels = list(section.find_all("div", class_="part-label", recursive=False))
    for label in labels:
        original_number = part_number(label)
        wrapper = soup.new_tag("div")
        wrapper["class"] = ["competitor-evidence-part"]
        wrapper["data-original-part"] = str(original_number)
        label.insert_before(wrapper)
        node = label
        while node:
            next_node = node.next_sibling
            if node is not label and getattr(node, "name", None) == "div" and "part-label" in (node.get("class") or []):
                break
            wrapper.append(node.extract())
            node = next_node
        wrappers[original_number] = wrapper
    return wrappers


def transform(source: Path, destination: Path) -> None:
    soup = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")
    section = soup.find("section", id="chapter-十三")
    if not section:
        raise RuntimeError("未找到竞品章节")

    previous = section.find("div", class_="cross-theme-comparison")
    if previous:
        previous.decompose()
    previous_heading = section.find("h3", class_="full-evidence-heading")
    if previous_heading:
        previous_heading.decompose()

    heading = section.find("div", class_="chapter-heading")
    heading.find("h2").string = "本品 × 竞品主题交叉验证"
    heading.find("p").string = "按相同主题先对照本品与竞品，再保留完整竞品分层证据，比较任务和机制而不混淆样本口径。"

    scope = section.find("div", class_="scope-warning")
    if scope:
        scope.clear()
        strong = soup.new_tag("strong")
        strong.string = "证据隔离与比较口径："
        scope.append(strong)
        scope.append("本品为去重后的24条按星级分层样本；核心可比竞品为789条盒装、多规格、公母直型铲型分层样本；部分场景、规格和成功条件使用1,507条全形态竞品样本。以下只比较任务和失败机制，不直接比较产品故障率或市场占比；产品真实评分与评论数仍以飞书Listing快照为准。")

    comparison = BeautifulSoup(CROSS_THEME_HTML, "html.parser").find("div")
    first_part = section.find("div", class_="part-label", recursive=False)
    if not first_part:
        raise RuntimeError("未找到竞品Part结构")
    first_part.insert_before(comparison)

    wrappers = collect_part_wrappers(soup, section)
    missing = [number for number in PART_ORDER if number not in wrappers]
    if missing:
        raise RuntimeError(f"缺少竞品Part：{missing}")

    full_heading = soup.new_tag("h3")
    full_heading["class"] = ["subhead", "full-evidence-heading"]
    full_heading.string = "完整竞品分层证据"
    comparison.insert_after(full_heading)
    anchor = full_heading
    for original_number in PART_ORDER:
        wrapper = wrappers[original_number]
        wrapper.extract()
        label = wrapper.find("div", class_="part-label")
        label.string = PART_TITLES[original_number]
        anchor.insert_after(wrapper)
        anchor = wrapper

    nav_link = soup.select_one('aside nav a[href="#chapter-十三"]')
    if nav_link:
        number_tag = nav_link.find("span")
        nav_link.clear()
        if number_tag:
            nav_link.append(number_tag)
        nav_link.append("交叉验证")

    destination.write_text(str(soup), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    transform(args.source, args.destination)


if __name__ == "__main__":
    main()
