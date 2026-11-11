from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "output" / "评论数据库_尼龙铲型接线端子-v3-07.21"
REVIEWS_CSV = SOURCE_DIR / "评论采集及打标数据_评论数据库_尼龙铲型.csv"
LISTINGS_CSV = SOURCE_DIR / "feishu_export_listing.csv"
LEDGER_CSV = SOURCE_DIR / "盒装组套重做_逐评论证据账本.csv"
CANDIDATES_CSV = SOURCE_DIR / "盒装组套重做_高信息评论.csv"
METRICS_JSON = SOURCE_DIR / "盒装组套重做_证据指标.json"
TARGET_EVIDENCE_JSON = SOURCE_DIR / "target_voc_evidence.json"


TARGET_ASINS = {"B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"}


PATTERNS = {
    "gender_pair": re.compile(
        r"male.{0,80}female|female.{0,80}male|both sides|both halves|pairs?|mating|mate[sd]?",
        re.I,
    ),
    "gender_female_demand": re.compile(
        r"female[- ]only|only the female|no females?|missing female|female terminals?.{0,60}used up first|"
        r"female connectors?.{0,60}(?:missing|used up|run out)|doesn.t include male|toss(?:ing)? .*male|"
        r"packed full of male|more female|enough female|bare switches|built[- ]in spade",
        re.I,
    ),
    "gender_equal": re.compile(
        r"equal amounts?|same count|equal numbers?|balance in a product|enough male|enough female|"
        r"male.{0,50}female.{0,50}(?:equal|same)|female.{0,50}male.{0,50}(?:equal|same)",
        re.I,
    ),
    "gender_unequal_problem": re.compile(
        r"male comes with|female comes with|not (?:the )?same count|don.t provide the same count|"
        r"all .* male terminals|missing my female|short .*female|short .*male",
        re.I,
    ),
    "gauge_explicit": re.compile(
        r"\b(?:10|12|14|16|18|20|22|24)\s*(?:-|to\s*)?(?:10|12|14|16|18|20|22)?\s*(?:awg|ga|gauge)\b|"
        r"\bred\b|\bblue\b|\byellow\b|wire size|different sizes|common sizes",
        re.I,
    ),
    "gauge_red_more": re.compile(
        r"more (?:of the )?(?:red|22\s*(?:awg|ga|gauge))|buy more (?:of )?(?:the )?red|"
        r"used 90% of the red|red.{0,50}used up|running low on (?:the )?red",
        re.I,
    ),
    "gauge_blue_more": re.compile(
        r"more (?:of the )?(?:blue|1[46]\s*(?:awg|ga|gauge))|buy more (?:of )?(?:the )?blue|"
        r"blue.{0,50}used up|running low on (?:the )?blue",
        re.I,
    ),
    "gauge_yellow_more": re.compile(
        r"more (?:of the )?(?:yellow|1[02]\s*(?:awg|ga|gauge))|buy more (?:of )?(?:the )?yellow|"
        r"yellow.{0,50}used up|running low on (?:the )?yellow|more larger,? and less smaller|"
        r"don.t have much use for .*smaller",
        re.I,
    ),
    "gauge_smaller_needed": re.compile(
        r"smaller ones|smaller size|smaller wires?|more of the 22|wish there were more of the 22|"
        r"strictly for the 22|too big for the wires?|oversized .*22",
        re.I,
    ),
    "quantity_stock": re.compile(
        r"keep .*on hand|have .*on hand|stock(?:ing)? up|restock|refill|toolbox|tool box|workbench|"
        r"shop|service truck|garage|future projects|good .* to have around|handy .* to have",
        re.I,
    ),
    "quantity_high": re.compile(
        r"go through (?:a lot|a ton|loads?)|use lots|using a load|used a load|large jobs?|"
        r"run(?:ning)? (?:low|out)|already through a good portion|order(?:ing)? more|buying more|"
        r"when i run out|once i run out|third order|multiple projects",
        re.I,
    ),
    "quantity_low": re.compile(
        r"only needed? (?:a few|two|2|four|4)|needed? (?:a few|two|2|four|4)|rarely use|"
        r"one or two projects|occasional diy|light[- ]duty repairs",
        re.I,
    ),
    "assortment_positive": re.compile(
        r"nice assortment|good assortment|great assortment|decent mix|good mix|variety|selection|"
        r"range of (?:wire )?sizes|multiple sizes|different sizes|common sizes|covers? .*awg|"
        r"all .* sizes|right size|whatever project|whatever requirements",
        re.I,
    ),
    "packaging_organized": re.compile(
        r"organized|organisation|organization|storage case|plastic container|compartment(?:alized|s)?|"
        r"separated|easy to (?:find|select|grab)|case keeps|reference chart|label(?:ed|led)|"
        r"printed inside the lid|color[- ]coded",
        re.I,
    ),
    "packaging_permanent_divider": re.compile(
        r"permanent dividers?|fixed dividers?|dividers? .*stay|prevent .*mix|keep .*separated|"
        r"no .*mixed together|assigned compartment",
        re.I,
    ),
    "packaging_failure": re.compile(
        r"(?:case|box|container|hinge|latch|divider).{0,60}(?:broken|crack|missing|crushed|open|fell|fall|flimsy)|"
        r"(?:broken|crack|missing|crushed).{0,60}(?:case|box|container|hinge|latch|divider)|"
        r"mixed (?:up|together)|spilled|dumped out|no compartments|plastic baggies|"
        r"dividers? (?:came|come|coming|lift|stay)|scatter .*connectors",
        re.I,
    ),
    "waste_miscrimp": re.compile(
        r"wasted? (?:many|several|a few|connectors?)|miscrimp|improper(?:ly)? crimp|"
        r"crimp(?:ed|ing)? .*wrong|squeezed .*tubing|didn.t squeeze|went through \d+|"
        r"throw away a handful|multiple failures during the crimp",
        re.I,
    ),
    "waste_product_failure": re.compile(
        r"pull(?:ed|s)? out|slide right off|slid right off|d(?:i|y)slodge|sleeve .*off|"
        r"cover .*off|failed? .*pull test|won.t hold|would not hold|not enough metal|"
        r"deform(?:ed|s|ing)|break|broke|crack|split|too tight|won.t come apart|"
        r"doesn.t come apart|do not come apart|loose|missing|short a",
        re.I,
    ),
    "fixed_tab_scene": re.compile(
        r"switch(?:es)?|relay|capacitor|appliance|furnace|washer|dryer|circuit board|"
        r"male terminal(?:s)? on|bare switches|built[- ]in spade|equipment terminal|"
        r"air conditioning|hvac",
        re.I,
    ),
    "inline_pair_scene": re.compile(
        r"connect (?:the )?ends of two wires|wire[- ]to[- ]wire|inline|in line|"
        r"disconnect things easily|disconnect and reconnect|unplug and plug back in|"
        r"removable|modular wiring|male and female.*together|joined",
        re.I,
    ),
}


