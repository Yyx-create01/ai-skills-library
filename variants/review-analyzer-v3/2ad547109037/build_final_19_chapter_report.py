"""Render the corrected boxed nylon spade VOC package as a readable 19-chapter report."""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def esc(value):
    return html.escape(str(value or ""))


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pct(count, total):
    return round(count / total * 100, 1) if total else 0.0


def badge(text, tone="neutral"):
    return f'<span class="badge {tone}">{esc(text)}</span>'


def quote_block(quote_map, review_id):
    quote = quote_map.get(review_id, {})
    return f"""
    <blockquote class="quote">
      <p>“{esc(quote.get('text', ''))}”</p>
      <footer><code>{esc(review_id)}</code> · ★{esc(quote.get('rating'))} · {esc(quote.get('brand'))} · {esc(quote.get('asin'))}</footer>
      <div class="boundary">边界：只证明该用户的单次体验，不代表全部批次或全部子体。</div>
    </blockquote>"""


def competitor_quote_block(item):
    return f"""
    <blockquote class="quote competitor-quote">
      <p>“{esc(item.get('text', ''))}”</p>
      <footer><code>{esc(item.get('review_id'))}</code> · ★{esc(item.get('rating'))} · {esc(item.get('brand'))} · {esc(item.get('asin'))}</footer>
      <div class="boundary">边界：该原话用于解释竞品/品类失败模式，不计入本品问题频次。</div>
    </blockquote>"""


def chapter(number, title, plain, body, chapter_id=None):
    chapter_id = chapter_id or f"chapter-{number}"
    return f"""
    <section class="chapter" id="{chapter_id}" data-chapter="{number}">
      <div class="chapter-heading">
        <span class="chapter-number">{number}</span>
        <div><h2>{esc(title)}</h2><p>{esc(plain)}</p></div>
      </div>
      {body}
    </section>"""


