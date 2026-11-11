import argparse
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from build_heat_shrink_listing_copy import normalized_keyword, validate_highlights_alignment


CATEGORY_MAP = {
    "瓶装叉型热缩": "瓶装叉型热缩",
    "瓶装圆形热缩": "瓶装圆形热缩",
    "瓶装铲型热缩": "瓶装铲型热缩",
    "瓶装肩背式": "瓶装铲型热缩",
    "盒装叉型热缩": "盒装叉型热缩",
    "盒装圆形热缩": "盒装圆形热缩",
    "盒装圆形热缩-蓝黄": "盒装圆形热缩",
    "盒装子弹头": "盒装子弹头热缩",
    "盒装子弹头-蓝黄": "盒装子弹头热缩",
    "盒装混装热缩": "盒装热缩",
    "盒装混装热缩-蓝黄": "盒装热缩",
    "盒装铲型热缩": "盒装铲型热缩",
    "盒装铲型热缩-蓝黄": "盒装铲型热缩",
    "盒装肩背式": "盒装铲型热缩",
    "袋装叉型热缩": "袋装叉型热缩",
    "袋装圆形热缩": "袋装圆形热缩",
    "袋装铲型热缩": "袋装铲型热缩",
    "袋装子弹头": "瓶装子弹头热缩",
}


FEATURES = {
    "reinforced_case": {
        "phrase": "Reinforced Storage Case",
        "rank": 124,
        "pattern": r"加固(?:式)?(?:蓝黄)?工具箱|reinforced (?:storage |tool )?case|impact[- ]resistant case",
        "voc_codes": {"V5", "V6", "V7"},
        "status": "package_structure_differentiator",
    },
    "removable_bins": {
        "phrase": "Removable Storage Bins",
        "rank": 120,
        "pattern": r"removable (?:storage )?(?:bins?|compartments?)|可拆卸料盒|可拆卸分格|可拆取规格盒",
        "voc_codes": {"V5", "V6", "V7"},
        "status": "configuration_differentiator",
    },
    "tight_fitting_lid": {
        "phrase": "Tight-Fitting Compartment Lid",
        "rank": 118,
        "pattern": r"防串格|不易串格|盒盖与分格贴合紧密|摇晃或倒置|tight[- ]fitting (?:compartment )?lid|parts stay.*compartment",
        "voc_codes": {"V5", "V6", "V7"},
        "status": "organization_structure_differentiator",
    },
    "solder_seal_included": {
        "phrase": "Solder Seal Connectors Included",
        "rank": 116,
        "pattern": r"solder seal wire connectors?|焊锡",
        "voc_codes": {"V5", "V7"},
        "status": "configuration_differentiator",
    },
    "three_way": {
        "phrase": "3-Way Tap Connections",
        "rank": 114,
        "pattern": r"splits? and connects? 3 ways|easily split and connect 3 ways|三向分线|3[- ]?way",
        "voc_codes": {"V4", "V7"},
        "status": "product_function_differentiator",
    },
    "built_in_separator": {
        "phrase": "Built-In Wire Separator",
        "rank": 112,
        "pattern": r"built[ -]?in separator|导线分隔",
        "voc_codes": {"V2", "V3", "V7"},
        "status": "product_structure_advantage",
    },
    "bullet_included": {
        "phrase": "Bullet Connectors Included",
        "rank": 109,
        "pattern": r"bullet connectors?",
        "voc_codes": {"V4", "V5", "V7"},
        "status": "configuration_differentiator",
    },
    "reusable_case": {
        "phrase": "Reusable Storage Case",
        "rank": 106,
        "pattern": r"reuse|reusable|refillable|可补充并重复使用|补充复用",
        "voc_codes": {"V5", "V6"},
        "status": "configuration_advantage",
    },
    "exact_barrel_thickness": {
        "phrase": "",
        "rank": 103,
        "pattern": r"copper thickness|铜管/结构厚度标注|thickness.*copper",
        "voc_codes": {"V2", "V8"},
        "status": "objective_comparison_detail",
    },
    "size_marking": {
        "phrase": "Size Markings on Each Sleeve",
        "rank": 98,
        "pattern": r"printed with a size marking|size marking on each|each .* printed|套管.*规格标识",
        "voc_codes": {"V3", "V5", "V6"},
        "status": "selection_advantage",
    },
    "puncture_resistant_tubing": {
        "phrase": "Puncture-Resistant Tubing",
        "rank": 92,
        "pattern": r"puncture[- ]resistant|耐穿刺|不易刺穿|mechanical damage",
        "voc_codes": {"V2", "V8"},
        "status": "durability_feature",
    },
    "dual_wall_tubing": {
        "phrase": "Dual-Wall Adhesive-Lined Tubing",
        "rank": 84,
        "pattern": r"dual[- ]wall|双壁结构|双层结构",
        "voc_codes": {"V1", "V2"},
        "status": "construction_feature",
    },
    "translucent_tubing": {
        "phrase": "Translucent Tubing",
        "rank": 94,
        "pattern": r"translucent|visual inspection|see if the crimp|turned clear|透明.*检查",
        "voc_codes": {"V1", "V2", "V3"},
        "status": "low_competitor_coverage_feature",
    },
    "brazed_seam": {
        "phrase": "Brazed-Seam Barrels",
        "rank": 90,
        "pattern": r"brazed[- ]?seam|钎焊闭合接缝",
        "voc_codes": {"V2", "V8"},
        "status": "competitor_listing_gap_candidate",
    },
    "ip67": {
        "phrase": "IP67 Rated",
        "rank": 82,
        "pattern": r"ip\s*67",
        "voc_codes": {"V1"},
        "status": "specific_rating_vs_generic_waterproof_claim",
    },
    "certifications": {
        "phrase": "",
        "rank": 76,
        "pattern": r"\bul\b|\bce\b|\brohs\b|\bsgs\b|iso 9001",
        "voc_codes": set(),
        "status": "comparison_relevant_trust_detail",
    },
}