MANUAL_OVERRIDES = {
    # Direct depletion evidence, contaminated by repeated-disconnection failures.
    "R34OM7W3CH8MWQ": {
        "gauge_signal": "red_depleted_faster",
        "consumption_contamination": "product_failure_rework",
        "task_mode": "repeated_disconnect",
        "evidence_priority": "P0",
    },
    # Direct red demand, contaminated by novice mis-crimp waste.
    "R1ZXWIE2NOZU2N": {
        "gauge_signal": "red_more_and_smaller_needed",
        "consumption_contamination": "miscrimp_waste",
        "task_mode": "small_wire_automotive_install",
        "evidence_priority": "P0",
    },
    "R2900TSWVDQ9OY": {
        "gauge_signal": "more_22awg",
        "consumption_contamination": "none_stated",
        "evidence_priority": "P0",
    },
    "RP3BVSVAU5BFM": {
        "gauge_signal": "more_large_less_small",
        "consumption_contamination": "none_stated",
        "evidence_priority": "P0",
    },
    "RFZ6C4TGAL68E": {
        "gauge_signal": "yellow_only_project",
        "task_mode": "battery_power_project",
        "evidence_priority": "P0",
    },
    "R34VJLL67H8OUQ": {
        "gender_signal": "female_only_preferred_males_wasted",
        "task_mode": "fixed_tab_service",
        "evidence_priority": "P0",
    },
    "R2HUJT0XTBFU39": {
        "gender_signal": "female_depleted_males_leftover",
        "task_mode": "garage_service",
        "evidence_priority": "P0",
    },
    "R9OSTM1VFQO81": {
        "gender_signal": "female_depleted_first",
        "task_mode": "school_workshop",
        "evidence_priority": "P0",
    },
    "RKAW8DBU2096O": {
        "gender_signal": "equal_female_amounts_valued",
        "evidence_priority": "P0",
    },
    "R1NO22GMI9T32F": {
        "gender_signal": "unequal_gender_counts_rejected",
        "evidence_priority": "P0",
    },
    "R1CXKL2K5Q4AKP": {
        "gender_signal": "female_only_wrong_for_pair_task",
        "task_mode": "paired_connection",
        "evidence_priority": "P0",
    },
    "R21VO7DM4VIH3D": {
        "packaging_signal": "permanent_dividers_and_positive_latch_valued",
        "evidence_priority": "P0",
    },
    "R3XK47K0HT3TT": {
        "packaging_signal": "divider_lift_causes_mixing",
        "evidence_priority": "P0",
    },
    "RY7ZCLX51PLQ0": {
        "packaging_signal": "no_compartments_rejected",
        "evidence_priority": "P0",
    },
    "R7SM30CTGU7G3": {
        "packaging_signal": "advertised_box_but_received_bags",
        "evidence_priority": "P0",
    },
}


