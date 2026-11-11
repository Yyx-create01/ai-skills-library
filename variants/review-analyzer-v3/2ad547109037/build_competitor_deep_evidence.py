"""Build deterministic competitor VOC evidence from the full tagged review corpus."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


OUR_ASINS = {"B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"}

ISSUE_RULES = {
    "crimp_retention": {
        "label": "压接后拉脱或夹持不足",
        "pattern": r"pull(?:ed|s)?\s*out|slid?\s+(?:right\s+)?off\s+(?:the\s+)?wire|won'?t\s+crimp|can(?:not|'t)\s+crimp|failed?\s+(?:the\s+)?pull|crimp.{0,45}(?:loose|fail|hold)|wire.{0,35}(?:loose|pull out)",
        "root_chain": "工具/线规/金属筒窗口不匹配 → 压接未形成稳定夹持 → 导线拉脱或连接失效",
        "response": "建立端子×线规×钳口矩阵，并把轻拉自检写入图片和说明。",
    },
    "thin_soft_metal": {
        "label": "金属过薄、偏软或压接变形",
        "pattern": r"(?:metal|barrel|connector).{0,30}(?:too\s+thin|very\s+thin|thin side|soft|flimsy)|not enough metal|wall thickness|deform(?:ed|s|ation)?|bend(?:s|ing|t)?\s+(?:when|during|while).{0,20}crimp",
        "root_chain": "材料/壁厚/公差不足 → 压接时局部变形或回弹 → 用户无法获得稳定连接",
        "response": "对标壁厚、公差与压接后截面，不在验证前宣称材料等级。",
    },
    "sleeve_retention": {
        "label": "尼龙套管滑动或脱离",
        "pattern": r"(?:nylon|plastic|insulat(?:or|ion)|sleeve|cover|cap).{0,35}(?:slide|slid|come(?:s)? off|came off|pull(?:ed)? off|separat|detach)|pull.{0,30}(?:nylon|plastic|cover|sleeve).{0,12}off",
        "root_chain": "套管与金属端子保持不足或断开动作受力错误 → 套管先脱离 → 端子失去绝缘与维护价值",
        "response": "验证套管保持力和插拔循环，并示范从连接体断开。",
    },
    "mating_fit": {
        "label": "公母插合过紧、过松或难以断开",
        "pattern": r"too\s+tight|too\s+loose|impossible\s+to\s+(?:remove|disconnect)|hard\s+to\s+(?:remove|disconnect|pull apart)|won'?t\s+(?:fit|mate|connect)|doesn'?t\s+(?:fit|mate)|female.{0,30}(?:loose|tension|grip)|poor\s+fit",
        "root_chain": "公母端尺寸/弹片张力不稳定 → 插入力或拔出力偏离 → 松脱、损坏或维护困难",
        "response": "测量插入力、拔出力和循环后的母端夹持力。",
    },
    "gauge_fit": {
        "label": "标称线规与实际装配不匹配",
        "pattern": r"(?:10|12|14|16|18|20|22)\s*(?:awg|ga|gauge).{0,45}(?:won'?t fit|doesn'?t fit|too small|too large|stretch)|wire.{0,30}(?:won'?t fit|doesn'?t fit|too (?:small|large))|gauge.{0,30}(?:wrong|misleading|inaccurate)",
        "root_chain": "标称线规、导体结构与金属筒内径不一致 → 导线无法插入或压接不足 → 项目停工或返工",
        "response": "用实线样品验证支持范围，并披露多股线/绝缘外径边界。",
    },
    "assortment_mix": {
        "label": "规格、颜色或公母配比不适合任务",
        "pattern": r"wish(?:ed)?\s+(?:there were\s+)?more.{0,35}(?:\d+\s*ga|size|gauge|red|blue|yellow|male|female|larger|smaller)|not enough.{0,30}(?:size|gauge|red|blue|yellow|male|female)|too many.{0,30}(?:size|gauge|red|blue|yellow|male|female)|more (?:larger|smaller|red|blue|yellow|male|female)|less (?:larger|smaller|red|blue|yellow)|missing.{0,25}(?:size|male|female)|wrong (?:assortment|mix|ratio)",
        "root_chain": "固定混合比例与具体项目消耗结构不一致 → 某规格提前耗尽、其他规格积压 → 被迫补购整盒",
        "response": "保留混合装价值；单规格/单性别补充装只作为跨来源验证候选，配比与数量待真实消耗数据确认。",
    },
    "waterproof_boundary": {
        "label": "绝缘、防腐与防水边界混淆",
        "pattern": r"not\s+waterproof|isn'?t\s+waterproof|not\s+water\s*resistant|wish.{0,20}heat\s*shrink|no\s+heat\s*shrink|doesn'?t\s+seal|water.{0,25}(?:inside|intrusion|failed)",
        "root_chain": "页面把Marine/尼龙绝缘与密封防水混为一谈 → 用户选错连接器家族 → 潮湿环境可靠性不确定",
        "response": "明确Fully Insulated Nylon不等于Heat-Shrink Waterproof，并提供连接器选择图。",
    },
    "packaging_count": {
        "label": "缺件、混仓或收纳盒问题",
        "pattern": r"missing.{0,25}(?:piece|connector|terminal)|wrong\s+(?:count|quantity)|case.{0,30}(?:broken|crack|flimsy)|box.{0,30}(?:broken|crack)|compartment.{0,30}(?:mix|spill)|mixed\s+up",
        "root_chain": "计数/分仓/运输控制不足 → 买家无法确认库存 → 项目中途缺件或整理成本上升",
        "response": "建立装箱抽检和防串仓结构，图片、Catalog与实物数量一致。",
    },
    "durability_heat": {
        "label": "过热、腐蚀或长期耐久失败",
        "pattern": r"overheat|over\s*heat|melt(?:ed|s|ing)?|burn(?:ed|t|ing)?|corroded|corrosion.{0,25}(?:problem|issue|failure)|oxidized|rust(?:ed|ing)?|fail(?:ed|s|ure)?\s+(?:after|over time)|high\s+vibration.{0,30}(?:fail|loose|bad)",
        "root_chain": "接触电阻、材料或环境适配不足 → 温升/氧化/振动松脱 → 长期连接失效",
        "response": "做温升、导通、腐蚀与振动后的保持测试，不用评论代替额定证明。",
    },
}

POSITIVE_RULES = {
    "assortment": ("多规格常备价值", r"assortment|variety|common sizes|range of sizes|have on hand"),
    "secure_connection": ("压接或插合牢固", r"hold(?:s)? firm|secure connection|tight connection|snug fit|doesn'?t pull out|solid connection"),
    "easy_use": ("操作简单", r"easy to (?:use|crimp|install)|simple to (?:use|install)|crimped? (?:easily|without problems)"),
    "value": ("价格与数量价值", r"good value|great value|value for (?:the )?(?:money|price)|price per connector|worth the price"),
    "organization": ("收纳与识别效率", r"storage case|organized case|color cod(?:e|ed|ing)|easy to identify|compartment"),
    "nylon_visibility": ("尼龙套管可视与耐用感知", r"translucent|see (?:the )?wire|nylon.{0,25}(?:durable|flexible|thick|substantial)"),
}

QNA_RULES = {
    "tool": ("压线钳与工具兼容", r"crimp|tool"),
    "gauge": ("线规与规格选择", r"gauge|size terminal|wire size"),
    "automotive": ("汽车应用", r"automotive|car wiring|in a car"),
    "environment": ("潮湿、户外与防水边界", r"marine|wet|waterproof|weatherproof|outdoor|corrosion"),
    "durability": ("耐久、温度与电气边界", r"durable|long-term|heat|temperature|flame|voltage"),
    "storage": ("收纳盒与装箱", r"storage|case|container|organized"),
    "operation": ("安装、拆卸与复用", r"install|easy to use|locking|removable|reusable"),
    "identification": ("颜色识别", r"color-coded|colour-coded"),
}


def rating_of(row):
    try:
        return float(row.get("星级数值") or row.get("星级") or 0)
    except ValueError:
        return 0.0


def compact(text, limit=620):
    value = re.sub(r"\s+", " ", text or "").strip()
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--feishu-csv")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    with Path(args.csv).open("r", encoding="utf-8-sig", newline="") as handle:
        raw_rows = list(csv.DictReader(handle))

    rows = []
    seen = set()
    for row in raw_rows:
        if row.get("ASIN") in OUR_ASINS:
            continue
        body = (row.get("评论正文") or "").strip()
        review_id = (row.get("亚马逊评论ID") or "").strip()
        key = (review_id, body)
        if not body or key in seen:
            continue
        seen.add(key)
        rows.append(row)

    issue_matches = defaultdict(list)
    positive_matches = defaultdict(list)
    by_asin = defaultdict(list)
    spec_signals = []
    compiled_issues = {key: re.compile(value["pattern"], re.I) for key, value in ISSUE_RULES.items()}
    compiled_positive = {key: re.compile(value[1], re.I) for key, value in POSITIVE_RULES.items()}
    spec_pattern = re.compile(
        r"wish(?:ed)?\s+(?:there were\s+)?more.{0,35}(?:\d+\s*ga|size|gauge|red|blue|yellow|male|female|larger|smaller)|not enough.{0,30}(?:size|gauge|red|blue|yellow|male|female)|"
        r"too many.{0,30}(?:size|gauge|red|blue|yellow|male|female)|"
        r"more (?:larger|smaller|red|blue|yellow|male|female)|"
        r"less (?:larger|smaller|red|blue|yellow)",
        re.I,
    )

    for row in rows:
        rating = rating_of(row)
        text = f"{row.get('评论标题', '')} {row.get('评论正文', '')}"
        by_asin[row.get("ASIN") or "UNKNOWN"].append(row)
        for key, pattern in compiled_issues.items():
            if pattern.search(text):
                issue_matches[key].append(row)
        if rating >= 4:
            for key, pattern in compiled_positive.items():
                if pattern.search(text):
                    positive_matches[key].append(row)
        if spec_pattern.search(text):
            spec_signals.append(row)

    issue_summary = []
    for key, rule in ISSUE_RULES.items():
        matched = issue_matches[key]
        quotes = sorted(matched, key=lambda row: (rating_of(row), -len(row.get("评论正文") or "")))[:4]
        issue_summary.append({
            "issue_id": key,
            "label": rule["label"],
            "count": len(matched),
            "share_pct": round(len(matched) / len(rows) * 100, 1) if rows else 0,
            "root_chain": rule["root_chain"],
            "response": rule["response"],
            "quotes": [{
                "review_id": row.get("亚马逊评论ID"),
                "asin": row.get("ASIN"),
                "brand": row.get("品牌"),
                "rating": rating_of(row),
                "text": compact(row.get("评论正文")),
            } for row in quotes],
        })
    issue_summary.sort(key=lambda item: item["count"], reverse=True)

    positive_summary = []
    for key, (label, _) in POSITIVE_RULES.items():
        matched = positive_matches[key]
        positive_summary.append({
            "driver_id": key,
            "label": label,
            "count": len(matched),
            "share_pct": round(len(matched) / len(rows) * 100, 1) if rows else 0,
        })
    positive_summary.sort(key=lambda item: item["count"], reverse=True)

    competitor_matrix = []
    for asin, asin_rows in by_asin.items():
        ratings = [rating_of(row) for row in asin_rows if rating_of(row)]
        issue_counts = Counter()
        for key, matched in issue_matches.items():
            match_ids = {(row.get("亚马逊评论ID"), row.get("评论正文")) for row in matched}
            issue_counts[key] = sum((row.get("亚马逊评论ID"), row.get("评论正文")) in match_ids for row in asin_rows)
        top_issues = [
            {"issue_id": key, "label": ISSUE_RULES[key]["label"], "count": count}
            for key, count in issue_counts.most_common(3) if count
        ]
        competitor_matrix.append({
            "asin": asin,
            "brand": Counter(row.get("品牌") or "未知" for row in asin_rows).most_common(1)[0][0],
            "product_name": Counter(row.get("品名") or "" for row in asin_rows).most_common(1)[0][0],
            "review_count": len(asin_rows),
            "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else 0,
            "low_star_count": sum(value <= 2 for value in ratings),
            "low_star_share_pct": round(sum(value <= 2 for value in ratings) / len(ratings) * 100, 1) if ratings else 0,
            "task_incomplete_count": sum(row.get("任务_任务完成度") in {"未满足", "部分满足"} for row in asin_rows),
            "top_issues": top_issues,
        })
    competitor_matrix.sort(key=lambda item: item["review_count"], reverse=True)

    spec_quotes = sorted(spec_signals, key=lambda row: (rating_of(row), -len(row.get("评论正文") or "")))[:12]
    qna_summary = []
    if args.feishu_csv:
        with Path(args.feishu_csv).open("r", encoding="utf-8-sig", newline="") as handle:
            feishu_rows = list(csv.DictReader(handle))
        qna_matches = defaultdict(list)
        competitor_asins = set(by_asin)
        for row in feishu_rows:
            if row.get("asin") not in competitor_asins:
                continue
            try:
                fields = json.loads(row.get("_original_fields") or "{}")
            except json.JSONDecodeError:
                continue
            for key, question in fields.items():
                if not key.startswith("问题") or not isinstance(question, str):
                    continue
                for theme_id, (label, pattern) in QNA_RULES.items():
                    if re.search(pattern, question, re.I):
                        qna_matches[theme_id].append({"asin": row.get("asin"), "question": question})
        for theme_id, (label, _) in QNA_RULES.items():
            matches = qna_matches[theme_id]
            qna_summary.append({
                "theme_id": theme_id,
                "label": label,
                "question_count": len(matches),
                "asin_count": len({item["asin"] for item in matches}),
                "examples": list(dict.fromkeys(item["question"] for item in matches))[:4],
            })
        qna_summary.sort(key=lambda item: item["question_count"], reverse=True)

    output = {
        "methodology": {
            "source_rows": len(raw_rows),
            "competitor_reviews_after_parent_dedupe": len(rows),
            "counting": "Each review can match multiple behavior-based issue families.",
            "boundary": "Competitor frequencies describe category risk and cannot be attributed to the target product.",
        },
        "issue_summary": issue_summary,
        "positive_summary": positive_summary,
        "competitor_matrix": competitor_matrix,
        "qna_summary": qna_summary,
        "spec_mix_signals": [{
            "review_id": row.get("亚马逊评论ID"),
            "asin": row.get("ASIN"),
            "brand": row.get("品牌"),
            "rating": rating_of(row),
            "text": compact(row.get("评论正文")),
        } for row in spec_quotes],
    }
    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