COMMON_THEME_PATTERNS = {
    "Waterproof / Weather Seal": r"防水密封|waterproof|watertight|weather",
    "Marine / Automotive Use": r"船舶/汽车多场景|marine|automotive",
    "Color / Size Identification": r"规格覆盖/颜色识别|color[- ]coded",
    "Three-Step Installation": r"无需焊接/三步安装|crimp.*heat|three[- ]step",
    "3:1 Adhesive-Lined Tubing": r"3:1热缩与胶衬|3\s*:\s*1|adhesive",
    "Tinned Copper": r"镀锡铜/抗腐蚀|tinned copper",
}


SEMANTIC_CONFLICTS = {
    "translucent_tubing": {"Easy Visual Inspection"},
    "removable_bins": {"Easy Storage and Organization"},
    "reusable_case": {"Easy Storage and Organization"},
    "reinforced_case": {"Easy Storage and Organization"},
    "tight_fitting_lid": {"Easy Storage and Organization"},
}


def clean(value):
    return " ".join(str(value or "").split())


def sheet_records(path, sheet_name):
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook[sheet_name]
    headers = [clean(value) for value in next(sheet.iter_rows(values_only=True))]
    return [
        {headers[index]: row[index] for index in range(len(headers))}
        for row in sheet.iter_rows(min_row=2, values_only=True)
    ]