def load_box_listing_asins() -> tuple[set[str], dict[str, dict[str, str]]]:
    box_asins: set[str] = set()
    listings: dict[str, dict[str, str]] = {}
    with LISTINGS_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                original = json.loads(row.get("_original_fields") or "{}")
            except json.JSONDecodeError:
                continue
            if "盒装尼龙铲型" not in str(original.get("品类", "")):
                continue
            asin = row["asin"].strip()
            box_asins.add(asin)
            listings[asin] = {
                "title": row.get("review_title", ""),
                "rating": row.get("rating", ""),
                "review_count": str(original.get("评论数", "")),
                "price": str(original.get("售价", "")),
                "product_name": str(original.get("品名", "")),
            }

    # The current Feishu listing snapshot can contain a child ASIN while the
    # review library is attached to a parent or historical variation ASIN.
    # Recover those mappings from the report's competitor ledger, but only
    # retain rows explicitly identified as 盒装尼龙铲型. This intentionally
    # excludes bottle, bag and single-colour references from the strict box set.
    with TARGET_EVIDENCE_JSON.open("r", encoding="utf-8") as handle:
        target_evidence = json.load(handle)
    for competitor in target_evidence.get("competitor_reference", {}).get("top_competitors", []):
        if "盒装尼龙铲型" not in str(competitor.get("product_name", "")):
            continue
        asin = str(competitor.get("asin", "")).strip()
        if not asin:
            continue
        box_asins.add(asin)
        listings.setdefault(
            asin,
            {
                "title": "",
                "rating": str(competitor.get("average_rating", "")),
                "review_count": str(competitor.get("review_count", "")),
                "price": "",
                "product_name": str(competitor.get("product_name", "")),
            },
        )
    return box_asins, listings


def infer_task_mode(flags: dict[str, bool]) -> str:
    if flags["fixed_tab_scene"] and not flags["inline_pair_scene"]:
        return "fixed_tab_service"
    if flags["inline_pair_scene"]:
        return "paired_or_inline_connection"
    if flags["quantity_stock"]:
        return "general_stock"
    return "unclear"


def infer_gender_signal(flags: dict[str, bool]) -> str:
    if flags["gender_female_demand"]:
        return "female_demand"
    if flags["gender_unequal_problem"]:
        return "unequal_count_problem"
    if flags["gender_equal"]:
        return "equal_count_valued"
    if flags["gender_pair"]:
        return "paired_use"
    return "none"


def infer_gauge_signal(flags: dict[str, bool]) -> str:
    signals = []
    if flags["gauge_red_more"]:
        signals.append("red_more")
    if flags["gauge_blue_more"]:
        signals.append("blue_more")
    if flags["gauge_yellow_more"]:
        signals.append("yellow_or_large_more")
    if flags["gauge_smaller_needed"]:
        signals.append("smaller_or_22awg_needed")
    return "+".join(signals) if signals else "none"


def infer_quantity_signal(flags: dict[str, bool]) -> str:
    signals = []
    if flags["quantity_low"]:
        signals.append("low_project_quantity")
    if flags["quantity_stock"]:
        signals.append("stock_on_hand")
    if flags["quantity_high"]:
        signals.append("high_or_repeat_consumption")
    return "+".join(signals) if signals else "none"


def infer_packaging_signal(flags: dict[str, bool]) -> str:
    signals = []
    if flags["packaging_organized"]:
        signals.append("organization_valued")
    if flags["packaging_permanent_divider"]:
        signals.append("fixed_divider_valued")
    if flags["packaging_failure"]:
        signals.append("packaging_failure")
    return "+".join(signals) if signals else "none"


def infer_contamination(flags: dict[str, bool]) -> str:
    signals = []
    if flags["waste_miscrimp"]:
        signals.append("miscrimp_waste")
    if flags["waste_product_failure"]:
        signals.append("product_failure_or_rework")
    if flags["packaging_failure"]:
        signals.append("packaging_shortage_or_mix_risk")
    return "+".join(signals) if signals else "none_stated"


def evidence_priority(flags: dict[str, bool], text: str) -> str:
    direct = (
        flags["gender_female_demand"]
        or flags["gender_equal"]
        or flags["gender_unequal_problem"]
        or flags["gauge_red_more"]
        or flags["gauge_blue_more"]
        or flags["gauge_yellow_more"]
        or flags["gauge_smaller_needed"]
        or flags["quantity_high"]
        or flags["quantity_low"]
        or flags["packaging_failure"]
        or flags["packaging_permanent_divider"]
    )
    if direct:
        return "P0"
    if flags["gender_pair"] or flags["gauge_explicit"] or flags["quantity_stock"]:
        return "P1"
    if flags["assortment_positive"] or flags["packaging_organized"] or len(text) >= 240:
        return "P2"
    return "P3"