def table(headers, rows, classes=""):
    head = "".join(f"<th>{esc(item)}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f'<div class="table-wrap"><table class="{classes}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def bar_row(label, count, total, color):
    value = pct(count, total)
    return f"""
    <div class="bar-row">
      <div class="bar-label"><span>{esc(label)}</span><strong>{count} · {value}%</strong></div>
      <div class="bar-track"><span style="width:{value}%;background:{color}"></span></div>
    </div>"""


def render(output_dir: Path, project_dir: Path):
    evidence = load_json(output_dir / "target_voc_evidence.json")
    image_brief = load_json(output_dir / "image_strategy_brief.json")
    aplus = load_json(output_dir / "aplus_content_plan.json")
    listing = load_json(output_dir / "listing_copy.json")
    listing_variants = load_json(output_dir / "listing_copy_variants.json")["variants"]
    development = load_json(output_dir / "product_development_brief.json")
    new_product_contract_path = output_dir / "new_product_generation_contract.json"
    new_product_contract = (
        load_json(new_product_contract_path) if new_product_contract_path.exists()
        else {"publication_status": "blocked", "publish_gates": []}
    )
    facts = load_json(output_dir / "product_fact_ledger.json")
    competitor_deep = load_json(output_dir / "competitor_deep_evidence.json")
    competitor_voc = load_json(output_dir / "competitor_voc_deep_summary.json")
    supplemental = load_json(output_dir / "supplemental_evidence.json")
    feishu = load_json(output_dir / "feishu_report_evidence.json")
    amazon_visual_path = output_dir / "amazon_visual_evidence.json"
    amazon_visual = load_json(amazon_visual_path) if amazon_visual_path.exists() else {"records": []}
    feishu_listing_map = {
        item.get("asin", "").upper(): item
        for item in [*feishu.get("our_listings", []), *feishu.get("competitor_listings", [])]
        if item.get("asin")
    }

    def product_metric(asin):
        item = feishu_listing_map.get(str(asin).upper(), {})
        rating = item.get("rating") or "未记录"
        review_count = item.get("review_count") or "未记录"
        return rating, review_count

    own_true_rating, own_true_review_count = product_metric("B0G34NN9JY")

    quote_map = {item["review_id"]: item for item in evidence["review_quotes"]}
    own = evidence["our_product"]
    competitor = evidence["competitor_reference"]
    total = own["review_count"]
    dims = own["dimensional_stats"]
    comp_dims = competitor["dimensional_stats"]
    scope = evidence["scope"]
    specs = evidence["variant_specs"]

    spec_image = project_dir / "data" / "盒装尼龙铲型组套规格占比.jpg"
    image_data = ""
    if spec_image.exists():
        encoded = base64.b64encode(spec_image.read_bytes()).decode("ascii")
        image_data = f"data:image/jpeg;base64,{encoded}"

    def dim_count(source, dimension, value):
        return source.get(dimension, {}).get(value, 0)

    star_counts = {int(key.replace("★", "")): value for key, value in own["star_distribution"].items()}
    scene_rows = []
    for item in own["scene_analysis"]["scenes"]:
        pains = ", ".join(
            f"{pain['pain']} ({pain['count']})" for pain in item.get("pain_points", [])[:3]
        ) or "未观察到明确痛点"
        scene_rows.append([
            f"<strong>{esc(item['scene'])}</strong>",
            str(item["review_count"]),
            f"{item['share_total_reviews_pct']}%",
            esc(pains),
        ])

    spec_rows = []
    for asin in ["B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"]:
        item = specs[asin]
        blue = item["blue_16_14_awg"]
        red = item["red_22_16_awg"]
        yellow = item["yellow_12_10_awg"]
        shares = item["share_of_box_pct"]
        spec_rows.append([
            f"<strong>{esc(item['variant'])}</strong><br><code>{asin}</code>",
            f"{blue['male'] + blue['female']} · {shares['blue_16_14_awg']}%<br><small>{blue['male']}公 / {blue['female']}母</small>",
            f"{red['male'] + red['female']} · {shares['red_22_16_awg']}%<br><small>{red['male']}公 / {red['female']}母</small>",
            f"{yellow['male'] + yellow['female']} · {shares['yellow_12_10_awg']}%<br><small>{yellow['male']}公 / {yellow['female']}母</small>",
            "50% / 50%",
        ])

    competitor_rows = []
    for item in competitor["top_competitors"][:10]:
        true_rating, true_review_count = product_metric(item["asin"])
        competitor_rows.append([
            f"<strong>{esc(item['brand'])}</strong>",
            f"<code>{esc(item['asin'])}</code>",
            str(item["review_count"]),
            f"{esc(true_rating)} / {esc(true_review_count)}",
            esc(item["product_name"]),
        ])

    deep_matrix_rows = []
    for item in competitor_deep["competitor_matrix"][:12]:
        true_rating, true_review_count = product_metric(item["asin"])
        top_issues = "<br>".join(
            f"{esc(issue['label'])} ({issue['count']})" for issue in item.get("top_issues", [])
        ) or "未命中高频失败模式"
        deep_matrix_rows.append([
            f"<strong>{esc(item['brand'])}</strong><br><code>{esc(item['asin'])}</code>",
            esc(item["product_name"]),
            str(item["review_count"]),
            f"{esc(true_rating)} / {esc(true_review_count)}",
            str(item["low_star_count"]),
            str(item["task_incomplete_count"]),
            top_issues,
        ])

    deep_issue_rows = []
    for item in competitor_deep["issue_summary"]:
        deep_issue_rows.append([
            f"<strong>{esc(item['label'])}</strong>",
            str(item["count"]),
            f"{item['share_pct']}%",
            esc(item["root_chain"]),
            esc(item["response"]),
        ])

    positive_rows = [
        [esc(item["label"]), str(item["count"]), f"{item['share_pct']}%"]
        for item in competitor_deep["positive_summary"]
    ]
    qna_rows = [
        [
            f"<strong>{esc(item['label'])}</strong>",
            str(item["question_count"]),
            str(item["asin_count"]),
            "<br>".join(esc(question) for question in item.get("examples", [])[:3]),
        ]
        for item in competitor_deep.get("qna_summary", [])
    ]

    issue_quote_sections = []
    for item in competitor_deep["issue_summary"][:6]:
        quotes = "".join(competitor_quote_block(quote) for quote in item.get("quotes", [])[:2])
        issue_quote_sections.append(
            f'<details><summary>{esc(item["label"])} · {item["count"]}条命中</summary>'
            f'<div class="detail-body"><p><b>根因链：</b>{esc(item["root_chain"])}</p>{quotes}</div></details>'
        )

    voc_coverage = competitor_voc["coverage"]
    voc_scene_rows = []
    for item in competitor_voc["scene_summary"][:10]:
        voc_scene_rows.append([
            f"<strong>{esc(item['label'])}</strong>",
            str(item["count"]),
            f"{item['share_all_pct']}%",
            f"{item['share_identified_pct']}%",
        ])
    voc_task_rows = []
    for item in competitor_voc["task_summary"][:10]:
        voc_task_rows.append([
            f"<strong>{esc(item['label'])}</strong>",
            str(item["count"]),
            f"{item['share_all_pct']}%",
            f"{item['share_identified_pct']}%",
        ])

    excluded_issue_ids = {"no_failure", "insufficient", "other"}
    voc_issue_rows = []
    voc_issue_details = []
    for item in competitor_voc["issue_summary"]:
        if item["issue_id"] in excluded_issue_ids:
            continue
        scenes = "<br>".join(
            f"{esc(value['label'])} ({value['count']})" for value in item.get("top_scenes", [])[:3]
        ) or "未识别具体场景"
        voc_issue_rows.append([
            f"<strong>{esc(item['label'])}</strong>",
            f"{item['count']} · {item['share_all_pct']}%",
            str(item["direct_count"]),
            str(item["failed_task_count"]),
            scenes,
            esc(item["canonical_root_chain"]),
        ])
        examples = []
        for quote in item.get("examples", [])[:3]:
            examples.append(f"""
            <blockquote class="quote competitor-quote">
              <p>“{esc(quote.get('quote'))}”</p>
              <footer><code>{esc(quote.get('review_id'))}</code> · ★{esc(quote.get('rating'))} · {esc(quote.get('brand'))} · {esc(quote.get('asin'))}</footer>
              <div class="boundary"><b>行为：</b>{esc(quote.get('action') or '未明确')}<br><b>结果：</b>{esc(quote.get('result') or '未明确')}<br><b>该评论支持的原因链：</b>{esc(quote.get('root_cause_chain') or '待验证')}</div>
            </blockquote>""")
        voc_issue_details.append(
            f'<details><summary>{esc(item["label"])} · 主问题 {item["count"]}条</summary>'
            f'<div class="detail-body"><p><b>品类根因链：</b>{esc(item["canonical_root_chain"])}</p>{"".join(examples)}</div></details>'
        )

    cohort_rows = []
    for item in competitor_voc.get("cohort_summary", []):
        issues = "<br>".join(
            f"{esc(issue['label'])}：{issue['count']}条 / {issue['within_cohort_pct']}%"
            for issue in item.get("top_issues", [])[:5]
        )
        cohort_rows.append([
            f"<strong>{esc(item['label'])}</strong>", str(item["asin_count"]),
            str(item["review_count"]), f"{item['evidence_coverage_pct']}%", issues,
        ])
    core_issue_rows = [
        [
            f"<strong>{esc(item['label'])}</strong>", str(item["count"]),
            f"{item['share_core_pct']}%",
            "<br>".join(f"<code>{esc(review_id)}</code>" for review_id in item.get("review_ids", [])[:5]),
        ]
        for item in competitor_voc.get("core_issue_summary", [])[:12]
    ]
    contradiction_rows = [
        [
            f"<strong>{esc(item['topic'])}</strong>",
            f"{esc(item['side_a']['label'])} · {item['side_a']['count']}条<br><small>{' / '.join(esc(value) for value in item['side_a'].get('review_ids', [])[:3])}</small>",
            f"{esc(item['side_b']['label'])} · {item['side_b']['count']}条<br><small>{' / '.join(esc(value) for value in item['side_b'].get('review_ids', [])[:3])}</small>",
            esc(item["decision"]),
        ]
        for item in competitor_voc.get("contradiction_map", [])
    ]
    failure_response_rows = [
        [esc(item["label"]), str(item["count"]), f"{item['share_all_pct']}%",
         "<br>".join(f"<code>{esc(value['review_id'])}</code> {esc(value['result'] or value['quote'])}" for value in item.get("examples", [])[:2])]
        for item in competitor_voc.get("failure_response_summary", []) if item["count"]
    ]
    success_condition_rows = [
        [esc(item["label"]), str(item["count"]), f"{item['share_all_pct']}%",
         "<br>".join(f"<code>{esc(value['review_id'])}</code> {esc(value['result'] or value['quote'])}" for value in item.get("examples", [])[:2])]
        for item in competitor_voc.get("success_condition_summary", []) if item["count"]
    ]

    voc_asin_rows = []
    asin_items = sorted(
        competitor_voc["asin_summary"],
        key=lambda value: (0 if value.get("cohort_id") == "core_boxed_mixed" else 1, -value["review_count"]),
    )
    for item in asin_items[:18]:
        true_rating, true_review_count = product_metric(item["asin"])
        top_issues = [issue for issue in item.get("top_issues", []) if issue["count"] >= 2][:4]
        issue_html = "<br>".join(
            f"{esc(issue['label'])} {issue['count']}条 · lift {issue['lift']}×" for issue in top_issues
        ) or "样本不足以形成稳定独有问题"
        voc_asin_rows.append([
            f"<strong>{esc(item['brand'])}</strong><br><code>{esc(item['asin'])}</code>",
            f"{badge('核心直接竞品', 'good') if item.get('cohort_id') == 'core_boxed_mixed' else badge('邻近结构', 'warn')}"
            f"{'<br>'+badge('当前页面形态与数据标签冲突', 'bad') if item.get('shape_conflict') else ''}",
            f"{esc(item['product_name'])}<br><small>{esc(item.get('listing_title') or '当前Listing标题未抓取')}</small>",
            str(item["review_count"]),
            f"{esc(true_rating)} / {esc(true_review_count)}",
            f"{item['evidence_coverage_pct']}%",
            f"失败 {item['failed_task_count']} / 部分完成 {item['partial_task_count']}",
            issue_html,
        ])

    voc_scene_issue_rows = []
    for item in sorted(competitor_voc["scene_issue_matrix"], key=lambda value: value["scene_count"], reverse=True)[:10]:
        issues = [issue for issue in item.get("issues", []) if issue["issue_id"] not in {"other"}][:4]
        voc_scene_issue_rows.append([
            f"<strong>{esc(item['scene_label'])}</strong>",
            str(item["scene_count"]),
            "<br>".join(
                f"{esc(issue['label'])}：{issue['count']}条 / 场景内{issue['within_scene_pct']}%"
                for issue in issues
            ) or "未形成稳定痛点",
        ])

    voc_value_rows = []
    for item in competitor_voc["value_summary"]:
        if item["value_id"] == "no_clear_value":
            continue
        voc_value_rows.append([
            esc(item["label"]), str(item["count"]), f"{item['share_all_pct']}%",
            str(item["completed_task_count"]),
        ])

    issue_lookup = {item["issue_id"]: item for item in competitor_voc["issue_summary"]}
    heterogeneous_count = issue_lookup.get("other", {}).get("count", 0)
    insufficient_count = issue_lookup.get("insufficient", {}).get("count", 0)
    no_failure_count = issue_lookup.get("no_failure", {}).get("count", 0)
    spec_signal_rows = [
        [
            f"<code>{esc(item['review_id'])}</code><br>{esc(item['brand'])}",
            f"<code>{esc(item['asin'])}</code>",
            f"<strong>{esc(item['signal_type'])}</strong>",
            esc(item["summary_cn"]),
            esc(item["decision_meaning_cn"]),
            f"“{esc(item['quote'])}”",
        ]
        for item in competitor_voc.get("spec_consumption_signals", [])
    ]
    spec_signal_summary_text = "；".join(
        f"{esc(item['signal_type'])}{item['count']}条"
        for item in competitor_voc.get("spec_signal_summary", [])
    )

    search_terms = list(dict.fromkeys(
        item["term"] for item in supplemental["search_query_semantics"]["terms"] if item.get("term")
    ))

    def term_examples(pattern, limit=8):
        matches = []
        for term in search_terms:
            if re.search(pattern, term, re.I) and term not in matches:
                matches.append(term)
            if len(matches) >= limit:
                break
        return matches

    spade_terms = [
        term for term in search_terms
        if re.search(r"\bspade\b|quick disconnect", term, re.I)
    ]
    adjacent_spade_terms = [
        term for term in spade_terms
        if re.search(
            r"heat\s*shrink|\bfork\b|\bring\b|\bbutt\b|solder|piggy.?back|\bflag\b|t-?tap|quick splice",
            term,
            re.I,
        )
    ]
    direct_spade_terms = [term for term in spade_terms if term not in adjacent_spade_terms]
    strong_boxed_nylon_terms = [
        term for term in direct_spade_terms
        if re.search(r"kit|assort|male|female|red|blue|yellow|insulated|haisstronica", term, re.I)
    ]
    generic_spade_terms = [term for term in direct_spade_terms if term not in strong_boxed_nylon_terms]

    def direct_examples(pattern=None, limit=8):
        values = direct_spade_terms
        if pattern:
            values = [term for term in values if re.search(pattern, term, re.I)]
        return values[:limit]

    query_clusters = [
        ("高相关：盒装尼龙特征", strong_boxed_nylon_terms[:10]),
        ("高相关：盒装/组套表达", [term for term in strong_boxed_nylon_terms if re.search(r"kit|assort|haisstronica", term, re.I)][:8]),
        ("类目相关：通用铲型", generic_spade_terms[:10]),
        ("任务相关：压接动作", direct_examples(r"crimp")),
    ]

    direct_basket_rows = []
    related_basket_rows = []
    direct_basket_evidence = []
    target_parent_asins = {"B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"}
    for item in supplemental["basket_behavior"]["pairs"]:
        title = item["paired_title"]
        lower = title.lower()
        if "crimper" in lower or "crimping tool" in lower:
            signal_type = "tool"
            signal = "工具匹配：组套前必须验证钳口与三种线规。"
        elif "heat shrink" in lower:
            signal_type = "sealed_family"
            signal = "连接器家族互补：用户同时处理可拆连接与密封连接。"
        elif "spade" in lower or "quick splice" in lower or "wire connectors kit" in lower:
            signal_type = "connector_inventory"
            signal = "补充库存/任务扩展：支持混合装＋补充装架构。"
        else:
            continue
        row = [
            f"<code>{esc(item['primary_asin'])}</code>",
            f"<code>{esc(item['paired_asin'])}</code><br>{esc(title)}",
            " / ".join(esc(value) for value in item["quarters"]),
            signal,
        ]
        if item["primary_asin"] in target_parent_asins:
            direct_basket_rows.append(row)
            direct_basket_evidence.append({**item, "signal_type": signal_type})
        else:
            related_basket_rows.append(row)
    tool_pair_count = sum(item["signal_type"] == "tool" for item in direct_basket_evidence)
    recurring_tool_count = sum(
        item["signal_type"] == "tool" and len(item.get("quarters", [])) >= 2
        for item in direct_basket_evidence
    )
    sealed_pair_count = sum(item["signal_type"] == "sealed_family" for item in direct_basket_evidence)
    inventory_pair_count = sum(item["signal_type"] == "connector_inventory" for item in direct_basket_evidence)

    catalog_rows = [
        [f"<code>{esc(item['asin'])}</code>", esc(item["title"]), " / ".join(item["quarters"])]
        for item in supplemental["search_catalog_context"]["products"]
    ]

    demographic_rows = []
    for item in feishu["our_product_demographics"]:
        dimensions = item["dimensions"]
        ages = [value for value in dimensions.get("age_group", []) if value["segment"] != "Information Not Available"][:3]
        age_unknown = next((value for value in dimensions.get("age_group", []) if value["segment"] == "Information Not Available"), None)
        gender = dimensions.get("gender", [])
        demographic_rows.append([
            f"<code>{esc(item['asin'])}</code>",
            str(item["buyer_total"]),
            "<br>".join(f"{esc(value['segment'])}：{value['buyer_share_pct']}%" for value in ages),
            f"{age_unknown['buyer_share_pct']}%" if age_unknown else "—",
            "<br>".join(f"{esc(value['segment'])}：{value['buyer_share_pct']}%" for value in gender),
        ])

    listing_pattern_rows = [
        [esc(item["label"]), str(item["competitor_count"]), f"{item['competitor_share_pct']}%"]
        for item in feishu["listing_pattern_summary"]
    ]
    competitor_listing_rows = []
    visual_cards = []
    for item in feishu["competitor_listings"]:
        patterns = " / ".join(value["label"] for value in item["matched_patterns"][:4])
        competitor_listing_rows.append([
            f"<strong>{esc(item['brand'])}</strong><br><code>{esc(item['asin'])}</code>",
            esc(item["title"]),
            esc(item["price"]),
            str(int(item["image_count"])),
            esc(item["aplus_status"] or "无记录"),
            esc(patterns),
        ])
        if item.get("main_image_url") and len(visual_cards) < 10:
            visual_cards.append(
                f'<figure><img src="{esc(item["main_image_url"])}" alt="{esc(item["brand"])} {esc(item["asin"])}主图" loading="eager">'
                f'<figcaption><b>{esc(item["brand"])}</b><code>{esc(item["asin"])}</code><span>{int(item["image_count"])}图 · A+ {esc(item["aplus_status"] or "无记录")}</span></figcaption></figure>'
            )

    our_listing_rows = []
    for item in feishu["our_listings"]:
        our_listing_rows.append([
            f"<code>{esc(item['asin'])}</code>",
            esc(item["title"]),
            esc(item["price"]),
            str(int(item["image_count"])),
            esc(item["aplus_status"]),
        ])

    our_alexa_rows = []
    for item in feishu["our_alexa"]:
        our_alexa_rows.append([
            f"<code>{esc(item['asin'])}</code>",
            "<br>".join(esc(question) for question in item["questions"]),
        ])

    visual_audit_cn = {
        "B0G34NN9JY": {
            "role": "本品",
            "strength": "副图覆盖准确规格、端子结构、快拆价值、安装步骤和汽车场景。",
            "gap": "缺少压后轻拉自检、正确断开动作和“尼龙绝缘不等于热缩防水”；A+偏品牌故事与交叉销售，产品任务路径较弱。",
            "action": "把A+重构为选规格→正确压接→自检→插合/断开→环境边界。",
        },
        "B08BZ8BLJN": {
            "role": "核心直接竞品",
            "strength": "Gallery同时展示四步安装、场景、尺寸和端子近拍，操作信息较完整。",
            "gap": "A+大量用于品牌店铺和其他热缩产品交叉销售，当前铲型端子的维护边界不足。",
            "action": "学习其步骤图和尺寸图，不复制与本品无关的跨品类A+堆叠。",
        },
        "B07XF7GXBH": {
            "role": "核心直接竞品",
            "strength": "装箱数量和汽车场景清楚，A+补充了逐步压接和规格尺寸。",
            "gap": "Gallery只有5张，关键操作依赖A+；没有压接合格判断、断开动作和环境边界。",
            "action": "说明主图/副图不能只展示盒子，核心操作信息应在前7张图内闭环。",
        },
        "B09QWZ2V2G": {
            "role": "核心直接竞品",
            "strength": "准确公母数量、AWG尺寸、颜色识别和How to Use均在Gallery中前置。",
            "gap": "页面包含温度、电压和材料等性能数字，需警惕缺乏测试证明；A+以大套装交叉销售为主。",
            "action": "学习信息前置和数量透明，但性能数字必须进入Claim证明账本。",
        },
        "B0GG9JBQ6W": {
            "role": "核心直接竞品",
            "strength": "100PCS准确拆分、材料截面、操作步骤、尺寸和四类场景均可见。",
            "gap": "Tin Plating、Rustproof、Corrosion-resistant等声称需要材料或测试证明；缺少失败自检和正确断开。",
            "action": "学习数量与结构图，不把材料营销语直接当作可用事实。",
        },
        "B0FHB41CNV": {
            "role": "邻近结构：纯母端",
            "strength": "尺寸、材料结构、How to Use和FAQ表达完整。",
            "gap": "当前Amazon标题和图片明确为纯母端，与原数据“盒装公母混色”标签冲突。",
            "action": "从核心竞品基线移除，只用于学习单性别装的页面透明度。",
        },
        "B07WDB3H8D": {
            "role": "邻近结构：旗型母端",
            "strength": "旗型几何、尺寸、材料对比和操作步骤表达具体。",
            "gap": "产品形态不是普通直型公母铲型，A+还混入T-Tap等其他产品。",
            "action": "从核心竞品风险频次移除，只作为狭窄空间/90度出线的邻近方案。",
        },
    }
    amazon_visual_rows = []
    secondary_visual_sections = []
    visual_record_map = {item["asin"]: item for item in amazon_visual.get("records", [])}
    for asin in ["B0G34NN9JY", "B08BZ8BLJN", "B07XF7GXBH", "B09QWZ2V2G", "B0GG9JBQ6W", "B0FHB41CNV", "B07WDB3H8D"]:
        record = visual_record_map.get(asin)
        audit = visual_audit_cn.get(asin)
        if not record or not audit:
            continue
        amazon_visual_rows.append([
            f"<code>{asin}</code><br><strong>{esc(audit['role'])}</strong>",
            f"{len(record.get('gallery_images', []))}张Gallery / {len(record.get('aplus_images', []))}张A+抓取",
            esc(audit["strength"]), esc(audit["gap"]), esc(audit["action"]),
        ])
        if asin in {"B0G34NN9JY", "B08BZ8BLJN", "B07XF7GXBH", "B09QWZ2V2G", "B0GG9JBQ6W"}:
            gallery = "".join(
                f'<figure><img src="{esc(url)}" alt="{asin} Gallery {index}" loading="lazy"><figcaption>Gallery {index}</figcaption></figure>'
                for index, url in enumerate(record.get("gallery_images", [])[:7], 1)
            )
            aplus_images = "".join(
                f'<figure><img src="{esc(url)}" alt="{asin} A+ {index}" loading="lazy"><figcaption>A+ {index}</figcaption></figure>'
                for index, url in enumerate(record.get("aplus_images", [])[:5], 1)
            )
            secondary_visual_sections.append(
                f'<details><summary>{asin} · {esc(audit["role"])} · 副图与A+证据</summary>'
                f'<div class="detail-body"><p><b>结论：</b>{esc(audit["strength"])} {esc(audit["gap"])}</p>'
                f'<div class="secondary-grid">{gallery}{aplus_images}</div></div></details>'
            )

    task_chain = """
    <div class="flow">
      <div><span>1</span><strong>确认线规与公母</strong><small>避免选错颜色或性别</small></div>
      <i>→</i><div><span>2</span><strong>剥线并插入</strong><small>铜丝完整进入金属筒</small></div>
      <i>→</i><div><span>3</span><strong>正确钳口压接</strong><small>工具、线规和位置匹配</small></div>
      <i>→</i><div><span>4</span><strong>轻拉自检</strong><small>安装前发现不合格压接</small></div>
      <i>→</i><div><span>5</span><strong>插合与维护</strong><small>需要时从连接体正确断开</small></div>
    </div>"""

    ch0 = chapter("〇", "第一屏判断", "先用一屏回答：用户买什么、任务在哪一步翻车、页面和产品分别该做什么。", f"""
      <div class="status degraded"><strong>证据状态：STAR-STRATIFIED-SAMPLE</strong><span>评论库内24个独立父体样本 · 75% Vine · 非产品评论全集 · 220/420缺少可归因样本</span></div>
      <div class="scope-warning"><b>先看口径：</b>评论库是按每个星级分层抓取的样本。本报告逐条读完样本库，但样本星级构成、样本均分、低星占比和问题占比都不能代表产品真实分布；产品真实评分与评论数采用飞书Listing快照。</div>
      <div class="thesis"><span>核心 Thesis</span><h3>用户买的不是一盒端子，而是“选得对、一次压好、以后还能维护”的连接确定性。</h3></div>
      {task_chain}
      <div class="decision-grid">
        <article><h3>页面立即解决</h3><p>规格数量、颜色线规、公母形态、压接步骤、断开方法、非防水边界。</p></article>
        <article><h3>产品必须验证</h3><p>套管保持、压接后拉脱、母端插拔力、多次循环和温升边界。</p></article>
        <article><h3>新品开发方向</h3><p>经验证匹配的端子+压线钳系统，以及面向反复维护的 Service-Cycle 端子。</p></article>
      </div>
    """)

    ch1 = chapter("一", "洞察总览", "给决策者的结论页：哪些已经被本品评论验证，哪些只是品类风险。", f"""
      <div class="insight-list">
        <article><b>01</b><div><h3>分层样本不能判断总体质量水平</h3><p>评论库去重后有★5 20条、★4 2条、★3 2条、无★1-2，但这是抓取样本构成，不是产品真实星级分布。飞书记录的产品快照为{esc(own_true_rating)}、{esc(own_true_review_count)}条评论；样本只用于识别行为机制和根因链。</p></div></article>
        <article><b>02</b><div><h3>反复插拔是最清晰的行为风险</h3><p>2/24 条评论描述断开时套管脱离或线端滑脱。样本小，但失败链完整，应该进入P0验证。</p></div></article>
        <article><b>03</b><div><h3>工具匹配决定用户结果</h3><p>同一产品既有“压得很牢”，也有“正确工具下仍变形”。页面需要教条件，组套需要验证端子与钳口组合。</p></div></article>
        <article><b>04</b><div><h3>Marine 不等于 Waterproof</h3><p>评论直接说明它不是热缩防水端子。现有页面应把防腐、绝缘和密封防水拆开表达。</p></div></article>
        <article><b>05</b><div><h3>父体规格差异是真正的选择信息</h3><p>三个子体保持公母各50%，但蓝/红/黄比例随总量变化，应成为图片与变体对比的核心。</p></div></article>
      </div>
    """)

    ch2 = chapter("二", "数据与规格概览", "这章解释数字从哪里来，并把三个子体的正式规格放在同一张表里。", f"""
      <div class="kpi-grid">
        <div><strong>1,554</strong><span>评论库分层样本</span></div>
        <div><strong>24</strong><span>本品独立父体样本</span></div>
        <div><strong>14</strong><span>去除重复映射行</span></div>
        <div><strong>18</strong><span>Vine 评论</span></div>
        <div><strong>{esc(own_true_rating)}</strong><span>飞书真实评分快照</span></div>
        <div><strong>3</strong><span>父体子体数量</span></div>
      </div>
      <div class="scope-warning"><b>样本设计边界：</b>1,554条表示收到的分层评论库规模，不表示这些ASIN的评论全集；24条表示本品在评论库内去重后的可分析样本。飞书记录本品父体评论数为{esc(own_true_review_count)}，评分为{esc(own_true_rating)}。</div>
      <div class="two-col">
        <div class="panel"><h3>本品评论库样本构成</h3>
          {bar_row('★5', star_counts.get(5, 0), total, '#198754')}
          {bar_row('★4', star_counts.get(4, 0), total, '#5a8f29')}
          {bar_row('★3', star_counts.get(3, 0), total, '#d49b18')}
          {bar_row('★2', star_counts.get(2, 0), total, '#d2643a')}
          {bar_row('★1', star_counts.get(1, 0), total, '#b42318')}
        </div>
        <div class="panel"><h3>子体评论边界</h3><ul class="clean-list">
          <li><code>B0G34NN9JY</code>：10个仅映射本子体的review_id，另有13个与420共享。</li>
          <li><code>B0G34JWG2W</code>：0条直接评论；规格由用户矩阵确认。</li>
          <li><code>B0G34K91Y3</code>：1个仅映射本子体的review_id，另有13个与120共享。</li>
          <li>12条正文明确写120PCS，0条明确写220/420PCS。</li>
        </ul></div>
      </div>
      <h3 class="subhead">正式规格占比</h3>
      {table(['子体', '蓝色 AWG16-14', '红色 AWG22-16', '黄色 AWG12-10', '公母比例'], spec_rows, 'spec-table')}
      <p class="note">规格以用户提供的数量矩阵为准。原图420PCS区域的“190.91%”是汇总单元格显示异常；90/80/40的公母拆分与420总数一致。</p>
      {f'<figure class="spec-figure"><img src="{image_data}" alt="盒装尼龙铲型120、220、420PCS规格占比表"><figcaption>用户确认的父体组套规格原图</figcaption></figure>' if image_data else ''}
    """)

    ch3 = chapter("三", "核心用户画像", "任务画像来自评论；人口构成来自飞书本品ASIN统计。两者并列使用，但不互相冒充。", f"""
      <div class="persona-grid">
        <article><span>25.0%</span><h3>汽车/拖车 DIY 用户</h3><p>在车库安装灯具、音响或附件，需要按线规快速选型，并希望连接抗振、以后还能拆装。</p><small>本品场景 N=6</small></article>
        <article><span>20.8%</span><h3>船舶与潮湿环境用户</h3><p>关心腐蚀和环境适配，但需要明确尼龙绝缘并不构成热缩防水密封。</p><small>本品场景 N=5</small></article>
        <article><span>20.8%</span><h3>通用电气维修用户</h3><p>核心是一次压接完成任务，压后不脱，装到设备上后不返工。</p><small>本品场景 N=5</small></article>
        <article><span>8.3%</span><h3>工具箱备货用户</h3><p>购买一盒常用公母规格，减少临时跑五金店和单独补规格。</p><small>本品场景 N=2</small></article>
      </div>
      <h3 class="subhead">飞书本品人口统计：实际买家构成</h3>
      {table(['ASIN', '买家总数', '已识别年龄段Top 3', '年龄未知', '性别构成'], demographic_rows)}
      <div class="two-col">
        <div class="panel"><h3>能够使用的结论</h3><p>三个子体均覆盖较宽年龄层；120PCS和420PCS中，已识别年龄段里65+占比较高。页面需要优先保证规格图、AWG映射和操作步骤的可读性。</p></div>
        <div class="panel"><h3>不能使用的结论</h3><p>未知年龄占30.17%–43.98%，未知性别占33.97%–46.60%。不能据此把产品定义成“男性产品”“老年人产品”，也不能用人口统计解释规格消耗或购买根因。</p></div>
      </div>
      <p class="note">来源：飞书“二组产品人口统计表（卖的）”，三个本品ASIN共84条细分记录。人口统计描述“谁买了”，评论行为链解释“为什么买、怎样使用、哪里失败”。</p>
    """)

    ch4 = chapter("四", "典型用户深度解析", "用真实行为链看三类用户：成功、受阻和带条件的成功。", f"""
      <h3 class="subhead">用户A：正确工具和线规下，一次压好并通过拉扯</h3>
      {quote_block(quote_map, 'R3BF53Z293I0ZY')}
      <div class="chain">车库维修 → 使用匹配剥线钳和颜色钳口 → 三种线规分别压接 → 手动拉扯不脱 → 感知为高质量。</div>
      <h3 class="subhead">用户B：反复断开时，连接失去可维护价值</h3>
      {quote_block(quote_map, 'R34OM7W3CH8MWQ')}
      <div class="chain danger">频繁断开 → 拔出力作用于套管/端子 → 约1/3套管脱离 → 连接器报废 → 不再购买。</div>
      <h3 class="subhead">用户C：能完成轻型任务，但不愿用于高要求应用</h3>
      {quote_block(quote_map, 'R1TI2SJFAT8HP3')}
      <div class="chain caution">正确工具压接 → 金属筒偏软、局部变形/绝缘滑动 → 连接信心下降 → 只用于轻型和偶尔DIY。</div>
    """)

    selling_rows = [
        ["多规格公母组合", badge("已验证", "good"), "多条评论主动提到三种线规、颜色和公母组合", "第二张图展示准确数量矩阵"],
        ["正确工具下压接牢固", badge("有条件验证", "warn"), "多数成功，但3-4星评论出现变形和滑脱", "改为条件式表达并教轻拉自检"],
        ["收纳盒与常备价值", badge("已验证", "good"), "用户把它当工作台库存和五金店替代", "主图和变体图真实展示分仓"],
        ["汽车/船舶应用", badge("场景存在", "warn"), "评论存在相关任务，但不证明防水或额定性能", "展示真实任务并加环境边界"],
        ["Tinned copper / corrosion", badge("待证实", "bad"), "当前Listing和买家陈述，不是材料证书", "取得材料规格和腐蚀测试后再强化"],
    ]
    ch5 = chapter("五", "核心卖点与Listing验证", "把评论中的真实结果、飞书抓取的现有Listing和Alexa问题放在一起审计。", f"""
      {table(["卖点", "状态", "VOC判断", "页面动作"], selling_rows)}
      <h3 class="subhead">飞书抓取的三个子体现有Listing</h3>
      {table(['ASIN', 'Title', '售价', '图片数', 'A+'], our_listing_rows)}
      <h3 class="subhead">现有Listing与VOC的具体冲突</h3>
      <div class="insight-list">
        <article><b>01</b><div><h3>只写总数，没有写规格配比</h3><p>Bullet 1说明三种线规和总件数，但没有公开红/蓝/黄及公母的精确数量；买家无法判断哪种规格会先耗尽。</p></div></article>
        <article><b>02</b><div><h3>材料与环境声称超过当前证明</h3><p>Tinned Copper、corrosion resistance、heat resistance、marine/outdoor均出现在现有Bullet中，但当前证据包没有材料证书、耐腐蚀、温升或环境等级证明。</p></div></article>
        <article><b>03</b><div><h3>“Secure Crimp Hold”写成无条件结果</h3><p>本品评论同时存在压接牢固和正确工具下仍变形/滑脱的结果。页面应改成工具、线规、钳口和轻拉自检共同决定结果。</p></div></article>
        <article><b>04</b><div><h3>三个子体信息高度同质</h3><p>Title和五点除总件数外基本相同，没有解释三个规格占比差异，也没有帮助用户判断该选120、220还是420PCS。</p></div></article>
      </div>
      <h3 class="subhead">本品Alexa买前问题</h3>
      {table(['ASIN', '原始问题'], our_alexa_rows)}
      <p class="note">这些问题直接证明买家在购买前关心线规、压线钳、正确压接、潮湿环境、耐腐蚀、锁止/可拆和应用边界，应进入图片和A+的信息分配。</p>
    """)

    ch6 = chapter("六", "痛点与根因链", "把观点改写为行为问题：用户做了什么、在哪里失败、为什么失败、造成什么后果。", f"""
      <div class="pain-block p0"><header><span>P0 · 2/24</span><h3>反复插拔时套管或连接端失效</h3></header><p><b>行为链：</b>维护时反复断开 → 拔出力作用在套管/压接点 → 套管脱离或线端滑脱 → 连接器无法继续维护。</p><p><b>根因假设：</b>套管保持、端子夹持、压接几何或错误断开方式共同作用，需要实测区分。</p><p><b>回应：</b>页面教正确断开；产品验证套管保持和插拔循环。</p></div>
      <div class="pain-block p1"><header><span>P1 · 1/24</span><h3>压接筒偏软、变形及绝缘滑动</h3></header><p><b>行为链：</b>正确工具压接 → 局部变形/套管位移 → 用户不信任长期连接 → 降级到轻型任务。</p><p><b>根因假设：</b>材料、壁厚、公差、钳口和压力窗口尚未被验证。</p><p><b>回应：</b>不先指定0.4mm或合金牌号；先做工具-端子矩阵和对照测试。</p></div>
      <div class="pain-block p2"><header><span>P2 · 1/24</span><h3>塑料更薄、更脆的感知</h3></header><p>该用户仍给5星并表示压接正常，因此是材料信任缺口，不是已发生故障。用截面实拍和压接后状态回应，不宣称“更厚”。</p></div>
    """)

    mix_judgement_rows = [
        ["本品直接消耗", "红色已用90%，蓝色不到50%", "红色在该用户任务中消耗快于蓝色", "高价值但仅1名用户"],
        ["本品总体反馈", "多条评论认可三线规、公母组合与常备价值", "证明混合装有使用价值", "不能证明当前百分比最优"],
        ["竞品小线规需求", "TICONN用户希望增加22ga", "部分任务可能更快消耗小线规", "单条竞品行为证据"],
        ["竞品大线规需求", "Zitehya用户希望大规格更多、小规格更少", "不同任务的消耗结构可能相反", "不能推出统一固定比例"],
        ["公母比例", "评论认可成对使用，未出现稳定的性别偏向", "当前没有改变50/50的直接证据", "消耗仍需按任务记录"],
    ]
    ch7 = chapter("七", "规格使用与消耗信号", "这里只诊断现有红、蓝、黄和公母比例的使用信号；是否开发新组套放到独立新品分支。", f"""
      <div class="thesis"><span>结论</span><h3>少量直接证据提示不同任务的规格消耗可能不同，但还不能证明某一种新架构，更不能计算唯一最优配比。</h3></div>
      {table(['证据层', '观察', '对现有配比的意义', '可信边界'], mix_judgement_rows)}
      <h3 class="subhead">本品唯一的直接规格消耗记录</h3>
      {quote_block(quote_map, 'R34OM7W3CH8MWQ')}
      <div class="callout"><b>对现有三个子体的判断：</b>120PCS蓝色50%可能对部分小线规任务偏多；420PCS把红蓝拉近仅是待验证方向，黄色占比提高没有直接评论支持。当前结论是“需要规格消耗验证”，不是“已经得到新配比”。</div>
      <p class="note">混合装、单规格补充装、端子＋压线钳和场景专用装的开发证据门已移至“新品开发与组套分支”，本章不批准任何新SKU。</p>
    """)

    source_rows = supplemental["sources"]
    source_cards = f"""
      <div class="source-grid">
        <article><span>购物篮</span><strong>{source_rows['basket']['rows']}行</strong><p>用于识别真实共购关系和组套候选；共购不等于必须捆绑。</p></article>
        <article><span>人口统计</span><strong>{source_rows['demographics']['rows']}行</strong><p>仅作品牌级背景。本报告不把年龄、性别或收入强行分配给某个ASIN或评论。</p></article>
        <article><span>搜索查询</span><strong>{source_rows['search_query']['rows']}行</strong><p>只提取原始搜索词语义，不读取或解释点击、购买、份额与转化指标。</p></article>
        <article><span>搜索目录</span><strong>{source_rows['search_catalog']['rows']}行</strong><p>只确认ASIN、标题、品类和变体背景，不用目录绩效解释购买根因。</p></article>
      </div>"""
    query_cluster_html = "".join(
        f'<article><h3>{esc(label)}</h3><p>{" · ".join(esc(term) for term in terms) or "当前语义样本未命中"}</p></article>'
        for label, terms in query_clusters
    )
    ch8 = chapter("八", "补充文件与飞书证据", "把四个CSV和飞书三张表分别落到报告中，并说明它们能证明什么、不能证明什么。", f"""
      {source_cards}
      <h3 class="subhead">飞书三张表：本次实际接入</h3>
      <div class="source-grid three">
        <article><span>Listing信息抓取</span><strong>{feishu['methodology']['listing_records']}个ASIN</strong><p>使用Title、五点、售价、图片数、A+状态、主图URL和预览附件信息。</p></article>
        <article><span>Alexa问题抓取</span><strong>{feishu['methodology']['alexa_records']}个ASIN</strong><p>使用本品及竞品的买前问题，识别规格、工具、环境和操作犹豫点。</p></article>
        <article><span>本品人口统计</span><strong>{feishu['methodology']['demographic_rows']}条</strong><p>三个子体的实际买家构成进入第三章，不用来解释购买根因或规格消耗。</p></article>
      </div>
      <h3 class="subhead">购物篮：实际共购如何影响组套</h3>
      {table(['本品父体ASIN', '实际共购商品', '季度', '可用结论'], direct_basket_rows)}
      <div class="insight-box"><strong>购物篮最终总结</strong><p>三个父体中，实际可用共购证据包括：压线工具{tool_pair_count}组，其中{recurring_tool_count}组连续两个季度出现；热缩密封连接器{sealed_pair_count}组；其他端子/连接器库存{inventory_pair_count}组。它证明买家常在完成“压接工具＋多种连接任务”的工作流，而不是只买一盒端子。对组套的直接影响是：优先验证端子与钳口兼容，并测试“页面指导、可选工具加购、实体工具组套”三种路线；同时建立可拆尼龙铲型与热缩密封连接器的选择入口。它不能证明固定Starter Kit、场景专用装、具体组件数量或某种规格比例一定成立。</p></div>
      <details><summary>查看同系列单规格ASIN的相关共购</summary><div class="detail-body">{table(['同系列ASIN', '实际共购商品', '季度', '可用结论'], related_basket_rows)}</div></details>
      <p class="note">表格只保留与压接工具、热缩连接器或端子库存直接相关的共购，已排除图书等明显噪声。共购证明任务链关联，不证明捆绑偏好、增量需求或销售结果。</p>
      <h3 class="subhead">搜索查询：只保留与铲型端子直接相关的用户语言</h3>
      <div class="keyword-groups">{query_cluster_html}</div>
      <div class="scope-warning">搜索查询文件是品牌视图，不是三个盒装尼龙铲型ASIN的专属搜索词。全部{supplemental['search_query_semantics']['total_terms_before_limit']}个去重词中，{len(strong_boxed_nylon_terms)}个同时带有kit、公母、颜色、绝缘或品牌等盒装尼龙特征，属于高相关语言；{len(generic_spade_terms)}个只是通用直型铲型词；另有{len(adjacent_spade_terms)}个热缩铲型、叉形、旗形或多端子家族词，只作为相邻方案边界。词的存在只证明语言相关性，不证明属于某个具体ASIN、搜索量或需求优先级。</div>
      <h3 class="subhead">两类人口统计数据的区别</h3>
      <div class="scope-warning">四个CSV中的人口统计是品牌级背景，只能帮助理解品牌总体覆盖；飞书“二组产品人口统计表”按三个本品ASIN提供84条细分记录，可以描述实际买家构成。两者都不能单独证明使用场景、痛点根因或应采用哪种规格比例。</div>
      <h3 class="subhead">搜索目录：产品结构背景</h3>
      {table(['ASIN', '目录标题', '出现季度'], catalog_rows)}
      <div class="insight-box"><strong>跨来源证据等级</strong><p>评论直接支持“混合规格常备有价值”；搜索、目录和共购只把“单规格补充”“端子与工具系统”“连接器家族组合”提升为验证候选。当前没有数据直接支持场景专用装，也没有数据支持“均衡”比例或某个具体新组套数量。</p></div>
    """)

    ch9 = chapter("九", "使用场景 × 痛点", "回答用户最关心的场景占比，并把每个场景内部的失败任务单独看。", f"""
      <div class="coverage"><strong>场景覆盖率 100%</strong><span>24/24条独立本品评论获得主场景；规则归并结果仅描述当前小样本，不代表市场份额。</span></div>
      {table(['主场景', '样本评论数', '占本品样本', '场景内痛点'], scene_rows)}
      <p class="note">场景占比只描述本品评论库样本，不可外推为真实买家场景占比或市场规模。</p>
      <p class="note">“频繁插拔”只有1条主场景评论，但另有一条通用场景评论描述类似滑脱，因此该问题按后果严重度进入P0验证，而不是按场景占比排序。</p>
    """)

    jtbd_rows = [
        ["快速选对端子", "3线规×2性别易混", "不试错、不浪费", "颜色-AWG-公母数量矩阵"],
        ["一次压接可靠", "钳型、剥线、位置影响结果", "轻拉不脱再安装", "步骤图+工具边界+自检"],
        ["以后能够维护", "拆装时容易拉到套管或导线", "不剪线也能拆换部件", "正确断开动作+循环验证"],
        ["潮湿环境选对产品", "Marine易被理解成Waterproof", "知道何时需要热缩密封", "连接器家族选择图"],
        ["保持常用库存", "不同项目消耗比例不同", "随手有正确规格", "120/220/420父体对比"],
    ]
    ch10 = chapter("十", "JTBD 任务地图", "用户真正购买的是任务进展，不是材质名词。", table(["核心任务", "约束", "期望结果", "产品/页面回应"], jtbd_rows))

    keyword_rows = []
    keyword_actions = {
        "高相关：盒装尼龙特征": "标题、图片和Bullet优先使用公母、颜色、绝缘与spade connector等准确识别语言。",
        "高相关：盒装/组套表达": "准确说明kit内容、线规、公母和数量，不借词推断最佳配比。",
        "类目相关：通用铲型": "可用于类目识别和后台同义表达，但不能替代盒装规格信息。",
        "任务相关：压接动作": "页面解释怎样压接和自检；工具兼容由评论、Alexa和购物篮共同验证。",
    }
    for label, terms in query_clusters:
        keyword_rows.append([
            f"<strong>{esc(label)}</strong>",
            "<br>".join(esc(term) for term in terms) or "未命中",
            keyword_actions[label],
        ])
    ch11 = chapter("十一", "搜索词与买家语言", "只使用品牌搜索查询中与铲型端子直接相关的原始词；相邻连接器词不混入核心语言。", f"""
      {table(['语义簇', '原始查询示例', '页面/产品动作'], keyword_rows)}
      <h3 class="subhead">相邻方案词：只用于边界与交叉导航</h3>
      <p>{' · '.join(esc(term) for term in adjacent_spade_terms[:10]) or '未识别到相邻铲型方案词'}</p>
      <p class="note">来源：US_搜索查询绩效_品牌视图_2026年第一二季度.csv，共2,000行、{supplemental['search_query_semantics']['total_terms_before_limit']}个去重原始词；其中盒装尼龙特征高相关词{len(strong_boxed_nylon_terms)}个，通用直型铲型词{len(generic_spade_terms)}个，相邻结构词{len(adjacent_spade_terms)}个。品牌视图不能证明这些词属于某个具体ASIN，也不展示搜索量、排名、CTR、CVR、购买份额或任何单指标归因。</p>
    """)

    ch12 = chapter("十二", "购买动机归因链", "继续追问“为什么要买一盒”，直到落到可观察的行为和结果。", """
      <div class="motive-list">
        <article><span>01</span><div><h3>避免临时缺规格</h3><p>项目进行中发现缺少正确线规/性别 → 不想停工去五金店 → 买一盒常用组合保持库存。</p></div></article>
        <article><span>02</span><div><h3>让设备以后更容易维护</h3><p>不愿每次拆设备都剪线重接 → 需要可断开的公母端子 → 缩短测试、替换和排故动作。</p></div></article>
        <article><span>03</span><div><h3>减少连接不确定性</h3><p>绞线加胶带不整洁也不稳定 → 颜色、线规和压接形成可重复流程 → 获得更专业的连接结果。</p></div></article>
        <article><span>04</span><div><h3>在环境约束下选对方案</h3><p>汽车振动、船舶潮湿或家电空间狭窄 → 需要明确端子能做什么、不能做什么 → 避免把绝缘误当密封。</p></div></article>
      </div>
    """)

    comp_total = competitor_deep["methodology"]["competitor_reviews_after_parent_dedupe"]
    comp_task_incomplete = dim_count(comp_dims, "任务_任务完成度", "未满足") + dim_count(comp_dims, "任务_任务完成度", "部分满足")
    ch13 = chapter("十三", "竞品VOC分层样本深挖、Listing、视觉与Q&A", "评论库内1,507条竞品分层样本逐条进入证据账本：先还原任务和结果，再与飞书真实评分、评论数、页面及Q&A交叉。", f"""
      <div class="scope-warning"><b>证据隔离与抽样边界：</b>竞品去重分层样本 N={comp_total}；本品去重分层样本 N={total}。这些频次只描述评论库样本，用于识别机制、任务和差异化机会；不得解释为产品差评率、故障率或市场发生率。产品真实评分与评论数以飞书Listing快照为准。</div>
      <div class="kpi-grid">
        <div><strong>{comp_total}</strong><span>分层样本逐条入账</span></div>
        <div><strong>{voc_coverage['direct']}</strong><span>直接行为证据</span></div>
        <div><strong>{voc_coverage['partial']}</strong><span>部分行为证据</span></div>
        <div><strong>{voc_coverage['insufficient']}</strong><span>信息不足评论</span></div>
        <div><strong>{voc_coverage['scene_coverage_pct']}%</strong><span>场景识别覆盖率</span></div>
        <div><strong>{voc_coverage['task_coverage_pct']}%</strong><span>任务识别覆盖率</span></div>
      </div>
      <p class="note">每条评论只计一个主问题，主问题频次可以加总；次要问题不进入标题频次。{insufficient_count}条信息不足评论仍保留在分母中，{heterogeneous_count}条有明确任务失败但跨多个机制或不足以稳定归因，单列为异构/待复核，不强行归因。</p>

      <div class="part-label">Part 1 · 竞品可比层级</div>
      {table(['竞品层级', 'ASIN数', '样本评论数', '行为证据覆盖', '主要问题'], cohort_rows)}
      <div class="scope-warning"><b>核心基线已收紧：</b>只有盒装、多规格、公母直型铲型进入核心直接竞品。单规格、纯母端、瓶装、袋装和旗型端子只作为邻近结构参考。当前Amazon页面还发现部分ASIN与原数据形态标签冲突，已在逐ASIN矩阵中标红。</div>
      <h3 class="subhead">核心直接竞品风险：仅使用可比的盒装多规格公母评论</h3>
      {table(['核心失败模式', '样本评论数', '占核心竞品样本', 'review_id示例'], core_issue_rows)}

      <div class="part-label">Part 2 · 矛盾需求地图</div>
      {table(['决策主题', '方向A', '方向B', 'VOC真正支持的决策'], contradiction_rows)}
      <div class="insight-box"><strong>反直觉结论</strong><p>VOC并没有支持一个统一数量、统一公母比例或统一规格比例；它证明的是成功窗口和消耗结构随任务变化。产品回应应该是清晰的基准混合装、待验证的包装层级和补充装，而不是直接宣布某个比例最优。</p></div>

      <div class="part-label">Part 3 · 场景与任务覆盖</div>
      <div class="two-col">
        <div><h3>评论明确出现的使用场景</h3>{table(['主场景', '样本评论数', '占评论库样本', '占已识别场景'], voc_scene_rows)}</div>
        <div><h3>用户真正要完成的任务</h3>{table(['主任务', '样本评论数', '占评论库样本', '占已识别任务'], voc_task_rows)}</div>
      </div>
      <p class="note">场景只在原文能确认环境或对象时识别；“压接端子”只能证明任务，不能自动推断成汽车、船舶或家电场景。</p>

      <div class="part-label">Part 4 · 逐ASIN任务失败与独有风险</div>
      {table(['品牌 / ASIN', '可比层级', '数据形态 / 当前Listing', '评论库样本数', '飞书评分 / 真实评论数', '行为证据覆盖', '任务结果', '高于样本基线的问题'], voc_asin_rows, 'deep-matrix')}
      <p class="note">飞书评分与评论数用于描述产品真实市场快照；其余列来自按星级分层的评论库。lift只表示该问题在单个ASIN样本内相对全部竞品样本的倍数，用于发现待查机制，不能判断真实质量优劣或故障率。</p>

      <div class="part-label">Part 5 · 评论库全部形态样本与根因链</div>
      <details><summary>展开1,507条跨形态分层样本问题表</summary><div class="detail-body">{table(['主失败模式', '样本评论数 / 样本内占比', '直接证据', '任务失败', '主要场景', '品类根因链'], voc_issue_rows, 'deep-matrix')}</div></details>
      <div class="scope-warning"><b>未被隐藏的两类评论：</b>{no_failure_count}条没有描述失败，用于验证品类价值；{heterogeneous_count}条描述了明确失败，但属于多重失效、相邻连接器形态或根因信息不足，保留在证据账本中等待更细分，不计入稳定问题家族。</div>

      <div class="part-label">Part 6 · 失败后果与用户补救行为</div>
      {table(['失败后的行为', '样本评论数', '占1,507条样本', '原话/结果示例'], failure_response_rows)}
      <p class="note">这些行为说明问题的实际代价：用户不仅表达不满，还会增加工序、改造端子、换方案、返工、弃用或退货。多个行为可同时出现在一条评论中，因此本表比例不能相加。</p>

      <div class="part-label">Part 7 · 场景 × 痛点</div>
      {table(['主场景', '已识别评论', '场景内主要痛点'], voc_scene_issue_rows)}
      <p class="note">场景内比例以该场景已识别评论为分母。每条评论只有一个主问题，因此同一场景内的主问题比例可以比较；场景样本量小于20时只作为方向信号。</p>

      <div class="part-label">Part 8 · 原话、行为、结果与根因</div>
      {''.join(voc_issue_details)}

      <div class="part-label">Part 9 · 规格消耗、缺数与配比信号</div>
      <div class="insight-box"><strong>中文结论</strong><p>共提取{len(spec_signal_rows)}条可用信号：{spec_signal_summary_text}。方向并不一致：低频个人用户认为数量过多，工业用户希望500/1000件装；有人希望增加母端，也有人因纯母端缺少公端而无法独立完成连接；线规配比同时出现“更多大规格”和“需要更小线规”。因此VOC支持按任务验证包装层级和补充装，不支持一个统一最佳配比。</p></div>
      {table(['review_id / 品牌', 'ASIN', '信号类型', '中文行为总结', '对产品决策的意义', '英文原话锚点'], spec_signal_rows, 'deep-matrix')}
      <p class="note">中文总结只翻译评论中可观察的行为和结果，不把单条偏好放大成市场需求。具体新品补充装仍需真实消耗、补购数量和任务频率验证。</p>

      <div class="part-label">Part 10 · 成功条件与用户实际取得的价值</div>
      {table(['成功条件', '样本评论数', '占1,507条样本', '原话/结果示例'], success_condition_rows)}
      {table(['价值结果', '样本评论数', '占1,507条样本', '明确完成任务'], voc_value_rows)}
      <div class="insight-box"><strong>VOC不是只看失败</strong><p>正向评论验证了价格与数量、多规格常备、连接牢固和操作简单等任务进展。产品开发不能只增加材料或规格，还要保留容易选择、容易压接和容易整理的成功条件。</p></div>

      <div class="part-label">Part 11 · 飞书竞品Listing表达结构</div>
      {table(['表达模式', '竞品ASIN数', '占已抓取竞品'], listing_pattern_rows)}
      {table(['品牌 / ASIN', 'Title', '售价', '图片数', 'A+', '主要表达'], competitor_listing_rows, 'listing-matrix')}
      <div class="insight-box"><strong>Listing与评论交叉</strong><p>70.6%的已抓取竞品Listing使用耐热、海事、户外或防水相关表达，29.4%强调压接牢固/防拉脱；但评论中仍出现过热、插合、拉脱和防水边界问题。这里能证明“声称与用户结果之间存在验证缺口”，不能证明某个表达导致差评。</p></div>

      <div class="part-label">Part 12 · 主图、副图与A+视觉深挖</div>
      <div class="visual-grid">{''.join(visual_cards)}</div>
      <p class="note">主图来自飞书Listing抓取；副图与A+通过当前Amazon ASIN页面抓取。飞书附件下载权限返回403，因此没有把附件元数据冒充成视觉分析。</p>
      {table(['ASIN / 可比角色', '视觉证据量', '做得好的地方', '信息缺口/风险', '对本品的学习'], amazon_visual_rows, 'deep-matrix')}
      {''.join(secondary_visual_sections)}

      <div class="part-label">Part 13 · 竞品Alexa犹豫点</div>
      {table(['犹豫主题', '问题数', '涉及ASIN', '原始问题示例'], qna_rows)}
      <p class="note">Q&A数据覆盖的高频问题集中在耐久/温度、电气边界、工具、线规、安装、汽车场景、防水与收纳。它们应成为图片、A+和样品验证的主动回答项。</p>

      <div class="part-label">Part 14 · 证据边界与审计文件</div>
      <div class="scope-warning">逐评论账本保存在<code>competitor_voc_ledger.csv/json</code>，汇总保存在<code>competitor_voc_deep_summary.json</code>，视觉抓取保存在<code>amazon_visual_evidence.json</code>。评论能证明用户行为和结果，不能替代材料、电气或寿命测试；静态页面抓取也不能证明转化效果。</div>
    """)

    ch14 = chapter("十四", "机会与差异化", "机会不是堆更多规格，而是让用户更确定地完成任务。", """
      <div class="opportunity-grid">
        <article><b>O1</b><h3>选择确定性</h3><p>三个父体准确数量、公母和颜色比例统一展示，尤其补齐220PCS Catalog记录。</p></article>
        <article><b>O2</b><h3>操作确定性</h3><p>匹配钳口、剥线长度、压接区和轻拉自检形成一套可执行流程。</p></article>
        <article><b>O3</b><h3>维护确定性</h3><p>验证套管保持和插拔循环，把“可拆”从模糊卖点变成有边界的使用价值。</p></article>
        <article><b>O4</b><h3>环境选择确定性</h3><p>尼龙铲型与热缩防水端子分工明确，避免Marine=Waterproof的误解。</p></article>
      </div>
    """)

    action_rows = [
        [badge("P0", "bad"), "表达", "规格/数量矩阵", "蓝/红/黄×AWG×公母数量；三个子体独立制作", "无需改产品"],
        [badge("P0", "bad"), "表达", "正确压接与自检", "剥线、插入、钳口、压接、轻拉检查", "先确认推荐钳口"],
        [badge("P0", "bad"), "防御", "非防水边界", "Fully Insulated Nylon ≠ Heat-Shrink Waterproof", "可立即执行"],
        [badge("P0", "bad"), "产品", "套管与插拔验证", "保持力、插入力、拔出力、循环后状态", "样品测试"],
        [badge("P1", "warn"), "产品", "工具-端子矩阵", "三种线规与候选钳口的压接结果", "新品组套前置"],
        [badge("P1", "warn"), "数据", "220PCS Catalog同步", "ASIN、标题、装箱和图片一致", "规格已确认"],
    ]
    decision_rows = [
        ["D1", "老链接", "准确规格/数量矩阵", badge("现在执行", "good"), "用户确认规格＋评论选型需求", "图片、A+、Bullet一致"],
        ["D2", "老链接", "压接步骤与轻拉自检", badge("验证后执行", "warn"), "成功/失败均与工具和操作窗口相关", "确认推荐钳口和剥线边界"],
        ["D3", "老链接", "尼龙绝缘≠热缩防水", badge("现在执行", "good"), "评论和Q&A直接出现环境误解", "删除或收紧无证防水暗示"],
        ["D4", "当前组套", "改变蓝红黄比例", badge("暂缓", "bad"), "规格偏好方向互相矛盾", "完成真实任务消耗测试"],
        ["D5", "新品", "单规格/成对补充装", badge("验证候选", "warn"), "存在耗尽、补购和不对等装箱信号", "确认耗尽规格、数量和补购任务"],
        ["D6", "新品", "端子＋压线钳系统", badge("验证候选", "warn"), "兼容问题成立，实体组套需求未成立", "端子×线规×钳口矩阵＋用户方案偏好"],
        ["D7", "新品", "场景专用装", badge("暂缓", "bad"), "只有场景证据，没有预设组件诉求", "取得任务级组件和数量证据"],
        ["D8", "产品改进", "套管保持与插拔循环", badge("进入样品测试", "warn"), "本品和核心竞品均出现断开失效", "保持力、插入力、拔出力、循环后状态"],
        ["D9", "数量层级", "500/1000件专业装", badge("小规模验证", "warn"), "1条工业用户高消耗直接证据", "与小包装需求并行验证，不直接量产"],
    ]
    ch15 = chapter("十五", "改进建议、优先级与决策账本", "把产品、表达、新品和证据门放进同一张账本，避免不同章节互相冲突。", f"""
      {table(["优先级", "责任类型", "动作", "交付标准", "边界"], action_rows)}
      <h3 class="subhead">统一决策账本</h3>
      {table(["ID", "适用分支", "决策", "状态", "证据", "下一道门"], decision_rows, 'deep-matrix')}
    """)

    image_cn = {
        "image_1": ("主图", "让买家一眼确认所选子体、实际盒装、公母端子和包装数量。"),
        "image_2": ("规格选择", "解释红/蓝/黄对应的线规、公母形态，以及所选子体的准确数量。"),
        "image_3": ("使用场景", "展示汽车附件、家电维修和工作台DIY三类真实任务。"),
        "image_4": ("压接信任", "教会买家匹配线规、剥线、正确钳口压接，并做轻拉自检。"),
        "image_5": ("连接与维护", "展示端子完全插合，并从连接体正确断开，避免拉扯导线或套管。"),
        "image_6": ("使用边界", "明确全绝缘尼龙端子不等于热缩防水端子，并提示按设备要求选型。"),
        "image_7": ("变体对比", "按120/220/420PCS准确装箱和库存用途，帮助买家选择盒装规格。"),
    }
    image_rows = []
    for item in image_brief["images"]:
        role_cn, question_cn = image_cn[item["image_id"]]
        image_rows.append([
            f"<strong>{esc(item['image_id'].replace('image_', '图'))}</strong>",
            badge(role_cn, "neutral"),
            esc(question_cn),
            esc(item["copy_candidate"] or "无文字"),
            "<br>".join(f"<code>{esc(rid)}</code>" for rid in item.get("voc_anchor", [])[:4]),
        ])
    ch16 = chapter("十六", "7张图片策略", "每张图只回答一个买家问题，并绑定评论证据和需要的实拍/验证。", f"""
      <div class="strategy-banner"><strong>总策略</strong><p>不再泛泛承诺“可靠”，而是用准确变体、正确操作、压接自检和环境边界建立信任。图片顺序帮助买家完成选规格、压接、检查、连接与选盒装数量。</p></div>
      {table(['图片', '角色', '回答的问题', '文案候选', 'VOC锚点'], image_rows)}
      <details><summary>查看视觉 Style Lock</summary><pre>{esc(json.dumps(image_brief.get('style_lock', {}), ensure_ascii=False, indent=2))}</pre></details>
    """)

    aplus_cn = {
        "module_1": ("它帮助我完成什么任务？", "以汽车附件、家电和工作台维修为背景，展示可拆卸、易整理的连接；先讲任务进展，不讲空泛质量。"),
        "module_2": ("我该选哪种颜色、线规、公母和数量？", "用三张线规卡和120/220/420变体表解释选择，并准确标注每种公母数量。"),
        "module_3": ("怎样压接并判断结果合格？", "四步展示匹配线规、剥线、放入绝缘端子钳口、压接并轻拉检查，同时给出一个错误压接示例。"),
        "module_4": ("什么时候用尼龙铲型，什么时候用热缩密封端子？", "对比可拆卸全绝缘连接与密封热缩方案，并披露反复断开和电气应用边界。"),
        "module_5": ("哪种盒装数量适合我的工作习惯？", "比较120/220/420的库存角色，并集中回答压线钳、线规、潮湿环境、拆卸方式和装箱内容。"),
    }
    module_rows = []
    for item in aplus["modules"]:
        question_cn, direction_cn = aplus_cn[item["module_id"]]
        module_rows.append([
            f"<strong>{esc(item['module_id'].replace('module_', '模块'))}</strong>",
            esc(item["headline_candidate"]),
            esc(question_cn),
            esc(direction_cn),
            "<br>".join(f"<code>{esc(rid)}</code>" for rid in item.get("voc_anchor", [])[:4]),
        ])
    ch17 = chapter("十七", "A+ 内容方案", "浏览路径从任务认知开始，经过选型和操作证明，最后处理边界与变体选择。", f"""
      <div class="strategy-banner"><strong>策略：信任与清晰度优先</strong><p>先让买家理解产品能推进什么维修任务，再依次解决规格选择、正确压接、使用边界和盒装数量选择。</p></div>
      {table(['模块', '英文Headline候选', '买家问题', '中文执行方向', 'VOC锚点'], module_rows)}
      <div class="pathway"><b>浏览路径</b><span>任务价值 → 规格选择 → 压接证明 → 环境边界 → 变体选择与常见问题</span></div>
    """)

    bullets = listing["bullet_points"]["bullets"]
    bullet_html = "".join(f"<li><span>B{i}</span><p>{esc(text)}</p></li>" for i, text in enumerate(bullets, 1))
    variant_rows = []
    for asin in ["B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"]:
        item = listing_variants[asin]
        variant_rows.append([
            f"<code>{asin}</code>", esc(item["title"]["text"]),
            esc(item["item_highlights"]["text"]), esc(item["bullet_points"]["bullets"][0])
        ])
    claims = listing.get("claim_ledger", [])
    pending = [item for item in claims if item.get("status") != "approved"]
    ch18 = chapter("十八", "CDQ Listing 文案", "最终文案优先写清规格、操作和边界，不使用未证材料与性能绝对声称。", f"""
      <div class="copy-block"><label>Title · {listing['title']['char_count']} chars</label><p>{esc(listing['title']['text'])}</p></div>
      <div class="copy-block"><label>Item Highlights · {listing['item_highlights']['char_count']} chars</label><p>{esc(listing['item_highlights']['text'])}</p></div>
      <ol class="bullets">{bullet_html}</ol>
      <h3 class="subhead">三个子体差异文案</h3>
      {table(['ASIN', 'Title', 'Item Highlights', '精确装箱 Bullet'], variant_rows)}
      <h3 class="subhead">条件 Claim</h3>
      <ul class="clean-list">{''.join(f'<li><code>{esc(item["claim_id"])}</code> {esc(item["claim_text"])} — {esc(item["boundary"])}</li>' for item in pending)}</ul>
    """)

    concept_cn = {
        "P1": ("可维护循环铲型端子", "维护时需要反复断开和重新连接的部件", "反复断开时套管或压接连接可能分离", "开发套管保持受控的端子，并发布经验证的正确断开方法", "对全部线规验证套管保持、插入力、拔出力和多次插拔循环"),
        "P2": ("端子与压线钳匹配系统", "首次或偶尔使用绝缘端子压接的用户", "工具钳型、剥线和端子几何不匹配会导致变形或拉脱", "先建立端子-钳口兼容矩阵，再比较仅指导、可选工具和实体组套三种回应", "覆盖22、18、16、14、12 AWG的工具-端子矩阵，并观察拉脱与变形"),
        "P3": ("环境适配连接器选择系统", "船舶、拖车、户外或临水布线", "Marine表述容易被理解成防水性能", "先建立尼龙铲型、热缩对接、环形和铲型端子的跨品类选择指南；有直接任务证据后再测试实体组套", "确认每类连接器的环境等级和包装表述"),
    }
    concept_rows = []
    for item in development["product_concepts"]:
        name_cn, scene_cn, failure_cn, response_cn, proof_cn = concept_cn[item["concept_id"]]
        concept_rows.append([
            f"<code>{esc(item['concept_id'])}</code><br><strong>{esc(name_cn)}</strong><br><small>{esc(item['concept_name'])}</small>",
            esc(scene_cn), esc(failure_cn), esc(response_cn), esc(proof_cn)
        ])
    bundle_cn = {
        "S1": (
            "压接兼容性验证候选",
            "偶发的汽车、家电和DIY维修",
            ["混合尼龙铲型端子（配比待定）", "候选绝缘端子压线钳/钳口（待测试）", "剥线长度与钳口位置卡", "练习线材样品"],
            "先证明各线规与候选工具兼容，再测试用户更需要操作指导、可选工具还是实体组套；当前不批准组套。",
            "问题有评论和Alexa直接支持；实体组套需求没有直接证据。",
        ),
        "S2": (
            "单规格补充装候选",
            "混合盒中某个线规或公母端先耗尽后的补货",
            ["单一线规或单一公母端", "数量待真实消耗数据确定"],
            "记录不同任务中的线规、公母端消耗和补货数量；搜索词、目录和共购不能证明需求规模。",
            "跨来源候选；目前不足以确定规格、数量和优先级。",
        ),
        "S3": (
            "场景专用装",
            "汽车、船舶、家电或维护类预设组套",
            ["暂不定义组件", "暂不定义数量"],
            "先取得用户明确要求预设场景组套的任务证据，再定义组件、数量和环境边界。",
            "证据不足，暂缓；识别出使用场景不等于证明组套需求。",
        ),
    }
    bundle_rows = []
    for item in development["bundle_architecture"]:
        name_cn, scene_cn, components_cn, validation_cn, evidence_cn = bundle_cn[item["sku_id"]]
        status_tone = "bad" if item.get("status") == "hold" else "warn"
        status_text = "暂缓" if item.get("status") == "hold" else "待验证"
        bundle_rows.append([
            f"<code>{esc(item['sku_id'])}</code><br><strong>{esc(name_cn)}</strong><br><small>{esc(item['sku_name'])}</small>",
            esc(scene_cn), "<br>".join(f"• {esc(component)}" for component in components_cn),
            f"{badge(status_text, status_tone)}<p>{esc(evidence_cn)}</p>",
            esc(validation_cn),
        ])
    test_cn = {
        "T1": ("压接完成质量", "逐线规搭配候选钳口，检查变形和套管位移，并与当前产品和选定竞品比较拉脱表现", "完成基准测试后由工程定义门槛；批准前不写营销阈值"),
        "T2": ("反复断开", "按计划循环次数测量插入/拔出行为和套管保持，并始终使用拟定的正确断开方法", "批准的维护循环内不得出现套管分离或不可接受的夹持力下降"),
        "T3": ("电气使用边界", "在支持线规和批准设备条件下进行温升与导通测试", "满足有文件记录的工程与安全要求"),
        "T4": ("包装准确性", "逐子体核对颜色、公母和数量，并检查分仓、图片、Catalog和文案一致性", "Catalog、包装、图片和实物数量完全一致"),
        "T5": ("用户操作", "观察新手和熟练用户选线规、放置工具、压接、自检和断开", "无需隐藏指导或不安全变通即可完成任务"),
    }
    test_rows = []
    for item in development["prototype_validation_plan"]:
        task_cn, method_cn, gate_cn = test_cn[item["test_id"]]
        test_rows.append([
            f"<code>{esc(item['test_id'])}</code>", esc(task_cn), esc(method_cn), esc(gate_cn)
        ])
    exclusion_cn = [
        "T1完成前，不得声称端子与组套压线钳已经匹配兼容。",
        "不得把未来改进的套管保持或插拔循环寿命写入当前库存。",
        "无证据时不得声称防水、热缩密封、安培值、拉力、壁厚、合金牌号或耐腐蚀时长。",
        "未来组套中的工具和组件不得出现在当前120/220/420PCS包装图片或文案中。",
    ]
    development_gate_rows = [
        ["混合规格装", badge("有直接支持", "good"), "本品评论认可三线规、公母组合和工具箱常备价值。", "保留为基准形态；比例仍需按真实任务消耗验证。"],
        ["单规格/单性别补充装", badge("跨来源候选", "warn"), "评论出现规格消耗不一致；搜索、目录和共购存在单规格行为。", "验证耗尽规格、补购任务、数量和可接受SKU复杂度。"],
        ["端子＋压线钳系统", badge("问题成立，组套未成立", "warn"), "评论与Alexa证明工具兼容影响结果；购物篮只证明工具会被单独共购。", "先完成端子×钳口矩阵，再比较指导、可选加购和实体组套。"],
        ["场景专用装", badge("证据不足", "bad"), "能够识别汽车、船舶、家电等场景，但没有直接的预设组套诉求。", "暂缓，先取得任务级组件和数量证据。"],
    ]
    publish_gate_cn = {
        "G1": ("问题成立", "评论与Alexa直接证明：工具、剥线和端子匹配会影响压接结果。"),
        "G2": ("回应路线选定", "尚未比较操作指导、可选工具加购和实体组套哪种回应更有效。"),
        "G3": ("样品完成测试", "T1压接矩阵、BOM和装箱数量验证尚未完成。"),
        "G4": ("用户任务测试通过", "尚未观察新手独立完成选型、压接、自检与正确断开。"),
        "G5": ("产品定义批准", "组件、规格比例、数量、成本与可用Claims尚未冻结。"),
    }
    gate_status_cn = {
        "passed": ("已通过", "good"),
        "pending": ("待决策", "warn"),
        "blocked": ("未通过", "bad"),
    }
    publish_gate_rows = []
    for item in new_product_contract.get("publish_gates", []):
        label_cn, evidence_cn = publish_gate_cn.get(
            item.get("gate_id"), (item.get("label", "发布门"), item.get("evidence", ""))
        )
        status_text, status_tone = gate_status_cn.get(item.get("status"), ("待验证", "warn"))
        publish_gate_rows.append([
            f"<code>{esc(item.get('gate_id'))}</code>",
            esc(label_cn),
            badge(status_text, status_tone),
            esc(evidence_cn),
        ])
    development_html = f"""
    <section class="chapter development" id="development" data-chapter="新品">
      <div class="chapter-heading"><span class="chapter-number">新品</span><div><h2>产品开发与组套分支</h2><p>与现有老链接完全隔离；概念阶段的功能禁止写入当前Listing。</p></div></div>
      <div class="recommended"><span>优先验证的问题</span><h3>压接兼容性，不批准组套</h3><p>评论和Alexa证明用户会因钳口、剥线和端子匹配不当而变形或拉脱；购物篮只证明压线钳会被单独共购。先做端子-钳口测试，再比较操作指导、可选工具和实体组套，不能直接推出Starter Kit。</p></div>
      <h3 class="subhead">组套机会证据门</h3>{table(['方向', '证据状态', '当前能证明什么', '下一步'], development_gate_rows)}
      <h3 class="subhead">产品概念</h3>{table(['概念', '目标场景', '当前失败', '产品回应', '待验证'], concept_rows)}
      <h3 class="subhead">组套架构</h3>{table(['SKU', '目标场景', '候选组件', '证据状态', '验证边界'], bundle_rows)}
      <h3 class="subhead">样品验证计划</h3>{table(['测试', '任务', '方法', '通过门槛'], test_rows)}
      <h3 class="subhead">新品发布门</h3>
      <div class="scope-warning"><strong>当前状态：只允许内部线框，不生成可发布新品文案</strong><p>只有五道门全部通过，才进入新品图片、A+与Listing的正式制作。当前仅G1通过，不能把“Starter Kit”或任何配比写成已确定产品。</p></div>
      {table(['门槛', '判断', '状态', '当前证据'], publish_gate_rows)}
      <div class="exclusion"><strong>当前老链接禁入</strong><ul>{''.join(f'<li>{esc(item)}</li>' for item in exclusion_cn)}</ul></div>
    </section>"""

    appendix = f"""
    <section class="appendix" id="appendix">
      <h2>方法与文件附录</h2>
      <div class="two-col"><div class="panel"><h3>统计口径</h3><ul class="clean-list">
        <li>评论库为按产品星级分层抓取的样本，不是各ASIN评论全集。</li><li>1,554条评论库样本全部打标，78/78批次成功。</li><li>本品样本按review_id+正文去重为24条。</li>
        <li>样本星级构成、均分、低星占比和问题占比不得解释为产品真实分布；真实评分和评论数使用飞书Listing记录。</li>
        <li>〇至十二章只用本品；第十三章才使用竞品参考。</li><li>搜索词只用于语义，不分析经营指标。</li>
      </ul></div><div class="panel"><h3>交付文件</h3><ul class="clean-list">
        <li><code>target_voc_evidence.json</code></li><li><code>competitor_voc_ledger.csv/json</code></li>
        <li><code>competitor_voc_deep_summary.json</code></li><li><code>competitor_deep_evidence.json</code></li>
        <li><code>supplemental_evidence.json</code></li><li><code>feishu_report_evidence.json</code></li>
        <li><code>image_strategy_brief.json</code></li>
        <li><code>aplus_content_plan.json</code></li><li><code>listing_copy_variants.json</code></li>
        <li><code>listing_copy_variant_integrity.json</code></li>
        <li><code>product_development_brief.json</code></li>
      </ul></div></div>
    </section>"""

    chapters = [ch0, ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11, ch12, ch13, ch14, ch15, ch16, ch17, ch18]
    nav_items = [
        ("chapter-〇", "〇", "第一屏判断"), ("chapter-一", "一", "洞察总览"),
        ("chapter-二", "二", "数据与规格"), ("chapter-三", "三", "用户画像"),
        ("chapter-四", "四", "典型用户"), ("chapter-五", "五", "卖点验证"),
        ("chapter-六", "六", "痛点根因"), ("chapter-七", "七", "规格消耗"),
        ("chapter-八", "八", "补充证据"), ("chapter-九", "九", "场景痛点"),
        ("chapter-十", "十", "JTBD"), ("chapter-十一", "十一", "关键词"),
        ("chapter-十二", "十二", "购买动机"), ("chapter-十三", "十三", "竞品分析"),
        ("chapter-十四", "十四", "机会差异化"), ("chapter-十五", "十五", "改进优先级"),
        ("chapter-十六", "十六", "图片策略"), ("chapter-十七", "十七", "A+方案"),
        ("chapter-十八", "十八", "Listing文案"), ("development", "新品", "开发与组套"),
    ]
    nav_html = "".join(f'<a href="#{target}"><span>{number}</span>{title}</a>' for target, number, title in nav_items)

    css = r"""
    :root{--ink:#1d2733;--muted:#637083;--line:#d9e0e8;--soft:#f5f7f9;--red:#c93632;--blue:#1769aa;--yellow:#d59a00;--green:#16734a;--orange:#a65b16;--nav:248px}
    *{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#eef2f5;color:var(--ink);font-family:Inter,"Microsoft YaHei",Arial,sans-serif;line-height:1.65;letter-spacing:0}
    [hidden]{display:none!important}.progress{position:fixed;left:0;top:0;height:3px;background:var(--red);z-index:20;width:0}.layout{display:grid;grid-template-columns:var(--nav) minmax(0,1fr);min-height:100vh}
    aside{position:sticky;top:0;height:100vh;background:#18212b;color:#dce3ea;padding:24px 18px;overflow:auto}aside h1{font-size:16px;line-height:1.4;margin:0 0 6px;color:#fff}aside>p{font-size:12px;color:#9fb0c1;margin:0 0 18px}
    nav{display:grid;gap:2px}nav a{display:flex;align-items:center;gap:10px;padding:7px 9px;color:#becbd8;text-decoration:none;font-size:13px;border-left:2px solid transparent}nav a span{width:28px;color:#8194a7;font-weight:700}nav a:hover,nav a.active{background:#243241;color:#fff;border-left-color:#e0a300}nav a.active span{color:#e7b62f}
    main{max-width:1180px;width:100%;margin:0 auto;background:#fff;box-shadow:0 0 0 1px #dce2e8}.report-header{padding:40px 48px 34px;border-bottom:1px solid var(--line);background:#fff}.eyebrow{font-size:13px;color:var(--red);font-weight:800;text-transform:uppercase}.report-header h1{font-size:36px;line-height:1.18;margin:8px 0 12px;letter-spacing:0}.report-header .subtitle{font-size:17px;color:var(--muted);max-width:820px}.meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}.reading-switch{display:inline-flex;margin-top:20px;border:1px solid #bfc9d3;border-radius:6px;overflow:hidden;background:#fff}.reading-switch button{min-height:36px;padding:7px 12px;border:0;border-right:1px solid #bfc9d3;background:#fff;color:#445163;font:700 13px/1.2 inherit;cursor:pointer}.reading-switch button:last-child{border-right:0}.reading-switch button:hover{background:#f3f6f8}.reading-switch button.active{background:#25384a;color:#fff}
    .chapter{padding:38px 48px;border-bottom:8px solid #eef2f5;scroll-margin-top:14px}.chapter-heading{display:grid;grid-template-columns:56px 1fr;gap:16px;align-items:start;margin-bottom:26px}.chapter-number{display:grid;place-items:center;width:52px;height:52px;border:1px solid var(--line);background:#f8fafb;color:var(--blue);font-weight:900;font-size:18px}.chapter-heading h2{font-size:27px;margin:0 0 4px}.chapter-heading p{margin:0;color:var(--muted)}
    h3.subhead{font-size:18px;margin:28px 0 12px}.badge{display:inline-flex;align-items:center;padding:2px 7px;border:1px solid #cbd4dd;background:#f4f6f8;color:#445163;font-size:12px;font-weight:700;border-radius:4px}.badge.good{color:#0d6b44;border-color:#9acdb6;background:#edf8f3}.badge.warn{color:#8a520d;border-color:#e4c18e;background:#fff8ea}.badge.bad{color:#9e2925;border-color:#e1aaa7;background:#fff1f0}
    .status{display:flex;justify-content:space-between;gap:20px;padding:14px 16px;border-left:4px solid var(--orange);background:#fff7eb;margin-bottom:20px}.status span{color:#76522e}.thesis{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:22px 0}.thesis span{font-size:12px;color:var(--muted);font-weight:800}.thesis h3{font-size:25px;line-height:1.45;margin:5px 0 0}
    .flow{display:grid;grid-template-columns:repeat(9,auto);gap:8px;align-items:center;margin:24px 0;overflow:auto}.flow div{min-width:150px;padding:12px;border:1px solid var(--line);background:#fafbfc}.flow div span{color:var(--red);font-weight:900}.flow div strong,.flow div small{display:block}.flow div small{color:var(--muted);margin-top:4px}.flow i{color:#8794a3}
    .decision-grid,.persona-grid,.opportunity-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.decision-grid article,.persona-grid article,.opportunity-grid article{border:1px solid var(--line);padding:16px;background:#fff}.decision-grid h3,.persona-grid h3,.opportunity-grid h3{font-size:16px;margin:4px 0}.decision-grid p,.persona-grid p,.opportunity-grid p{margin:0;color:#4f5c6b}.persona-grid{grid-template-columns:repeat(4,1fr)}.persona-grid span{color:var(--blue);font-size:22px;font-weight:900}.persona-grid small{color:var(--muted)}
    .insight-list{display:grid;gap:0;border-top:1px solid var(--line)}.insight-list article{display:grid;grid-template-columns:52px 1fr;gap:14px;padding:17px 0;border-bottom:1px solid var(--line)}.insight-list b{font-size:18px;color:var(--blue)}.insight-list h3{margin:0 0 4px;font-size:17px}.insight-list p{margin:0;color:#4f5c6b}
    .kpi-grid{display:grid;grid-template-columns:repeat(6,1fr);border:1px solid var(--line);margin-bottom:22px}.kpi-grid div{padding:16px 12px;border-right:1px solid var(--line);text-align:center}.kpi-grid div:last-child{border:0}.kpi-grid strong{font-size:24px;display:block}.kpi-grid span{font-size:12px;color:var(--muted)}.two-col{display:grid;grid-template-columns:1fr 1fr;gap:16px}.panel{border:1px solid var(--line);padding:18px}.panel h3{margin:0 0 13px;font-size:16px}.big-number{font-size:44px;font-weight:900;color:var(--blue);margin:0}.bar-row{margin:10px 0}.bar-label{display:flex;justify-content:space-between;font-size:13px}.bar-track{height:8px;background:#e8edf1;margin-top:4px}.bar-track span{display:block;height:100%}
    .table-wrap{overflow-x:auto;border:1px solid var(--line)}table{border-collapse:collapse;width:100%;font-size:13px}th{background:#f3f6f8;text-align:left;color:#445163}th,td{padding:10px 11px;border-bottom:1px solid var(--line);vertical-align:top}tbody tr:last-child td{border-bottom:0}tbody tr:hover{background:#fafcfd}.spec-table td:nth-child(n+2){text-align:center}.spec-figure{margin:18px 0 0;border:1px solid var(--line);padding:12px}.spec-figure img{display:block;max-width:100%;margin:auto}.spec-figure figcaption{text-align:center;color:var(--muted);font-size:12px;margin-top:7px}
    .note{padding:10px 12px;background:#f6f8fa;border-left:3px solid #8b98a7;color:#566474;font-size:13px}.quote{margin:14px 0;padding:16px 18px;border-left:4px solid var(--blue);background:#f4f8fb}.quote p{font-size:15px;margin:0 0 8px}.quote footer{color:#445163}.boundary{font-size:12px;color:var(--muted);margin-top:6px}.chain{padding:11px 14px;background:#edf7f2;border-left:3px solid var(--green);margin-bottom:22px}.chain.danger{background:#fff1f0;border-color:var(--red)}.chain.caution{background:#fff8ea;border-color:var(--yellow)}
    .pain-block{border:1px solid var(--line);padding:18px;margin:12px 0}.pain-block header{display:flex;align-items:center;gap:12px}.pain-block header span{font-size:12px;font-weight:800;color:#fff;background:var(--red);padding:3px 7px}.pain-block.p1 header span{background:var(--orange)}.pain-block.p2 header span{background:#687789}.pain-block h3{margin:0;font-size:18px}.pain-block p{margin:8px 0 0}
    .callout,.insight-box,.scope-warning,.strategy-banner,.recommended,.coverage,.pathway{padding:14px 16px;background:#f4f8fb;border-left:4px solid var(--blue);margin:16px 0}.metric-strip{display:grid;grid-template-columns:repeat(3,1fr);border:1px solid var(--line)}.metric-strip div{padding:18px;text-align:center;border-right:1px solid var(--line)}.metric-strip div:last-child{border:0}.metric-strip strong,.metric-strip span{display:block}.metric-strip strong{font-size:25px}.metric-strip span{color:var(--muted)}
    .signal-list,.clean-list{padding-left:19px}.signal-list li,.clean-list li{margin:8px 0}.coverage{display:flex;justify-content:space-between;gap:20px}.keyword-groups{display:grid;grid-template-columns:1fr 1fr;gap:12px}.keyword-groups article{border:1px solid var(--line);padding:14px}.keyword-groups h3{margin:0 0 5px;font-size:15px}.keyword-groups p{margin:0;color:#4f5c6b}.motive-list{border-top:1px solid var(--line)}.motive-list article{display:grid;grid-template-columns:45px 1fr;gap:12px;padding:15px 0;border-bottom:1px solid var(--line)}.motive-list span{font-weight:900;color:var(--red)}.motive-list h3,.motive-list p{margin:0}.scope-warning{background:#fff8ea;border-color:var(--yellow)}
    .source-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:24px}.source-grid.three{grid-template-columns:repeat(3,1fr)}.source-grid article{border:1px solid var(--line);padding:14px}.source-grid span,.source-grid strong{display:block}.source-grid span{font-size:12px;color:var(--muted);font-weight:800}.source-grid strong{font-size:22px;margin:3px 0}.source-grid p{margin:0;color:#4f5c6b;font-size:13px}.part-label{margin:30px 0 12px;padding-bottom:7px;border-bottom:2px solid #25384a;color:#25384a;font-weight:900;font-size:16px}.detail-body{padding:14px}.detail-body>p{margin-top:0}.competitor-quote{background:#faf7f2;border-left-color:var(--orange)}.deep-matrix{min-width:980px}.listing-matrix{min-width:1100px}.visual-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.visual-grid figure{margin:0;border:1px solid var(--line);background:#fff}.visual-grid img{display:block;width:100%;aspect-ratio:1/1;object-fit:contain;background:#fff}.visual-grid figcaption{padding:8px;font-size:11px}.visual-grid figcaption b,.visual-grid figcaption code,.visual-grid figcaption span{display:block;margin:2px 0}.secondary-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.secondary-grid figure{margin:0;border:1px solid var(--line);background:#fff;min-width:0}.secondary-grid img{display:block;width:100%;aspect-ratio:1/1;object-fit:contain;background:#fff}.secondary-grid figcaption{padding:7px 8px;color:var(--muted);font-size:11px}
    .opportunity-grid{grid-template-columns:1fr 1fr}.opportunity-grid b{color:var(--red)}details{border:1px solid var(--line);margin-top:14px}summary{cursor:pointer;padding:12px;font-weight:700;background:#f6f8fa}details pre{white-space:pre-wrap;padding:14px;margin:0;font-size:12px}.pathway{display:flex;gap:12px}.copy-block{border:1px solid var(--line);margin:12px 0}.copy-block label{display:block;background:#f4f6f8;padding:7px 10px;color:var(--muted);font-size:12px}.copy-block p{margin:0;padding:14px;font-family:ui-monospace,Consolas,monospace}.bullets{list-style:none;padding:0;counter-reset:none}.bullets li{display:grid;grid-template-columns:38px 1fr;border-bottom:1px solid var(--line)}.bullets li:first-child{border-top:1px solid var(--line)}.bullets li span{padding:12px 7px;color:var(--blue);font-weight:900}.bullets li p{padding:12px 0;margin:0}
    .development{border-top:5px solid var(--yellow)}.recommended{background:#fff8ea;border-color:var(--yellow)}.recommended span{font-size:12px;font-weight:800;color:#8a520d}.recommended h3{margin:3px 0}.recommended p{margin:0}.exclusion{border:1px solid #e1aaa7;background:#fff4f3;padding:16px;margin-top:18px}.appendix{padding:36px 48px;background:#f5f7f9}.appendix h2{margin-top:0}
    code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;background:#eef2f5;padding:1px 4px;border-radius:3px}.mobile-nav{display:none}
    @media(max-width:980px){.layout{display:block}aside{position:fixed;left:-270px;width:260px;z-index:12;transition:left .2s}aside.open{left:0}.mobile-nav{display:block;position:fixed;right:14px;bottom:14px;z-index:14;border:0;background:#18212b;color:#fff;padding:10px 13px}.report-header,.chapter,.appendix{padding-left:24px;padding-right:24px}.kpi-grid{grid-template-columns:repeat(3,1fr)}.persona-grid{grid-template-columns:1fr 1fr}.decision-grid{grid-template-columns:1fr}.source-grid,.source-grid.three{grid-template-columns:1fr 1fr}.visual-grid{grid-template-columns:repeat(3,1fr)}.secondary-grid{grid-template-columns:repeat(3,minmax(0,1fr))}.flow{grid-template-columns:1fr}.flow i{display:none}}
    @media(max-width:640px){.report-header h1{font-size:28px}.chapter-heading{grid-template-columns:42px 1fr}.chapter-number{width:40px;height:40px;font-size:14px}.chapter-heading h2{font-size:22px}.two-col,.keyword-groups,.opportunity-grid,.persona-grid,.source-grid,.source-grid.three{grid-template-columns:1fr}.visual-grid,.secondary-grid{grid-template-columns:1fr 1fr}.kpi-grid{grid-template-columns:1fr 1fr}.metric-strip{grid-template-columns:1fr}.metric-strip div{border-right:0;border-bottom:1px solid var(--line)}.coverage,.status,.pathway{display:block}.status strong,.status span{display:block}.status span{margin-top:6px}.table-wrap{margin-left:-12px;margin-right:-12px}.report-header,.chapter,.appendix{padding-left:18px;padding-right:18px}.reading-switch{display:grid;grid-template-columns:1fr;width:100%}.reading-switch button{border-right:0;border-bottom:1px solid #bfc9d3}.reading-switch button:last-child{border-bottom:0}}
    @media print{aside,.mobile-nav,.progress{display:none}.layout{display:block}main{box-shadow:none;max-width:none}.chapter{break-before:page;border-bottom:0}.report-header{break-after:page}}
    """

    js = r"""
    const links=[...document.querySelectorAll('nav a')], sections=[...document.querySelectorAll('[data-chapter]')];
    const progress=document.querySelector('.progress');
    const observer=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting){links.forEach(a=>a.classList.toggle('active',a.getAttribute('href')==='#'+entry.target.id));}})},{rootMargin:'-20% 0px -70% 0px'});
    sections.forEach(s=>observer.observe(s));
    addEventListener('scroll',()=>{const h=document.documentElement;progress.style.width=((h.scrollTop/(h.scrollHeight-h.clientHeight))*100)+'%';});
    const aside=document.querySelector('aside');document.querySelector('.mobile-nav').onclick=()=>aside.classList.toggle('open');
    links.forEach(a=>a.onclick=()=>aside.classList.remove('open'));
    const readingSets={
      decision:new Set(['chapter-〇','chapter-一','chapter-六','chapter-十三','chapter-十四','chapter-十五','development']),
      execution:new Set(['chapter-〇','chapter-一','chapter-五','chapter-六','chapter-七','chapter-八','chapter-九','chapter-十','chapter-十二','chapter-十三','chapter-十四','chapter-十五','chapter-十六','chapter-十七','chapter-十八','development'])
    };
    const readingButtons=[...document.querySelectorAll('[data-reading-mode]')];
    function setReadingMode(mode){
      const allowed=readingSets[mode];
      sections.forEach(section=>section.hidden=Boolean(allowed&&!allowed.has(section.id)));
      links.forEach(link=>link.hidden=Boolean(allowed&&!allowed.has(link.getAttribute('href').slice(1))));
      document.querySelector('.appendix').hidden=mode!=='full';
      readingButtons.forEach(button=>button.classList.toggle('active',button.dataset.readingMode===mode));
      scrollTo({top:0,behavior:'smooth'});
    }
    readingButtons.forEach(button=>button.addEventListener('click',()=>setReadingMode(button.dataset.readingMode)));
    setReadingMode('full');
    """

    document = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>盒装尼龙铲型 VOC 最终报告</title><style>{css}</style></head>
    <body><div class="progress"></div><button class="mobile-nav">目录</button><div class="layout"><aside><h1>盒装尼龙铲型 VOC</h1><p>十九章最终报告 · 2026-07-22</p><nav>{nav_html}</nav></aside><main>
    <header class="report-header"><div class="eyebrow">Amazon VOC · Listing Optimization + Product Development</div><h1>盒装尼龙铲型接线端子父体</h1><p class="subtitle">基于按星级分层抓取的评论库样本逐条分析、本品父体去重、竞品隔离、飞书真实评分与评论数、搜索词语义及用户确认规格矩阵形成的十九章报告。</p><div class="meta">{badge('B0G34NN9JY')}{badge('B0G34JWG2W')}{badge('B0G34K91Y3')}{badge('24条本品分层样本','warn')}{badge('1,507条竞品分层样本')}{badge(f'飞书 {own_true_rating} / {own_true_review_count}条','good')}{badge('规格已校正','good')}</div><div class="reading-switch" role="group" aria-label="阅读模式"><button type="button" data-reading-mode="full">完整十九章</button><button type="button" data-reading-mode="decision">5分钟决策</button><button type="button" data-reading-mode="execution">20分钟执行</button></div></header>
    {''.join(chapters)}{development_html}{appendix}</main></div><script>{js}</script></body></html>"""
    return document


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--project-dir", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    project_dir = Path(args.project_dir)
    tagged_files = sorted(output_dir.glob("评论采集及打标数据_*.csv"))
    if not tagged_files:
        raise FileNotFoundError("未找到评论采集及打标数据CSV，无法重建竞品深度证据。")
    evidence_command = [
        sys.executable,
        str(project_dir / "build_competitor_deep_evidence.py"),
        "--csv",
        str(tagged_files[0]),
        "--output",
        str(output_dir / "competitor_deep_evidence.json"),
    ]
    feishu_csv = output_dir / "feishu_alexa_records.csv"
    if not feishu_csv.exists():
        feishu_csv = output_dir / "feishu_export_feishu_export.csv"
    if feishu_csv.exists():
        evidence_command[4:4] = ["--feishu-csv", str(feishu_csv)]
    subprocess.run(evidence_command, check=True)
    subprocess.run([
        sys.executable,
        str(project_dir / "build_competitor_voc_ledger.py"),
        "--csv", str(tagged_files[0]),
        "--output-dir", str(output_dir),
        "--mode", "priority",
        "--batch-size", "1",
        "--workers", "4",
    ], check=True)
    feishu_inputs = {
        "listing": output_dir / "feishu_listing_records.csv",
        "alexa": output_dir / "feishu_alexa_records.csv",
        "demographics": output_dir / "feishu_product_demographics.csv",
    }
    if all(path.exists() for path in feishu_inputs.values()):
        subprocess.run([
            sys.executable,
            str(project_dir / "build_feishu_report_evidence.py"),
            "--listing", str(feishu_inputs["listing"]),
            "--alexa", str(feishu_inputs["alexa"]),
            "--demographics", str(feishu_inputs["demographics"]),
            "--our-asins", "B0G34NN9JY,B0G34JWG2W,B0G34K91Y3",
            "--output", str(output_dir / "feishu_report_evidence.json"),
        ], check=True)
    final_path = output_dir / "最终报告_盒装尼龙铲型VOC.html"
    backup_path = output_dir / "最终报告_盒装尼龙铲型VOC_简报旧版.html"
    if final_path.exists() and not backup_path.exists():
        shutil.copy2(final_path, backup_path)
    final_path.write_text(render(output_dir, project_dir), encoding="utf-8")

    manifest_path = output_dir / "deliverable_manifest.json"
    if manifest_path.exists():
        manifest = load_json(manifest_path)
        manifest["authoritative_report"] = final_path.name
        manifest["report_structure"] = "19 chapters + separate product development branch"
        evidence_files = manifest.setdefault("evidence", [])
        for name in [
            "competitor_deep_evidence.json", "competitor_voc_ledger.csv",
            "competitor_voc_ledger.json", "competitor_voc_deep_summary.json",
            "supplemental_evidence.json", "feishu_report_evidence.json",
            "amazon_visual_evidence.json",
        ]:
            if name not in evidence_files:
                evidence_files.append(name)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(final_path)


if __name__ == "__main__":
    main()