def load_seller_sprite_traffic(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    traffic = defaultdict(dict)
    for asin, result in payload.get("results", {}).items():
        data = result.get("data") or {}
        for index, item in enumerate(data.get("items") or [], 1):
            term = normalized_keyword(clean(item.get("keyword")))
            aba_rank = item.get("searchesRank")
            traffic_percentage = item.get("trafficPercentage")
            if (
                not term
                or not isinstance(aba_rank, (int, float))
                or aba_rank <= 0
                or not isinstance(traffic_percentage, (int, float))
                or traffic_percentage <= 0
            ):
                continue
            traffic[clean(asin)][term] = {
                "keyword": clean(item.get("keyword")),
                "aba_rank": int(aba_rank),
                "seller_sprite_rank": index,
                "traffic_percentage": traffic_percentage,
                "traffic_keyword_type": item.get("trafficKeywordType"),
            }
    return traffic


def build_parent_family_traffic_core(listings, seller_sprite_traffic, limit=5):
    allowed_terms = defaultdict(set)
    for item in listings:
        key = (item["父ASIN"], item["facts"].get("family"))
        for keyword in item.get("keyword_analysis", {}).get("terms", []):
            if keyword.get("eligibility") == "eligible_exact":
                allowed_terms[key].add(normalized_keyword(clean(keyword.get("term"))))

    aggregated = defaultdict(dict)
    for item in listings:
        key = (item["父ASIN"], item["facts"].get("family"))
        for term, evidence in seller_sprite_traffic.get(item["ASIN"], {}).items():
            if term not in allowed_terms.get(key, set()):
                continue
            if re.search(r"\b(?:red|blue|yellow|pink|male|female|awg|gauge|ga)\b|#\s*\d+|\b\d+\s*(?:pcs?|pieces?)\b", term, re.I):
                continue
            record = aggregated[key].setdefault(term, {
                "keyword": evidence["keyword"],
                "source_asins": set(),
                "aba_rank": evidence["aba_rank"],
                "best_seller_sprite_rank": evidence["seller_sprite_rank"],
                "total_traffic_percentage": 0.0,
                "traffic_keyword_types": set(),
            })
            record["source_asins"].add(item["ASIN"])
            record["aba_rank"] = min(record["aba_rank"], evidence["aba_rank"])
            record["best_seller_sprite_rank"] = min(record["best_seller_sprite_rank"], evidence["seller_sprite_rank"])
            record["total_traffic_percentage"] += float(evidence["traffic_percentage"])
            if evidence.get("traffic_keyword_type"):
                record["traffic_keyword_types"].add(evidence["traffic_keyword_type"])

    core = defaultdict(dict)
    for key, terms in aggregated.items():
        ranked = sorted(terms.items(), key=lambda pair: (
            -len(pair[1]["source_asins"]),
            -pair[1]["total_traffic_percentage"],
            pair[1]["best_seller_sprite_rank"],
            pair[1]["aba_rank"],
            pair[0],
        ))[:limit]
        for core_rank, (term, evidence) in enumerate(ranked, 1):
            core[key][term] = {
                **evidence,
                "source_asins": sorted(evidence["source_asins"]),
                "traffic_keyword_types": sorted(evidence["traffic_keyword_types"]),
                "parent_core_rank": core_rank,
            }
    return core


def traffic_term_matches_family(term, family):
    specific_tokens = {
        "ring": {"ring"},
        "fork": {"fork"},
        "spade": {"spade"},
        "bullet": {"bullet"},
        "butt": {"butt"},
        "piggyback": {"piggyback"},
        "non_insulated": {"non insulated", "non-insulated", "bare"},
    }
    lowered = term.casefold()
    mentioned = {
        name
        for name, tokens in specific_tokens.items()
        if any(token in lowered for token in tokens)
    }
    if not mentioned or family == "mixed":
        return True
    if family == "piggyback" and mentioned <= {"piggyback", "spade"}:
        return True
    return mentioned == {family}


def lines(value):
    return [clean(item).rstrip("；") for item in str(value or "").splitlines() if clean(item)]


def own_text(row):
    fields = [
        "通用卖点基准",
        "Listing实际卖点", "Listing证据原文", "副图实际卖点", "副图OCR证据",
        "A+实际卖点", "A+证据原文", "ASIN新增/强化卖点", "三端共同强化卖点", "建议主打定位",
    ]
    return "\n".join(clean(row.get(field)) for field in fields if clean(row.get(field)))


def source_for(row, pattern):
    fields = ["Listing证据原文", "副图OCR证据", "A+证据原文", "Listing实际卖点", "副图实际卖点", "A+实际卖点", "通用卖点基准"]
    for field in fields:
        value = str(row.get(field) or "")
        if re.search(pattern, value, re.I):
            for line in value.splitlines():
                if re.search(pattern, line, re.I):
                    return clean(line)
            return clean(value)[:1200]
    return ""


def thickness_candidate(row):
    value = str(row.get("Listing实际卖点") or "")
    match = re.search(r"铜管/结构厚度标注：([^；\n]+)", value)
    if not match:
        return None
    values = re.findall(r"(?:0\.5|0\.7|0\.8|1(?:\.0)?)\s*mm", match.group(1), re.I)
    normalized = []
    for item in values:
        item = item.replace(" ", "")
        if item.casefold() == "1mm":
            item = "1.0mm"
        if item not in normalized:
            normalized.append(item)
    if len(normalized) != 1:
        return None
    display = normalized[0].replace("mm", " mm")
    return f"{display} Copper Barrel", clean(match.group(0))


def certification_phrase(facts):
    certifications = facts.get("confirmed_compliance") or []
    order = [item for item in ["UL", "RoHS", "CE", "SGS", "ISO 9001"] if item in certifications]
    if not order:
        return ""
    return " / ".join(order)


def competitor_text(row):
    return " ".join(clean(row.get(field)) for field in ["标题核心卖点", "Listing卖点总结", "Listing原始五点", "差异化卖点"])


def competitor_stats(category, pattern, competitor_by_category):
    rows = competitor_by_category.get(category, [])
    hits = [row for row in rows if re.search(pattern, competitor_text(row), re.I)]
    coverage = round(len(hits) / len(rows) * 100, 1) if rows else None
    return {
        "category": category or "无同品类映射",
        "pool": len(rows),
        "hits": len(hits),
        "coverage_pct": coverage,
        "examples": [f"{clean(row.get('ASIN'))} {clean(row.get('品牌'))}".strip() for row in hits[:4]],
    }


def title_overlap(title, phrase):
    phrase_norm = normalized_keyword(phrase)
    title_norm = normalized_keyword(title)
    return bool(phrase_norm and phrase_norm in title_norm)


def feature_candidates(item, own_row, voc_row, competitor_by_category):
    facts = item["facts"]
    category = item["品类"]
    comp_category = CATEGORY_MAP.get(category, "")
    voc_codes = set(re.findall(r"\bV\d+\b", clean(voc_row.get("VOC分类"))))
    text = own_text(own_row)
    candidates = []

    for feature_id, definition in FEATURES.items():
        phrase = definition["phrase"]
        source_text = ""
        present = False

        if feature_id == "exact_barrel_thickness":
            thickness = thickness_candidate(own_row)
            if thickness:
                phrase, source_text = thickness
                present = True
        elif feature_id == "certifications":
            phrase = certification_phrase(facts)
            if phrase:
                source_text = "；".join(facts.get("confirmed_compliance") or [])
                present = True
        elif feature_id == "bullet_included":
            present = facts.get("family") == "mixed" and "Bullet" in set(facts.get("styles") or [])
            if present:
                source_text = source_for(own_row, r"bullet connectors?") or "Confirmed mixed-kit BOM includes Bullet connectors"
        elif feature_id == "solder_seal_included":
            present = facts.get("family") == "mixed" and "Solder Seal" in set(facts.get("styles") or [])
            if present:
                source_text = source_for(own_row, definition["pattern"]) or "Confirmed mixed-kit BOM includes Solder Seal connectors"
        elif feature_id in {"size_marking", "puncture_resistant_tubing", "dual_wall_tubing"} and facts.get("package") == "Refill Pack":
            present = True
            source_text = {
                "size_marking": "产品方确认：袋装热缩端子管身印有规格标识，便于快速识别和选用",
                "puncture_resistant_tubing": "产品方确认：袋装热缩端子采用加厚耐磨耐穿刺套管",
                "dual_wall_tubing": "产品方确认：袋装热缩端子采用外层绝缘与内层热熔胶的双壁结构",
            }[feature_id]
        else:
            present = bool(re.search(definition["pattern"], text, re.I))
            if present:
                source_text = source_for(own_row, definition["pattern"])

        if not present or not phrase or title_overlap(item["title"], phrase):
            continue

        comp = competitor_stats(comp_category, definition["pattern"], competitor_by_category)
        voc_match = bool(voc_codes & definition["voc_codes"]) if definition["voc_codes"] else False
        differentiation_eligible = comp["pool"] > 0 and comp["coverage_pct"] <= 25
        differentiation_strength = (
            "supported_category_sample"
            if differentiation_eligible and comp["pool"] >= 3
            else "limited_category_sample"
            if differentiation_eligible
            else "not_low_coverage_or_unmapped"
        )
        score = definition["rank"] + (12 if voc_match else 0)
        if comp["pool"] >= 3:
            if comp["hits"] == 0:
                score += 15
            elif comp["coverage_pct"] <= 25:
                score += 8
            elif comp["coverage_pct"] >= 60:
                score -= 18
        elif comp["pool"] == 0:
            score -= 5

        candidates.append({
            "feature_id": feature_id,
            "phrase": phrase,
            "type": "three_table_differentiator",
            "phrase_class": "differentiated_selling_point",
            "status": f"{definition['status']}|{differentiation_strength}" if differentiation_eligible else definition["status"],
            "phrase_source": "own US listing, secondary image, A+ or confirmed product fact",
            "source_text": source_text or clean(own_row.get("Listing实际卖点")),
            "normalization_type": "source fact normalized to standard US product phrase",
            "us_expression_status": "source_anchored_us_product_phrase",
            "evidence_refs": [f"own_matrix:{item['ASIN']}", f"voc_parent:{item['父ASIN']}|{item['品类']}", f"competitor_category:{comp_category or 'unmapped'}"],
            "differentiation_basis": f"本品实际来源确认；VOC匹配={voc_match}；竞品Listing {comp['hits']}/{comp['pool']} ({comp['coverage_pct'] if comp['coverage_pct'] is not None else 'NA'}%)",
            "score": score,
            "voc_match": voc_match,
            "differentiation_eligible": differentiation_eligible,
            "differentiation_strength": differentiation_strength,
            "voc_codes": sorted(voc_codes & definition["voc_codes"]),
            "competitor": comp,
        })

    candidates.sort(key=lambda entry: (-entry["score"], entry["phrase"]))
    return candidates


def common_feature_candidates(item, own_row):
    text = own_text(own_row)
    candidates = []
    definitions = [
        (r"3\s*:\s*1|明确标注3:1热缩比", "3:1 Shrink Ratio", "confirmed_common_product_feature"),
        (r"adhesive|hot melt|热熔胶|带胶内衬", "Adhesive-Lined Tubing", "confirmed_common_product_feature"),
        (r"tinned (?:red )?copper|镀锡红铜|镀锡铜", "Tinned Copper Contacts", "confirmed_common_product_feature"),
    ]
    for pattern, phrase, status in definitions:
        if re.search(pattern, text, re.I) and not title_overlap(item["title"], phrase):
            candidates.append({
                "phrase": phrase,
                "type": "key_product_feature",
                "phrase_class": "key_product_feature",
                "status": status,
                "phrase_source": "own US listing, secondary image or A+",
                "source_text": source_for(own_row, pattern),
                "normalization_type": "standard US technical noun phrase",
                "us_expression_status": "source_anchored_us_product_phrase",
                "evidence_refs": [f"own_matrix:{item['ASIN']}"],
                "differentiation_basis": "竞品高频共性，仅作为关键特性补位",
            })
    return candidates


def traffic_term_candidates(item, competitor_brands, parent_family_traffic_core):
    title_norm = normalized_keyword(item["title"])
    title_tokens = set(title_norm.split())
    candidates = []
    parent_key = (item["父ASIN"], item["facts"].get("family"))
    for term_norm, seller_evidence in parent_family_traffic_core.get(parent_key, {}).items():
        term = clean(seller_evidence.get("keyword"))
        if not term or not traffic_term_matches_family(term, item["facts"].get("family")):
            continue
        aba_rank = seller_evidence.get("aba_rank")
        term_tokens = set(term_norm.split())
        words = re.findall(r"[A-Za-z0-9#]+(?:-[A-Za-z0-9]+)?", term)
        if not aba_rank or not term_norm or term_norm in title_norm or not (term_tokens - title_tokens):
            continue
        if len(words) < 2 or len(words) > 6:
            continue
        if re.search(r"haisstronica|99\.9|better|best|heavy duty|\bkits?\b|assortment|\byello\b", term, re.I):
            continue
        compact_term = re.sub(r"[^a-z0-9]", "", term.casefold())
        if "wiref" in compact_term or any(
            len(brand_key) >= 5 and brand_key in compact_term
            for brand_key in competitor_brands
        ):
            continue
        phrase_words = [word.capitalize() for word in term.split()]
        for index in range(1, len(phrase_words)):
            if phrase_words[index].casefold() in {"and", "for", "in", "of", "to", "with"}:
                phrase_words[index] = phrase_words[index].casefold()
        phrase = " ".join(phrase_words)
        phrase = re.sub(r"\bQuick Disconnects\b", "Quick-Disconnects", phrase, flags=re.I)
        phrase = re.sub(r"\bQuick Disconnect\b", "Quick-Disconnect", phrase, flags=re.I)
        candidates.append({
            "phrase": phrase,
            "type": "keyword_tail",
            "phrase_class": "traffic_term",
            "status": "parent_family_seller_sprite_core_keyword",
            "phrase_source": "parent-family SellerSprite core traffic keyword",
            "source_text": term,
            "normalization_type": "capitalization and standard hyphenation only",
            "us_expression_status": "real_us_search_query_frontend_readable",
            "evidence_refs": [
                f"keyword:{term}",
                "source:parent_family_seller_sprite_pool",
                f"source_asins:{','.join(seller_evidence.get('source_asins', []))}",
                f"target_asin:{item['ASIN']}",
            ],
            "keyword_rank": seller_evidence.get("parent_core_rank") or 999,
            "keyword_score": seller_evidence.get("total_traffic_percentage") or 0,
            "aba_rank": int(aba_rank),
            "aba_source": "SellerSprite ASIN traffic keyword searchesRank",
            "seller_sprite_rank": seller_evidence.get("parent_core_rank"),
            "traffic_percentage": seller_evidence.get("total_traffic_percentage"),
            "seller_sprite_source_asin": ", ".join(seller_evidence.get("source_asins", [])),
            "parent_source_asin_count": len(seller_evidence.get("source_asins", [])),
            "selection_score": float(seller_evidence.get("total_traffic_percentage") or 0),
        })
    candidates.sort(key=lambda entry: (
        entry["seller_sprite_rank"] or 999,
        entry["aba_rank"],
        -entry["selection_score"],
        entry["keyword_rank"],
        entry["phrase"],
    ))
    return candidates


def select_highlights(item, own_row, voc_row, competitor_by_category, competitor_brands, parent_family_traffic_core):
    candidates = feature_candidates(item, own_row, voc_row, competitor_by_category)
    differentiators = [entry for entry in candidates if entry["differentiation_eligible"]]
    supporting_facts = [entry for entry in candidates if not entry["differentiation_eligible"]]
    old_evidence = item.get("highlight_evidence", [])
    scenarios = [entry for entry in old_evidence if entry.get("phrase_class") == "specific_scenario"]
    values = [entry for entry in old_evidence if entry.get("phrase_class") == "value_benefit"]
    old_features = [entry for entry in old_evidence if entry.get("phrase_class") == "key_product_feature"]
    traffic = traffic_term_candidates(item, competitor_brands, parent_family_traffic_core)
    common = common_feature_candidates(item, own_row)

    if item["facts"].get("package") == "Refill Pack":
        shared = [
            {
                "phrase": "Crimp-and-Seal Design",
                "feature_id": "bag_crimp_and_seal",
                "type": "key_product_feature",
                "phrase_class": "key_product_feature",
                "status": "parent_shared_voc_priority",
                "phrase_source": "US review task language and verified product construction",
                "source_text": "VOC集中关注压接后拉脱、胶层连续性和潮湿环境密封；产品采用压接与带胶热缩结构",
                "normalization_type": "VOC task and verified construction compressed into a standard US product phrase",
                "us_expression_status": "attested_us_market_expression",
                "evidence_refs": [f"voc_parent:{item['父ASIN']}", "product_owner:bag_shared_fact"],
            },
            {
                "phrase": "Boat and Vehicle Rewiring",
                "type": "specific_scene",
                "phrase_class": "specific_scenario",
                "status": "parent_shared_voc_scene",
                "phrase_source": "US review task language",
                "source_text": clean(voc_row.get("Top场景")) or "boat and vehicle wiring repairs",
                "normalization_type": "VOC scenes normalized to a concise US task phrase",
                "us_expression_status": "attested_us_market_task_phrase",
                "evidence_refs": [f"voc_parent:{item['父ASIN']}"],
            },
            {
                "phrase": "3:1 Adhesive-Lined Heat Shrink",
                "type": "key_product_feature",
                "phrase_class": "key_product_feature",
                "status": "parent_shared_verified_feature",
                "phrase_source": "product owner-confirmed US listing fact",
                "source_text": "袋装热缩端子采用3:1带胶热缩层",
                "normalization_type": "standard US technical product phrase",
                "us_expression_status": "attested_us_market_expression",
                "evidence_refs": [f"parent:{item['父ASIN']}", "product_owner:bag_shared_fact"],
            },
            {
                "phrase": "Printed Size Markings",
                "feature_id": "bag_printed_size_markings",
                "type": "key_product_feature",
                "phrase_class": "key_product_feature",
                "status": "parent_shared_selection_advantage",
                "phrase_source": "product owner-confirmed US listing summary",
                "source_text": "袋装热缩端子管身印有尺寸或规格标识，便于快速识别和选用",
                "normalization_type": "standard US product noun phrase",
                "us_expression_status": "standard_us_product_expression",
                "evidence_refs": [f"parent:{item['父ASIN']}", "product_owner:bag_shared_fact"],
            },
        ]
        if traffic:
            proposed = ", ".join([*(entry["phrase"] for entry in shared), traffic[0]["phrase"]])
            if len(proposed) <= 125:
                shared.append(traffic[0])
        phrases = [entry["phrase"] for entry in shared]
        validation = validate_highlights_alignment(item["title"], phrases, shared)
        return phrases, shared, candidates, validation

    selected = []

    def as_supporting_fact(entry):
        entry = dict(entry)
        if entry.get("phrase_class") == "differentiated_selling_point" and not entry.get("differentiation_eligible"):
            entry["type"] = "key_product_feature"
            entry["phrase_class"] = "key_product_feature"
            entry["differentiation_basis"] = f"{entry.get('differentiation_basis', '')}；本品事实已确认，作为决策增量卖点补充".lstrip("；")
        return entry

    def add(entry, max_chars=125):
        if not entry or entry["phrase"] in {item["phrase"] for item in selected}:
            return False
        selected_feature_ids = {item.get("feature_id") for item in selected}
        for feature_id in selected_feature_ids:
            if entry["phrase"] in SEMANTIC_CONFLICTS.get(feature_id, set()):
                return False
        proposed = ", ".join([*(item["phrase"] for item in selected), entry["phrase"]])
        if len(proposed) > max_chars or title_overlap(item["title"], entry["phrase"]):
            return False
        selected.append(entry)
        return True

    if differentiators:
        add(differentiators[0])
    else:
        primary_facts = [*supporting_facts, *common, *old_features]
        if primary_facts:
            add(as_supporting_fact(primary_facts[0]))
    if len(differentiators) > 1:
        mobile_preview = [*selected, differentiators[1], *(scenarios[:1])]
        if len(", ".join(entry["phrase"] for entry in mobile_preview)) <= 75:
            add(differentiators[1], max_chars=75)
    for scenario in scenarios[:1]:
        add(scenario)
    for value in values[:1]:
        add(value)
    supplemental = [*supporting_facts, *common, *old_features]
    traffic_entry = traffic[0] if traffic else None
    supplemental_limit = 95
    supplemental_added = 0
    for candidate in supplemental:
        candidate = as_supporting_fact(candidate)
        if add(candidate, max_chars=supplemental_limit):
            supplemental_added += 1
            if supplemental_added >= 2:
                break
    if traffic_entry:
        add(traffic_entry)
    if len(selected) < 2:
        for scenario in scenarios[1:]:
            if add(scenario) and len(selected) >= 2:
                break

    if not selected:
        raise ValueError(f"Unable to build an evidence-backed Highlight for {item['ASIN']}")
    phrases = [entry["phrase"] for entry in selected]
    validation = validate_highlights_alignment(item["title"], phrases, selected)
    return phrases, selected, candidates, validation


def render_html(records, path):
    counts = Counter(record["lead_phrase"] or "无差异卖点" for record in records)
    parts = [
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><title>热缩接线端子 Highlights 三表融合优化</title>",
        "<style>body{font-family:Arial,'Microsoft YaHei',sans-serif;margin:32px;color:#182026;line-height:1.55}"
        "table{border-collapse:collapse;width:100%;margin:16px 0 28px}th,td{border:1px solid #c8d4d9;padding:8px;vertical-align:top}"
        "th{background:#155e75;color:white}.note{background:#fff7dd;border-left:4px solid #d89b24;padding:12px}</style></head><body>",
        "<h1>热缩接线端子 Highlights 三表融合优化</h1>",
        "<div class='note'>产品事实由自有Listing、副图、A+或规格资料确认；VOC用于判断买家相关性、利益表达和排序，不作为事实准入门槛。差异卖点再结合65个竞品Listing的同品类覆盖判断。前75字符优先承载核心差异与高价值信息，全文不超过125字符。</div>",
        f"<p>ASIN：{len(records)}；规则通过：{sum(record['passed'] for record in records)}；首位卖点种类：{len(counts)}</p>",
        "<table><tr><th>父ASIN</th><th>ASIN</th><th>品类</th><th>Title</th><th>优化Highlights</th><th>首位差异卖点</th><th>证据判断</th></tr>",
    ]
    for record in records:
        parts.append(
            f"<tr><td>{record['parent_asin']}</td><td>{record['asin']}</td><td>{html.escape(record['category'])}</td>"
            f"<td>{html.escape(record['title'])}</td><td>{html.escape(record['highlights'])}</td>"
            f"<td>{html.escape(record['lead_phrase'])}</td><td>{html.escape(record['lead_basis'])}</td></tr>"
        )
    parts.append("</table></body></html>")
    path.write_text("".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voc-workbook", required=True)
    parser.add_argument("--competitor-workbook", required=True)
    parser.add_argument("--own-workbook", required=True)
    parser.add_argument("--seller-sprite-json", required=True)
    parser.add_argument("--base-workbook", required=True)
    parser.add_argument("--base-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--workbook-name", default="热缩接线端子_Listing文案总表_Highlights三表融合版.xlsx")
    args = parser.parse_args()

    voc_rows = sheet_records(args.voc_workbook, "22个父体汇总")
    voc_map = {(clean(row.get("父ASIN")), clean(row.get("品类"))): row for row in voc_rows}
    competitor_rows = sheet_records(args.competitor_workbook, "竞品卖点表")
    competitor_by_category = defaultdict(list)
    for row in competitor_rows:
        competitor_by_category[clean(row.get("品类"))].append(row)
    competitor_brands = {
        re.sub(r"[^a-z0-9]", "", clean(row.get("品牌")).casefold())
        for row in competitor_rows
        if clean(row.get("品牌"))
    }
    seller_sprite_traffic = load_seller_sprite_traffic(args.seller_sprite_json)
    own_rows = sheet_records(args.own_workbook, "ASIN实际卖点矩阵")
    own_map = {clean(row.get("ASIN")): row for row in own_rows}
    data = json.loads(Path(args.base_json).read_text(encoding="utf-8"))
    listings = data["listings"]
    parent_family_traffic_core = build_parent_family_traffic_core(listings, seller_sprite_traffic)

    results = []
    audit_rows = []
    for item in listings:
        own_row = own_map[item["ASIN"]]
        voc_row = voc_map[(item["父ASIN"], item["品类"])]
        phrases, evidence, candidates, validation = select_highlights(item, own_row, voc_row, competitor_by_category, competitor_brands, parent_family_traffic_core)
        lead = next((entry for entry in evidence if entry.get("phrase_class") == "differentiated_selling_point"), {})
        traffic_term = next((entry for entry in evidence if entry.get("phrase_class") == "traffic_term"), {})
        result = {
            "parent_asin": item["父ASIN"],
            "asin": item["ASIN"],
            "sku": item["SKU"],
            "category": item["品类"],
            "title": item["title"],
            "highlights": ", ".join(phrases),
            "highlight_chars": len(", ".join(phrases)),
            "mobile_priority_text": ", ".join(phrases)[:75],
            "mobile_priority_passed": not lead or ", ".join(phrases).startswith(lead.get("phrase", "")),
            "traffic_phrase": traffic_term.get("phrase", ""),
            "traffic_aba_rank": traffic_term.get("aba_rank", ""),
            "traffic_source": traffic_term.get("phrase_source", ""),
            "traffic_seller_sprite_rank": traffic_term.get("seller_sprite_rank", ""),
            "traffic_percentage": traffic_term.get("traffic_percentage", ""),
            "traffic_source_asin": traffic_term.get("seller_sprite_source_asin", ""),
            "evidence": evidence,
            "lead_phrase": lead.get("phrase", ""),
            "lead_type": lead.get("feature_id", lead.get("type", "")),
            "lead_status": lead.get("status", ""),
            "lead_basis": lead.get("differentiation_basis", ""),
            "passed": validation["passed"],
            "errors": validation["errors"],
            "warnings": validation["warnings"],
            "voc": {
                "classification": clean(voc_row.get("VOC分类")),
                "direction": clean(voc_row.get("VOC差异化方向")),
                "boundary": clean(voc_row.get("证据边界")),
                "anchors": clean(voc_row.get("Review ID锚点")),
            },
        }
        results.append(result)
        selected_phrases = {entry["phrase"] for entry in evidence}
        for candidate in candidates:
            audit_rows.append({
                "父ASIN": item["父ASIN"],
                "ASIN": item["ASIN"],
                "SKU": item["SKU"],
                "品名": item["品名"],
                "品类": item["品类"],
                "候选ID": candidate["feature_id"],
                "英文短语": candidate["phrase"],
                "候选得分": candidate["score"],
                "是否入选": candidate["phrase"] in selected_phrases,
                "本品来源": candidate["source_text"],
                "VOC分类": clean(voc_row.get("VOC分类")),
                "VOC匹配": candidate["voc_match"],
                "竞品低覆盖差异准入": candidate["differentiation_eligible"],
                "差异证据强度": candidate["differentiation_strength"],
                "VOC匹配代码": " / ".join(candidate["voc_codes"]),
                "竞品映射品类": candidate["competitor"]["category"],
                "竞品池": candidate["competitor"]["pool"],
                "竞品命中": candidate["competitor"]["hits"],
                "竞品覆盖率": candidate["competitor"]["coverage_pct"],
                "竞品示例": "；".join(candidate["competitor"]["examples"]),
                "差异证据状态": candidate["status"],
                "判断依据": candidate["differentiation_basis"],
                "最终Highlights": result["highlights"],
            })

    failures = [result for result in results if not result["passed"]]
    if failures:
        raise ValueError(f"Highlights validation failed for {len(failures)} ASINs: {[(item['asin'], item['errors']) for item in failures[:10]]}")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    workbook = load_workbook(args.base_workbook)
    child_sheet = workbook["113个子ASIN最终文案"]
    headers = [clean(cell.value) for cell in child_sheet[1]]
    pos = {header: index + 1 for index, header in enumerate(headers)}
    for header in ["Highlights前75字符", "移动端优先校验", "Highlights流量词", "流量词ABA排名", "流量词证据类型", "卖家精灵流量词排名", "卖家精灵流量占比", "卖家精灵来源ASIN"]:
        if header not in pos:
            pos[header] = child_sheet.max_column + 1
            child_sheet.cell(1, pos[header], header)
    result_map = {result["asin"]: result for result in results}
    for row_index in range(2, child_sheet.max_row + 1):
        asin = clean(child_sheet.cell(row_index, pos["ASIN"]).value)
        result = result_map[asin]
        evidence = result["evidence"]
        child_sheet.cell(row_index, pos["Item Highlights"], result["highlights"])
        child_sheet.cell(row_index, pos["Highlights字符"], result["highlight_chars"])
        child_sheet.cell(row_index, pos["Highlights前75字符"], result["mobile_priority_text"])
        child_sheet.cell(row_index, pos["移动端优先校验"], "PASS" if result["mobile_priority_passed"] else "FAIL")
        child_sheet.cell(row_index, pos["Highlights流量词"], result["traffic_phrase"])
        child_sheet.cell(row_index, pos["流量词ABA排名"], result["traffic_aba_rank"])
        child_sheet.cell(row_index, pos["流量词证据类型"], result["traffic_source"] or "无卖家精灵+ABA双验证词")
        child_sheet.cell(row_index, pos["卖家精灵流量词排名"], result["traffic_seller_sprite_rank"])
        child_sheet.cell(row_index, pos["卖家精灵流量占比"], result["traffic_percentage"])
        child_sheet.cell(row_index, pos["卖家精灵来源ASIN"], result["traffic_source_asin"])
        child_sheet.cell(row_index, pos["ASIN首位差异卖点"], result["lead_phrase"])
        child_sheet.cell(row_index, pos["首位卖点类型"], result["lead_type"])
        child_sheet.cell(row_index, pos["首位卖点证据状态"], result["lead_status"])
        child_sheet.cell(row_index, pos["首位卖点差异依据"], result["lead_basis"])
        child_sheet.cell(row_index, pos["Highlights短语类别"], "；".join(entry.get("phrase_class", "") for entry in evidence))
        child_sheet.cell(row_index, pos["Highlights语言来源"], "；".join(f"{entry['phrase']} <- {entry.get('phrase_source', '')}" for entry in evidence))
        child_sheet.cell(row_index, pos["Highlights来源原文"], "；".join(f"{entry['phrase']} <- {entry.get('source_text', '')}" for entry in evidence))
        child_sheet.cell(row_index, pos["Highlights规范化"], "；".join(f"{entry['phrase']} <- {entry.get('normalization_type', '')}" for entry in evidence))
        child_sheet.cell(row_index, pos["美国表达状态"], "；".join(f"{entry['phrase']} <- {entry.get('us_expression_status', '')}" for entry in evidence))
        child_sheet.cell(row_index, pos["Highlights证据引用"], "；".join(f"{entry['phrase']} <- {','.join(entry.get('evidence_refs', []))}" for entry in evidence))
        child_sheet.cell(row_index, pos["规则库校验"], "PASS")

    logic_sheet = workbook["产品线优化逻辑"]
    for row_index in range(2, logic_sheet.max_row + 1):
        if clean(logic_sheet.cell(row_index, 1).value) == "Item Highlights":
            logic_sheet.cell(row_index, 2, "三表融合：自有Listing/副图/A+确认产品事实；VOC用于买家相关性、利益表达和排序，不作为事实准入门槛；65个竞品Listing衡量同品类表达覆盖。前75字符优先放核心差异与高价值信息，全文≤125字符；剩余空间补充已验证且有决策增量的卖点，流量词置后。")

    parent_sheet = workbook["22个父体模板"]
    parent_headers = [clean(cell.value) for cell in parent_sheet[1]]
    parent_pos = {header: index + 1 for index, header in enumerate(parent_headers)}
    selected_by_parent = defaultdict(list)
    for result in results:
        if result["lead_phrase"] and result["lead_phrase"] not in selected_by_parent[(result["parent_asin"], result["category"])]:
            selected_by_parent[(result["parent_asin"], result["category"])].append(result["lead_phrase"])
    for row_index in range(2, parent_sheet.max_row + 1):
        key = (clean(parent_sheet.cell(row_index, parent_pos["父ASIN"]).value), clean(parent_sheet.cell(row_index, parent_pos["品类"]).value))
        parent_sheet.cell(row_index, parent_pos["Highlights逻辑"], "本品事实验证为准入基础；竞品同品类低覆盖决定是否称为差异卖点；VOC负责相关性、利益表达和排序。前75字符移动端优先，全文≤125字符，只写客观短语")
        parent_sheet.cell(row_index, parent_pos["已选差异化事实"], "；".join(selected_by_parent.get(key, [])) or "暂无")
        parent_sheet.cell(row_index, parent_pos["竞品共性排除"], "Waterproof / Weather Seal；Marine / Automotive Use；Color / Size Identification；Three-Step Installation；3:1 Adhesive-Lined Tubing；Tinned Copper")

    if "Highlights三表融合审计" in workbook.sheetnames:
        del workbook["Highlights三表融合审计"]
    audit_sheet = workbook.create_sheet("Highlights三表融合审计")
    audit_headers = list(audit_rows[0])
    audit_sheet.append(audit_headers)
    for row in audit_rows:
        audit_sheet.append([row[header] for header in audit_headers])

    header_fill = PatternFill("solid", fgColor="155E75")
    for sheet in [child_sheet, parent_sheet, logic_sheet, audit_sheet]:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
    for column in audit_sheet.columns:
        letter = column[0].column_letter
        audit_sheet.column_dimensions[letter].width = min(max(len(clean(cell.value)) for cell in column) + 2, 48)

    workbook_path = output_dir / args.workbook_name
    workbook.save(workbook_path)
    payload = {
        "inputs": {
            "voc_workbook": args.voc_workbook,
            "competitor_workbook": args.competitor_workbook,
            "own_workbook": args.own_workbook,
            "seller_sprite_json": args.seller_sprite_json,
            "base_workbook": args.base_workbook,
        },
        "summary": {
            "asins": len(results),
            "validation_passed": sum(result["passed"] for result in results),
            "max_highlights_chars": max(result["highlight_chars"] for result in results),
            "unique_highlights": len({result["highlights"] for result in results}),
            "aba_qualified_traffic_terms": sum(bool(result["traffic_phrase"]) for result in results),
            "parent_shared_traffic_terms": sum(result["traffic_source"] == "parent-family SellerSprite core traffic keyword" for result in results),
            "lead_phrase_counts": Counter(result["lead_phrase"] or "无差异卖点" for result in results),
        },
        "results": results,
        "audit": audit_rows,
    }
    (output_dir / "热缩接线端子_Highlights三表融合数据.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    render_html(results, output_dir / "热缩接线端子_Highlights三表融合总览.html")
    (output_dir / "deliverable_manifest.json").write_text(json.dumps({
        "workbook": workbook_path.name,
        "overview": "热缩接线端子_Highlights三表融合总览.html",
        "data": "热缩接线端子_Highlights三表融合数据.json",
        **payload["summary"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "workbook": str(workbook_path),
        **payload["summary"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