def main() -> None:
    box_asins, listings = load_box_listing_asins()
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    with REVIEWS_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        for source in csv.DictReader(handle):
            asin = source.get("ASIN", "").strip()
            if asin not in box_asins:
                continue
            review_id = source.get("亚马逊评论ID", "").strip()
            body = (source.get("评论正文") or "").strip()
            title = (source.get("评论标题") or "").strip()
            combined = f"{title} {body}".strip()
            dedupe_key = (review_id, combined)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            flags = {name: bool(pattern.search(combined)) for name, pattern in PATTERNS.items()}
            row = {
                "review_id": review_id,
                "asin": asin,
                "brand": source.get("品牌", ""),
                "scope": "our_product" if asin in TARGET_ASINS else "competitor_reference",
                "stars": source.get("星级数值", ""),
                "review_date": source.get("评论日期", ""),
                "vine": source.get("Vine评论", ""),
                "verified_purchase": source.get("是否认证购买", ""),
                "title": title,
                "review_text": body,
                "task_mode": infer_task_mode(flags),
                "gender_signal": infer_gender_signal(flags),
                "gauge_signal": infer_gauge_signal(flags),
                "quantity_signal": infer_quantity_signal(flags),
                "packaging_signal": infer_packaging_signal(flags),
                "consumption_contamination": infer_contamination(flags),
                "assortment_positive": "1" if flags["assortment_positive"] else "0",
                "evidence_priority": evidence_priority(flags, combined),
                "listing_title": listings.get(asin, {}).get("title", ""),
                "catalog_review_count": listings.get(asin, {}).get("review_count", ""),
                "catalog_price": listings.get(asin, {}).get("price", ""),
            }
            row.update(MANUAL_OVERRIDES.get(review_id, {}))
            rows.append(row)

    fieldnames = list(rows[0].keys())
    with LEDGER_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    candidates = [row for row in rows if row["evidence_priority"] in {"P0", "P1", "P2"}]
    candidates.sort(
        key=lambda row: (
            {"P0": 0, "P1": 1, "P2": 2, "P3": 3}[row["evidence_priority"]],
            0 if row["scope"] == "our_product" else 1,
            int(row["stars"] or 0),
            row["review_id"],
        )
    )
    with CANDIDATES_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(candidates)

    metrics = {
        "methodology": {
            "box_asin_source": "Feishu listing rows whose category contains 盒装尼龙铲型",
            "dedupe_key": "review_id + review title + review body",
            "frequency_boundary": "Counts describe this review-library sample, not marketplace incidence or demand share.",
            "consumption_model": "observed depletion = successful task use + mis-crimp waste + product-failure rework + packaging shortage/mixing",
        },
        "sample": {
            "box_asins_in_listing": len(box_asins),
            "box_reviews_unique": len(rows),
            "our_product_reviews": sum(row["scope"] == "our_product" for row in rows),
            "competitor_reference_reviews": sum(row["scope"] == "competitor_reference" for row in rows),
            "by_asin": dict(Counter(row["asin"] for row in rows)),
            "by_priority": dict(Counter(row["evidence_priority"] for row in rows)),
        },
        "signals": {
            "gender": dict(Counter(row["gender_signal"] for row in rows)),
            "gauge": dict(Counter(row["gauge_signal"] for row in rows)),
            "quantity": dict(Counter(row["quantity_signal"] for row in rows)),
            "packaging": dict(Counter(row["packaging_signal"] for row in rows)),
            "contamination": dict(Counter(row["consumption_contamination"] for row in rows)),
            "task_mode": dict(Counter(row["task_mode"] for row in rows)),
        },
        "direct_evidence_ids": defaultdict(list),
    }
    for row in rows:
        if row["gender_signal"] != "none":
            metrics["direct_evidence_ids"]["gender"].append(row["review_id"])
        if row["gauge_signal"] != "none":
            metrics["direct_evidence_ids"]["gauge"].append(row["review_id"])
        if row["quantity_signal"] != "none":
            metrics["direct_evidence_ids"]["quantity"].append(row["review_id"])
        if row["packaging_signal"] != "none":
            metrics["direct_evidence_ids"]["packaging"].append(row["review_id"])
    metrics["direct_evidence_ids"] = dict(metrics["direct_evidence_ids"])

    with METRICS_JSON.open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, ensure_ascii=False, indent=2)

    print(
        json.dumps(
            {
                "ledger": str(LEDGER_CSV),
                "candidates": str(CANDIDATES_CSV),
                "metrics": str(METRICS_JSON),
                "unique_box_reviews": len(rows),
                "high_information_reviews": len(candidates),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
