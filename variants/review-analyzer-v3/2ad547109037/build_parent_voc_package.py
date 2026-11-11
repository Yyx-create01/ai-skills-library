"""Build a source-separated VOC package for the boxed nylon spade parent."""

from __future__ import annotations

import argparse
import html
import json
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from src.aplus_strategy.generator import parse_aplus_plan, save_aplus_plan
from src.image_strategy.generator import (
    parse_image_brief,
    run_brief_integrity_check,
    save_image_brief,
)
from src.insights_generator import calculate_stats_summary
from src.listing_generator.generator import (
    parse_listing_copy,
    run_copy_integrity_check,
    save_listing_copy,
    save_listing_copy_markdown,
)
from src.product_development.generator import (
    run_plan_integrity_check,
    save_product_development_outputs,
)
from src.scene_analyzer import analyze_scenes


OUR_ASINS = ["B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"]
PRIMARY_ASIN = "B0G34NN9JY"


def _asin(review):
    original = review.get("_original_data", {}) or {}
    return str(review.get("asin") or original.get("ASIN") or "").strip().upper()


def _original(review, key, fallback=""):
    return (review.get("_original_data", {}) or {}).get(key, fallback)


def _load_checkpoints(checkpoint_dir: Path):
    reviews = []
    for path in sorted(checkpoint_dir.glob("batch_*.json")):
        reviews.extend(json.loads(path.read_text(encoding="utf-8"))["results"])
    return reviews


def _dedupe(reviews):
    seen = set()
    output = []
    for review in reviews:
        key = (review.get("review_id", ""), str(review.get("body", "")).strip())
        if key in seen:
            continue
        seen.add(key)
        output.append(review)
    return output


def _pct(count, total):
    return round(count / total * 100, 1) if total else 0.0


def _quote(review, limit=320):
    body = " ".join(str(review.get("body", "")).split())
    return {
        "review_id": review.get("review_id", ""),
        "rating": int(float(review.get("rating", 0) or 0)),
        "asin": _asin(review),
        "brand": review.get("brand") or _original(review, "品牌", ""),
        "text": body[:limit],
    }


def _review_map(reviews):
    return {review.get("review_id", ""): review for review in reviews}


def _write_json(path: Path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _variant_specs():
    specs = {
        "B0G34NN9JY": {
            "variant": "120PCS",
            "status": "verified_from_feishu_listing_and_variant_matrix",
            "red_22_16_awg": {"male": 20, "female": 20},
            "blue_16_14_awg": {"male": 30, "female": 30},
            "yellow_12_10_awg": {"male": 10, "female": 10},
        },
        "B0G34JWG2W": {
            "variant": "220PCS",
            "status": "verified_from_user_supplied_variant_matrix_catalog_record_missing",
            "red_22_16_awg": {"male": 40, "female": 40},
            "blue_16_14_awg": {"male": 50, "female": 50},
            "yellow_12_10_awg": {"male": 20, "female": 20},
        },
        "B0G34K91Y3": {
            "variant": "420PCS",
            "status": "verified_from_feishu_listing_and_variant_matrix",
            "red_22_16_awg": {"male": 80, "female": 80},
            "blue_16_14_awg": {"male": 90, "female": 90},
            "yellow_12_10_awg": {"male": 40, "female": 40},
        },
    }
    for spec in specs.values():
        color_totals = {
            "blue_16_14_awg": sum(spec["blue_16_14_awg"].values()),
            "red_22_16_awg": sum(spec["red_22_16_awg"].values()),
            "yellow_12_10_awg": sum(spec["yellow_12_10_awg"].values()),
        }
        total = sum(color_totals.values())
        spec["color_totals"] = color_totals
        spec["share_of_box_pct"] = {
            key: round(value / total * 100, 2) for key, value in color_totals.items()
        }
        spec["male_share_pct"] = 50.0
        spec["female_share_pct"] = 50.0
    return specs


def _build_evidence(reviews, supplemental):
    raw_own = [review for review in reviews if _asin(review) in OUR_ASINS]
    own = _dedupe(raw_own)
    competitors = _dedupe([review for review in reviews if _asin(review) not in OUR_ASINS])

    review_asins = defaultdict(set)
    for review in raw_own:
        review_asins[review.get("review_id", "")].add(_asin(review))

    text_variant_mentions = Counter()
    for review in own:
        body = str(review.get("body", "")).lower()
        for variant in (120, 220, 420):
            if str(variant) in body:
                text_variant_mentions[str(variant)] += 1

    own_stats = calculate_stats_summary(own)
    competitor_stats = calculate_stats_summary(competitors)
    own_scenes = analyze_scenes(own, min_scene_reviews=2, group_scenes=True)

    competitor_groups = defaultdict(list)
    for review in competitors:
        key = (
            _asin(review),
            str(review.get("brand") or _original(review, "品牌", "")).strip(),
            str(review.get("product_name") or _original(review, "品名", "")).strip(),
        )
        competitor_groups[key].append(review)
    competitor_table = []
    for (asin, brand, product_name), items in sorted(
        competitor_groups.items(), key=lambda item: -len(item[1])
    )[:12]:
        stars = Counter(int(float(item.get("rating", 0) or 0)) for item in items)
        average = round(sum(star * count for star, count in stars.items()) / len(items), 2)
        competitor_table.append({
            "asin": asin,
            "brand": brand,
            "product_name": product_name,
            "review_count": len(items),
            "average_rating": average,
            "star_distribution": dict(sorted(stars.items())),
        })

    vine_count = sum(str(_original(review, "Vine评论", "")) == "1" for review in own)
    verified_count = sum(str(_original(review, "是否认证购买", "")) == "1" for review in own)
    dates = sorted(
        str(_original(review, "评论日期", ""))[:10]
        for review in own if _original(review, "评论日期", "")
    )

    evidence = {
        "scope": {
            "product": "盒装尼龙铲型接线端子父体",
            "our_asins": OUR_ASINS,
            "raw_target_rows": len(raw_own),
            "unique_parent_review_ids": len(own),
            "duplicate_rows_removed": len(raw_own) - len(own),
            "reviews_mapped_to_multiple_target_asins": sum(
                len(asins) > 1 for asins in review_asins.values()
            ),
            "text_variant_mentions": dict(text_variant_mentions),
            "vine_reviews": vine_count,
            "vine_share_pct": _pct(vine_count, len(own)),
            "verified_purchase_reviews": verified_count,
            "date_range": [dates[0], dates[-1]] if dates else [],
            "corpus_design": "star_stratified_sample_not_product_census",
            "frequency_boundary": (
                "All rows in the supplied review corpus are analyzed, but the corpus was sampled by star level. "
                "Star distribution, sample average, low-star share, and issue share cannot be treated as product-level prevalence."
            ),
            "product_rating_source": "Feishu Listing records",
            "evidence_grade": "small_star_stratified_new_link_sample_with_high_vine_share",
            "child_review_boundary": {
                "B0G34NN9JY": "10 unique IDs only mapped to this ASIN; 13 additional IDs are shared with B0G34K91Y3",
                "B0G34JWG2W": "0 direct review rows",
                "B0G34K91Y3": "1 unique ID only mapped to this ASIN; 13 additional IDs are shared with B0G34NN9JY",
                "interpretation": "Most review text describes 120PCS. Do not treat shared rows as 420PCS-specific evidence.",
            },
        },
        "variant_specs": _variant_specs(),
        "our_product": {
            "review_count": len(own),
            "average_rating": own_stats["avg_rating"],
            "average_rating_semantics": "unweighted mean inside the supplied star-stratified sample; not the product rating",
            "star_distribution": own_stats["star_distribution"],
            "star_distribution_semantics": "sample composition only; not the product's real star distribution",
            "dimensional_stats": own_stats["dimensional_stats"],
            "scene_analysis": own_scenes,
        },
        "competitor_reference": {
            "review_count": len(competitors),
            "average_rating": competitor_stats["avg_rating"],
            "average_rating_semantics": "unweighted mean inside the supplied star-stratified sample; not the product rating",
            "star_distribution": competitor_stats["star_distribution"],
            "star_distribution_semantics": "sample composition only; not the product's real star distribution",
            "dimensional_stats": competitor_stats["dimensional_stats"],
            "top_competitors": competitor_table,
        },
        "supplemental_evidence_policy": supplemental.get("policy", {}),
        "basket_pairs": supplemental.get("basket_behavior", {}).get("pairs", []),
        "search_terms": [
            item.get("term", "")
            for item in supplemental.get("search_query_semantics", {}).get("terms", [])
            if any(token in item.get("term", "").lower() for token in (
                "spade", "quick disconnect", "female connector", "male connector",
                "crimp", "automotive wire connector",
            ))
        ][:80],
        "review_quotes": [_quote(review, 500) for review in own],
    }
    return evidence, own, competitors


def _build_report(evidence, own):
    review_by_id = _review_map(own)
    total = evidence["scope"]["unique_parent_review_ids"]
    scenes = evidence["our_product"]["scene_analysis"]["scenes"]
    dims = evidence["our_product"]["dimensional_stats"]
    comp_dims = evidence["competitor_reference"]["dimensional_stats"]

    def count(dim, value):
        return dims.get(dim, {}).get(value, 0)

    def comp_count(dim, value):
        return comp_dims.get(dim, {}).get(value, 0)

    def q(rid):
        quote = _quote(review_by_id[rid], 420)
        return (
            f"> “{quote['text']}”\n"
            f"> — `{rid}` · ★{quote['rating']} · {quote['brand']} · {quote['asin']}\n"
            "> 边界：只证明该用户的单次体验，不代表全部批次或全部子体。"
        )

    scene_rows = "\n".join(
        f"| {item['scene']} | {item['review_count']} | {item['share_total_reviews_pct']}% |"
        for item in scenes
    )
    competitors = evidence["competitor_reference"]["top_competitors"][:8]
    competitor_rows = "\n".join(
        f"| {item['brand']} | {item['asin']} | {item['review_count']} |"
        for item in competitors
    )

    report = f"""# 盒装尼龙铲型接线端子父体 VOC 深度报告（校正版）

> 分析意图：老链接优化 + 新品/组套开发  
> 目标子体：`B0G34NN9JY` / `B0G34JWG2W` / `B0G34K91Y3`  
> 证据口径：评论库为按产品星级分层抓取的样本，不是评论全集；本品与竞品严格分层；搜索词只作语义参考；不使用 CTR/CVR/销量等经营指标。

## 〇、证据状态门

> 💬 **白话**：先确认“我们到底有多少本品评论”，再谈占比和结论。

- 原始目标行：38；按 `review_id + 正文` 去重后：**24 条独立父体评论**。
- 14 行是重复映射；13 个 review_id 同时挂在 120PCS 和 420PCS 子体下。
- 正文明确提到 120 的评论：{evidence['scope']['text_variant_mentions'].get('120', 0)}；明确提到 220/420：0。
- `B0G34JWG2W` 无直接评论；`B0G34K91Y3` 只有 1 个仅映射到该 ASIN 的独立 review_id。
- Vine：{evidence['scope']['vine_reviews']}/{total}（{evidence['scope']['vine_share_pct']}%）；因此当前更像“新品期可用性验证”，不是成熟链接长期质量结论。
- 日期：{evidence['scope']['date_range'][0]} 至 {evidence['scope']['date_range'][1]}。
- 评论库样本构成：★5 20、★4 2、★3 2、★1-2 0。该构成和样本均分不代表产品真实星级分布；真实评分与评论数以飞书Listing记录为准。

**状态：DEGRADED-BUT-USABLE。** 可用于优化页面信息与提出样品验证计划；不宜用 24 条评论给 220/420 子体下强结论，也不宜把竞品痛点直接算成本品痛点。

## 一、核心结论

用户买的不是“若干个端子”，而是三种进展：**按线规快速找到正确端子、一次压接形成可靠连接、以后需要时能安全断开再接回。**

样本验证了规格组合、颜色识别、收纳和顺利压接等价值；真正需要防守的是**工具/线规匹配、反复插拔时套管保持、湿环境与高电流边界**。评论库没有抓到本品1-2星样本，不能据此判断真实低星率；3-4星样本给出的失效链仍应进入页面回应和产品验证。

## 二、数据概览

| 指标 | 本品父体 N=24 | 竞品参考 N={evidence['competitor_reference']['review_count']} |
|---|---:|---:|
| 功能低于预期（样本内） | {count('功能_满意度','低于预期')} ({_pct(count('功能_满意度','低于预期'), total)}%) | {comp_count('功能_满意度','低于预期')} ({_pct(comp_count('功能_满意度','低于预期'), evidence['competitor_reference']['review_count'])}%) |
| 操作困难 | {count('体验_易用性','困难')} ({_pct(count('体验_易用性','困难'), total)}%) | {comp_count('体验_易用性','困难')} ({_pct(comp_count('体验_易用性','困难'), evidence['competitor_reference']['review_count'])}%) |
| 耐用性易坏 | {count('质量_耐用性','易坏')} ({_pct(count('质量_耐用性','易坏'), total)}%) | {comp_count('质量_耐用性','易坏')} ({_pct(comp_count('质量_耐用性','易坏'), evidence['competitor_reference']['review_count'])}%) |
| 做工粗糙 | {count('质量_做工','粗糙')} | {comp_count('质量_做工','粗糙')} ({_pct(comp_count('质量_做工','粗糙'), evidence['competitor_reference']['review_count'])}%) |

> 所有比例只描述评论库分层样本，不能解释为产品真实故障率或市场发生率。竞品列只说明品类风险背景，不改变本品频次。

### 当前父体规格占比（用户确认）

| 子体 | 蓝色 AWG16-14 | 红色 AWG22-16 | 黄色 AWG12-10 | 公母比例 |
|---|---:|---:|---:|---:|
| 120PCS `B0G34NN9JY` | 60 个，50.00%（30公/30母） | 40 个，33.33%（20公/20母） | 20 个，16.67%（10公/10母） | 50% / 50% |
| 220PCS `B0G34JWG2W` | 100 个，45.45%（50公/50母） | 80 个，36.36%（40公/40母） | 40 个，18.18%（20公/20母） | 50% / 50% |
| 420PCS `B0G34K91Y3` | 180 个，42.86%（90公/90母） | 160 个，38.10%（80公/80母） | 80 个，19.05%（40公/40母） | 50% / 50% |

规格判断以表内数量拆分为准；原图 420PCS 区域的“190.91%”属于汇总单元格显示/公式异常，不影响 90/80/40 的公母数量及 420 总数。

## 三、用户角色

1. **汽车/拖车 DIY 用户**：车库或维修时，希望红蓝黄三档能直接匹配现有线规，压完后抗拉、抗振。
2. **船舶/户外项目用户**：关注腐蚀和潮湿，但评论同时明确“不是热缩防水端子”；页面必须区分防腐与防水。
3. **家庭/设备维修用户**：修 HVAC、家电、鼓风机、备用电源，核心是不用临时去五金店补规格。
4. **工具箱备货用户**：购买动机是保持常用公母端子库存和清晰分类，而非只完成一个项目。

## 四、典型任务链

`确认线规/公母 → 取正确颜色 → 剥线 → 用绝缘端子压线钳压接 → 拉力自检 → 公母插合 → 需要时正确断开`

主要失败点：选错线规导致滑脱；压接筒变形；绝缘套在过度受力时滑动；断开时拉扯套管导致套管脱离；把“marine use”误解成“waterproof”。

## 五、卖点验证

### 1. 多规格公母组合：已验证

- 22-16 / 16-14 / 12-10 AWG 和红蓝黄识别被多条评论主动提及。
- 用户提供的正式规格表确认：120PCS 为蓝色 30 对、红色 20 对、黄色 10 对；评论 `RSDSAW5YFGR7J` 也明确复述了该配比。

{q('RSDSAW5YFGR7J')}

### 2. 正确工具下可形成牢固压接：多数支持，但有条件

{q('R3BF53Z293I0ZY')}

边界：另有评论在正确压线钳下仍遇到金属变形或滑脱，不能使用“never pulls out”等绝对声称。

### 3. 收纳与价值：已验证

{q('R1TNOLDEAG1PEJ')}

### 4. 反复插拔：体验分化

一部分用户认为插合很牢；另一部分在反复断开时出现套管脱离或线端滑脱。页面应教用户从端子连接处正确断开，不要拉拽导线或尼龙套；新品则应验证套管保持力和循环寿命。

## 六、本品痛点根因链

### P0 反复断开时尼龙套/连接端失效（2/24，8.3%，小样本）

{q('R34OM7W3CH8MWQ')}

{q('R2HNK01ZY7NIEQ')}

根因链：需要反复断开 → 用户对连接处施加拔出力 → 套管与金属端保持不足或压接不足 → 套管脱离/线端滑脱 → 连接器失去可维护价值。

- 老链接回应：增加正确压接和断开动作图；说明每次压接后做轻拉自检。
- 产品回应：验证套管保持力、母端插拔力和多次循环后的保持状态。

### P1 压接筒偏软、变形及绝缘滑动（1/24，4.2%，小样本）

{q('R1TI2SJFAT8HP3')}

根因链：正确工具压接 → 金属筒局部变形/回弹，过度压力让绝缘滑动 → 用户不敢用于长期或专业场景。

- 老链接回应：展示正确钳口、压接区和线规匹配，不承诺所有钳型都兼容。
- 产品回应：比较不同批次和竞品的压接变形、拉脱力和套管位移；没有测试前不指定壁厚或合金牌号。

### P2 塑料“更薄、更脆”的感知（1/24，4.2%，观察信号）

{q('R1DBAS6QDDLMTH')}

该用户仍给 5 星并表示压接正常，因此这是材料信任缺口，不是已发生失效。适合用实物截面和弯折/压接后外观证明，不适合直接宣称“更厚”。

## 七、情感背离与 Vine 偏差

- 18/24 为 Vine，正面内容密度高；五星评论可验证“能怎么用”，但不能证明长期故障率。
- 两条4星和两条3星样本有开发价值，因为它们描述了动作、约束和失败结果；不比较分层样本均分。
- 没有 1-2 星不等于没有质量风险；当前应以“早期弱信号 + 竞品品类风险”制定验证计划。

## 八、使用场景占比

> 每条独立评论只归一个主场景；占比以本品去重后的 24 条为分母。场景来自行为证据规则归并，属于小样本描述，不代表市场份额。

| 场景 | 样本评论数 | 占本品样本 |
|---|---:|---:|
{scene_rows}

场景优先级：汽车/拖车、船舶/户外和通用压接适合做图片场景；“频繁插拔”虽只有 1 个主场景样本，却因后果明确，应作为边界图和新品验证任务。

## 九、JTBD 地图

| 任务 | 约束 | 用户想取得的进展 | 页面/产品回应 |
|---|---|---|---|
| 快速选对端子 | 3 种线规、2 种性别易混 | 不返工、不浪费端子 | 颜色-AWG-数量矩阵；公母形态近拍 |
| 一次压接可靠 | 钳型、线规、剥线长度影响结果 | 拉一下不脱，装机后不断路 | 三步压接图 + 拉力自检；匹配钳口说明 |
| 可维护连接 | 未来需要拆装 | 能断开再连接而不损坏 | 正确断开动作；新品循环测试 |
| 潮湿/振动环境使用 | 尼龙绝缘不等于密封 | 用户知道何时需要额外热缩防水 | 明确非热缩防水；交叉销售热缩端子 |

## 十、搜索词语义参考

搜索词中可见 `spade connectors`、`female spade connector`、`male spade connector`、`crimp spade connectors`、`automotive wire connectors` 和大量 `crimper` 表达。用途：补充标题和图片用语、支持“端子 + 压线钳”任务链。不得把词数当需求量或优先级。

## 十一、购买动机根因

1. **避免临时缺规格**：盒装组合替代多次购买单一尺寸。
2. **提高维修可维护性**：快插端子比剪断重接更方便排查和更换部件。
3. **提高操作确定性**：颜色编码和公母成对减少选错。
4. **形成专业、整洁的连接**：用户明确反感绞线加胶带的临时做法。

## 十二、竞品对照

| 品牌 | ASIN | 去重样本评论数 |
|---|---|---:|
{competitor_rows}

竞品参考的品类风险：功能低于预期 {comp_count('功能_满意度','低于预期')} 条、做工粗糙 {comp_count('质量_做工','粗糙')} 条、操作困难 {comp_count('体验_易用性','困难')} 条、耐用性易坏 {comp_count('质量_耐用性','易坏')} 条。它们说明新品验证应覆盖压接、套管保持和插拔，但不能反推本品有相同比例。

## 十三、老链接机会

1. 把“我该选哪个颜色/性别/数量”前置到第二张图。
2. 把“怎么压、压哪里、压后怎么自检”做成步骤图。
3. 把“可快速断开”改为有边界的维护价值，不暗示无限次循环。
4. 明确 Fully Insulated Nylon 不是 Heat Shrink Waterproof。
5. 120/220/420 三子体做统一对比表；220PCS 规格已由用户提供的矩阵确认，仍需把 Catalog/飞书记录补齐。

## 十四、老链接优先级

- **P0 页面**：规格/数量矩阵；正确压接与拉力自检；非防水边界。
- **P0 产品验证**：套管保持力、压接后拉脱、母端插拔循环。
- **P1 页面**：汽车/家电/工作台三类真实任务场景；收纳盒实拍。
- **P1 证据**：核实 tinned copper、耐腐蚀和热性能声称。

## 十五、图片策略摘要

1. 主图：真实盒装、公母端子和该子体准确数量。
2. 规格图：红/蓝/黄 × AWG × 公母数量。
3. 场景图：汽车/家电/工作台，强调可维护连接。
4. 步骤图：剥线、钳口位置、压接、轻拉自检。
5. 连接图：公母插合和正确断开动作。
6. 边界图：非热缩防水；高电流按设备和线规规范。
7. 父体对比：120/220/420，适合偶尔维修/常备/高频使用。

完整可执行 Brief：`image_strategy_brief.json`。

## 十六、A+ 方案摘要

采用 `trust_clarity`：先让用户理解选型，再证明正确操作，最后说明场景和边界。五模块依次为：任务场景、规格选择、压接步骤、应用边界、父体对比与 FAQ。详见 `aplus_content_plan.json`。

## 十七、CDQ Listing 文案

本次文案不使用 waterproof、never pulls out、professional grade 等未证绝对声称。120PCS 主草案在 `listing_copy.json/.md`；三子体差异在 `listing_copy_variants.json`。

## 十八、新品与组套开发

### 优先验证：压接兼容性问题，不批准 Starter Kit

评论和 Q&A 直接证明钳口、剥线和端子匹配会影响变形与拉脱；购物篮只证明压线钳可能被单独共购，不能证明用户希望把工具装进端子盒。先建立端子-钳口兼容矩阵，再比较操作指导、可选工具和实体组套三种回应。

### 三条组套路线的证据状态

1. **S1 压接兼容性验证候选**：问题有直接证据；实体组套需求未被直接证明，配比也待定。
2. **S2 单规格补充装候选**：评论出现规格消耗不一致，搜索/目录存在单规格表达；仅能作为跨来源候选，尚无需求规模和最佳数量。
3. **S3 场景专用装**：识别出汽车、船舶、家电等场景，但没有用户直接要求预设组套，当前暂缓。

### 产品概念

1. **Service-Cycle Spade**：解决反复插拔时套管或连接端失效，验证循环保持。
2. **Crimp-Confidence Matched System**：先验证端子与钳口的兼容窗口，不预设必须实体组套。
3. **Protected-Environment Routing**：先用选择指南区分可拆连接与防水连接；有直接任务证据后再测试跨品类组套。

完整文件：`product_development_brief.json`、`bundle_architecture.json`、`prototype_validation_plan.json`，以及 `new_product_*` 概念草案。
"""
    return report


def _build_image_brief():
    anchors = {
        "assortment": ["RSDSAW5YFGR7J", "R1TNOLDEAG1PEJ"],
        "crimp": ["R3BF53Z293I0ZY", "R2GCJVIZ7C0I0W", "R1TI2SJFAT8HP3"],
        "disconnect": ["R34OM7W3CH8MWQ", "R2HNK01ZY7NIEQ"],
        "boundary": ["R2PNNGGVVEKT8W", "R1K9SBSE44H2B6"],
    }
    images = [
        {
            "image_id": "image_1", "image_role": "main",
            "content_goal": "Show the exact boxed child variant, visible male and female terminals, and accurate pack quantity without unsupported text claims.",
            "visual_goal": "Let the buyer verify the physical product, organization, colors, and included connector forms at a glance.",
            "visual_composition": "Pure white background; storage case open at a three-quarter angle; representative red, blue, and yellow male/female pieces arranged beside the box; no text overlays.",
            "copy_density": "none", "copy_candidate": "",
            "brand_style": "Use the shared style lock; clean technical product photography with neutral color balance.",
            "avoid_pattern": "Do not show a different divider layout, inflated quantity, tools, wire, or waterproof effects not included.",
            "proof_needed": "real_photography",
            "designer_notes": "Create separate source files for 120PCS, 220PCS, and 420PCS; the 220PCS matrix is user-confirmed, but its Catalog/Feishu child record still needs synchronization.",
            "voc_anchor": anchors["assortment"],
            "scene_context": "Buyer compares boxed variants before a repair and must see exactly what arrives.",
        },
        {
            "image_id": "image_2", "image_role": "compatibility",
            "content_goal": "Explain red, blue, and yellow AWG ranges, male/female shapes, and the exact quantity split for the selected child variant.",
            "visual_goal": "Prevent wrong gauge, wrong gender, and wrong pack-size selection before purchase.",
            "visual_composition": "Three-column gauge matrix with real macro photos; male and female silhouettes above exact counts; pack selector strip along the bottom.",
            "copy_density": "infographic", "copy_candidate": "Choose by Wire Gauge and Connector Gender",
            "brand_style": "Use the shared style lock with restrained red, blue, and yellow swatches only for gauge coding.",
            "avoid_pattern": "Do not merge pack counts or imply all colors fit all gauges.",
            "proof_needed": "structural_diagram",
            "designer_notes": "Use blue/red/yellow pair counts: 120PCS 30/20/10, 220PCS 50/40/20, and 420PCS 90/80/40, with equal male and female quantities.",
            "voc_anchor": anchors["assortment"],
            "scene_context": "User stands at a workbench with a stripped wire and must choose the correct terminal without trial and error.",
        },
        {
            "image_id": "image_3", "image_role": "scenario",
            "content_goal": "Show three real jobs where a removable spade connection creates progress: vehicle accessory wiring, appliance service, and organized bench repair.",
            "visual_goal": "Help buyers understand what they can do with the kit without turning broad applications into performance guarantees.",
            "visual_composition": "Three documentary-style panels with the connector clearly visible in each actual task; no atmospheric stock imagery.",
            "copy_density": "minimal_label", "copy_candidate": "Auto • Appliance • DIY Wiring",
            "brand_style": "Use the shared style lock; realistic environments with consistent lighting and restrained labels.",
            "avoid_pattern": "Do not show mains work without safety context or submerged/waterproof use.",
            "proof_needed": "real_photography",
            "designer_notes": "Feature the task result: removable, organized connection for service and troubleshooting.",
            "voc_anchor": ["R3BF53Z293I0ZY", "R3GCAQJZXPUBXI", "R3T4GMCIPDJ920"],
            "scene_context": "person=DIYer or technician | moment=component installation or service | environment=vehicle, appliance, or workbench | constraint=component may need future removal | action=crimp and connect a male/female spade pair | task=create a removable electrical connection | result=service the component later without cutting and re-splicing",
        },
        {
            "image_id": "image_4", "image_role": "trust",
            "content_goal": "Teach the verified four-step crimp workflow and make a light pull check part of the task, not an unsupported strength claim.",
            "visual_goal": "Reduce uncertainty about tool position, strip length, gauge matching, and whether the finished crimp is acceptable.",
            "visual_composition": "Four sequential macro panels: strip, insert, place barrel in insulated-terminal die, crimp and lightly pull-test; show pass/fail examples.",
            "copy_density": "infographic", "copy_candidate": "Match • Crimp • Check",
            "brand_style": "Use the shared style lock with numbered steps and technical callout lines.",
            "avoid_pattern": "Do not claim a force rating or universal crimper compatibility without test data.",
            "proof_needed": "real_photography",
            "designer_notes": "Photograph the actual recommended die and all three gauge colors after engineering confirms the correct tool setup.",
            "voc_anchor": anchors["crimp"],
            "scene_context": "At the crimping moment, the user needs one successful connection and a simple way to detect a bad crimp before installation.",
        },
        {
            "image_id": "image_5", "image_role": "differentiation",
            "content_goal": "Show secure male/female engagement and the correct way to disconnect from the connector body instead of pulling the wire or nylon sleeve.",
            "visual_goal": "Resolve the tension between buyers who value tight engagement and buyers who damaged connectors during repeated disconnection.",
            "visual_composition": "Macro side-by-side: fully seated connection with engagement area highlighted; hands or insulated pliers gripping connector bodies for removal; red X over pulling the wire.",
            "copy_density": "infographic", "copy_candidate": "Connect Fully. Disconnect at the Body.",
            "brand_style": "Use the shared style lock; one green action cue and one red prohibition cue.",
            "avoid_pattern": "Do not imply unlimited mating cycles or show users pulling on conductors.",
            "proof_needed": "structural_diagram",
            "designer_notes": "Engineering should confirm the recommended disconnection method before publication.",
            "voc_anchor": anchors["disconnect"],
            "scene_context": "User troubleshoots a component and needs to disconnect it without separating the nylon sleeve or loosening the crimp.",
        },
        {
            "image_id": "image_6", "image_role": "boundary",
            "content_goal": "State the product boundary: fully insulated nylon quick disconnect, not a heat-shrink waterproof connector; use rated wire and equipment requirements.",
            "visual_goal": "Prevent marine/outdoor wording from being interpreted as a waterproof or high-current guarantee.",
            "visual_composition": "Clean comparison diagram: protected removable connection versus sealed heat-shrink connection; include simple icons for moisture and current boundary.",
            "copy_density": "infographic", "copy_candidate": "Fully Insulated Nylon • Not Heat-Shrink Waterproof",
            "brand_style": "Use the shared style lock; neutral technical comparison, not fear-based warning art.",
            "avoid_pattern": "No water splash hero, submerged use, rustproof forever, or amperage claim without documentation.",
            "proof_needed": "structural_diagram",
            "designer_notes": "Cross-link to the brand's heat-shrink connector family when the task requires sealing.",
            "voc_anchor": anchors["boundary"],
            "scene_context": "Buyer works near moisture and must choose between a removable insulated connection and a sealed waterproof splice.",
        },
        {
            "image_id": "image_7", "image_role": "social_proof",
            "content_goal": "Compare 120PCS, 220PCS, and 420PCS by exact user-confirmed contents and intended inventory level, while disclosing that the 220PCS Catalog record still needs synchronization.",
            "visual_goal": "Help the buyer select occasional repair, regular bench stock, or high-use replenishment without assuming larger is always better.",
            "visual_composition": "Three aligned open boxes at the same scale with quantity tables and use-frequency labels; keep the next-step choice visually obvious.",
            "copy_density": "infographic", "copy_candidate": "Choose Your Box Size",
            "brand_style": "Use the shared style lock; consistent top-down photography and comparison grid.",
            "avoid_pattern": "Do not use popularity badges, sales claims, or a 220PCS child title that conflicts with the confirmed specification matrix.",
            "proof_needed": "comparison_shot",
            "designer_notes": "Replace generic social proof with verifiable variation clarity because the direct review sample is small and 75% Vine.",
            "voc_anchor": ["R1K9SBSE44H2B6", "RSDSAW5YFGR7J", "R3IMLA0IADZMP5"],
            "scene_context": "Buyer decides how much inventory to keep for occasional jobs versus repeated workshop use.",
        },
    ]
    return {
        "product_asin": "PARENT:B0G34NN9JY,B0G34JWG2W,B0G34K91Y3",
        "overall_strategy": "Replace broad reliability promises with variation clarity, correct-use proof, and explicit application boundaries. The visual sequence should help the buyer choose, crimp, check, connect, and select the right pack size.",
        "buyer_visual_needs": [
            "Exact quantity and male/female split for each child",
            "Gauge and color selection without trial and error",
            "Correct crimper position and post-crimp self-check",
            "Proper disconnection method for serviceable wiring",
            "Clear distinction between nylon insulation and waterproof heat shrink",
        ],
        "competitor_visual_context": "Competitor review data shows category-wide crimp and durability risk, but no current screenshot evidence supports claiming a visual superiority gap. Use task proof and boundary clarity instead of competitor attack claims.",
        "style_lock": {
            "palette_primary": "#D7262E", "palette_secondary": "#1769AA",
            "palette_accent": "#F2C94C", "palette_neutrals": "#FFFFFF, #F3F5F7, #222222",
            "color_temperature": "neutral", "white_balance_k": 5500,
            "font_headline": "Montserrat Bold", "font_body": "Inter Regular",
            "font_icon_style": "line", "lighting_key": "soft",
            "lighting_direction": "top-left", "lighting_fill": "front-bounce",
            "shadow_style": "soft-ground", "composition_layout": "product-first technical grid with restrained callouts",
            "composition_frame_margin": "6%", "background_style": "pure-white and real workshop scenes",
            "background_description": "White for product and diagrams; neutral real environments for task scenes.",
            "logo_placement": "Small top-left or bottom-right on secondary images only",
            "forbidden_elements": ["water splash effects", "unverified test numbers", "sales badges", "gradient orbs", "tiny dense copy"],
        },
        "images": images,
        "scene_image_map": {
            "汽车/拖车/摩托电气维修": ["image_3", "image_4", "image_5"],
            "家用电器与家庭电气": ["image_2", "image_3", "image_4"],
            "频繁插拔的电气连接": ["image_4", "image_5"],
            "潮湿或船舶任务": ["image_3", "image_6"],
        },
    }


def _build_aplus_plan():
    modules = [
        {
            "module_id": "module_1", "module_type": "Standard Image Header with Text", "strategy_alignment": "trust_clarity",
            "order": 1, "information_goal": "What progress does this kit help the buyer make?",
            "content_direction": "Show removable, organized connections in auto, appliance, and bench-service tasks. Lead with the job, not generic quality language.",
            "visual_language": "Full-width real task image with a visible spade connection and restrained red/blue/yellow identifiers.",
            "headline_candidate": "Make Wiring Easier to Service",
            "body_copy_guidelines": "Explain install-now, disconnect-later value. Avoid professional-grade, waterproof, and lifetime reliability claims.",
            "image_direction": "Technician replacing a blower motor or accessory using an accessible quick-disconnect connection.",
            "evidence_required": "narrative_only", "voc_anchor": ["R3GCAQJZXPUBXI", "R3T4GMCIPDJ920"],
        },
        {
            "module_id": "module_2", "module_type": "Standard Three Images and Text", "strategy_alignment": "trust_clarity",
            "order": 2, "information_goal": "Which color, wire gauge, gender, and quantity should I choose?",
            "content_direction": "Three gauge cards plus a 120/220/420 variation table with exact male/female counts and a Catalog-sync note for the 220PCS child.",
            "visual_language": "Macro terminal photos, AWG labels, and color swatches in a clean comparison grid.",
            "headline_candidate": "Choose the Right Terminal Before You Crimp",
            "body_copy_guidelines": "Use the user-confirmed package facts. State that the 220PCS Catalog/Feishu record must be synchronized before publish.",
            "image_direction": "Red, blue, and yellow male/female pairs shown beside matching wire sizes.",
            "evidence_required": "high", "voc_anchor": ["RSDSAW5YFGR7J", "R1TNOLDEAG1PEJ"],
        },
        {
            "module_id": "module_3", "module_type": "Standard Four Image/Text Quadrant", "strategy_alignment": "trust_clarity",
            "order": 3, "information_goal": "How do I create and check a reliable crimp?",
            "content_direction": "Four steps: match gauge, strip, position in insulated-terminal die, crimp and lightly pull-test. Include one bad-crimp example.",
            "visual_language": "Numbered macro process with tool and terminal fully visible.",
            "headline_candidate": "A Better Connection Starts with the Right Setup",
            "body_copy_guidelines": "Teach conditions of success. Do not publish a force threshold until testing is complete.",
            "image_direction": "Actual crimper, wire, and each terminal color photographed from the same angle.",
            "evidence_required": "high", "voc_anchor": ["R3BF53Z293I0ZY", "R2GCJVIZ7C0I0W", "R1TI2SJFAT8HP3"],
        },
        {
            "module_id": "module_4", "module_type": "Standard Comparison Chart", "strategy_alignment": "trust_clarity",
            "order": 4, "information_goal": "When should I use nylon spade terminals versus heat-shrink connectors?",
            "content_direction": "Compare removable fully insulated connection with sealed heat-shrink alternatives; add repeated-disconnection and current/temperature boundaries.",
            "visual_language": "Two-column application decision chart with moisture, serviceability, and sealing icons.",
            "headline_candidate": "Choose the Connector for the Environment",
            "body_copy_guidelines": "Say not heat-shrink waterproof. Keep corrosion and material claims conditional on documentation.",
            "image_direction": "Cutaway diagrams of nylon spade and heat-shrink terminal families.",
            "evidence_required": "high", "voc_anchor": ["R2PNNGGVVEKT8W", "R1K9SBSE44H2B6", "R34OM7W3CH8MWQ"],
        },
        {
            "module_id": "module_5", "module_type": "Standard Multiple Image Module A", "strategy_alignment": "trust_clarity",
            "order": 5, "information_goal": "Which box size fits my work pattern, and what questions remain?",
            "content_direction": "Compare 120/220/420 inventory roles, then answer crimper compatibility, wire gauge, wet use, locking/removal, and pack contents.",
            "visual_language": "Three aligned boxes followed by a compact five-question FAQ strip.",
            "headline_candidate": "Keep the Right Amount on Hand",
            "body_copy_guidelines": "Use no popularity or conversion claims. Treat the 220PCS specification as confirmed and its Catalog record as pending synchronization.",
            "image_direction": "Top-down box comparison with a workbench inventory context.",
            "evidence_required": "medium", "voc_anchor": ["R1K9SBSE44H2B6", "R3IMLA0IADZMP5", "R1TNOLDEAG1PEJ"],
        },
    ]
    return {
        "product_asin": "PARENT:B0G34NN9JY,B0G34JWG2W,B0G34K91Y3",
        "primary_strategy": "trust_clarity", "secondary_strategy": "scene_exclusivity",
        "strategy_rationale": "The direct sample is small and mostly Vine, so A+ should not overclaim superiority. It should reduce selection, tool-use, disconnection, and environment uncertainty with exact facts and observable steps.",
        "strategy_selection_scores": {"trust_clarity": 0.95, "scene_exclusivity": 0.72, "dimension_shift": 0.48, "frontal_surpass": 0.2},
        "differentiation_summary": "Differentiate through variation clarity, task guidance, and honest moisture/service boundaries rather than unsupported material or pull-force claims.",
        "modules": modules,
        "global_constraints": {
            "claims": "No waterproof, rustproof, universal-crimper, amperage, pull-force, or lifetime claim without proof.",
            "current_future_separation": "Do not introduce future sleeve-retention or matched-crimper features into current-product content.",
            "metric_boundary": "No CTR, CVR, sales, return-rate, or experiment projections.",
        },
        "buyer_pathway": "Recognize the job → select gauge/gender/pack → learn the crimp → understand boundaries → choose a variation and resolve FAQ.",
    }


def _listing_payload(asin, pcs, counts):
    red = counts["red_22_16_awg"]
    blue = counts["blue_16_14_awg"]
    yellow = counts["yellow_12_10_awg"]
    total_pieces = int(str(pcs).upper().replace("PCS", ""))
    male_total = red["male"] + blue["male"] + yellow["male"]
    female_total = red["female"] + blue["female"] + yellow["female"]
    title = f"haisstronica {pcs} Nylon Spade Connector Kit, Male/Female, 22-10 AWG"
    highlights = (
        "Color-Coded Size Identification, Quick-Disconnect Design, "
        "Fully Insulated Sleeves, Organized Storage Case"
    )
    bullets = [
        f"EXACT {pcs} ASSORTMENT: Includes red 22-16 AWG ({red['male']} male/{red['female']} female), blue 16-14 AWG ({blue['male']} male/{blue['female']} female), and yellow 12-10 AWG ({yellow['male']} male/{yellow['female']} female) terminals in a storage case.",
        "SELECT GAUGE AND GENDER: Match the conductor to the color-coded wire range, then choose the male or female side required by the connection. AWG identifies wire fit; it does not by itself confirm mating-tab compatibility.",
        "CRIMP WITH THE RIGHT SETUP: Use a crimper designed for insulated terminals, place the metal barrel in the correct die, and lightly pull-check each finished crimp before installation. Tool fit and wire preparation affect the result.",
        "SERVICEABLE QUICK DISCONNECTS: Use the male and female terminals where a compatible component may need to be installed, tested, removed, or replaced without cutting and re-splicing the wire. Grip the connector body when disconnecting.",
        "INSULATION BOUNDARY: Nylon sleeves help cover the connection area but do not create a heat-shrink waterproof seal. Choose a sealed connector family when the task requires waterproofing.",
    ]
    description = (
        "<p>Keep common male and female spade terminals organized for automotive, appliance, trailer, and general wiring service. "
        "Match the wire gauge to the red, blue, or yellow range, use an insulated-terminal crimper, and lightly pull-check the finished crimp before installation.</p>"
        "<p>Quick-disconnect spade terminals make components easier to install, test, remove, and replace without cutting and re-splicing the wire. "
        "Grip the connector body when disconnecting instead of pulling the conductor or nylon sleeve.</p>"
        "<p>Fully insulated nylon sleeves are not the same as heat-shrink waterproof sealing. Select a sealed connector family when the task requires a waterproof joint, and always follow the wire and equipment electrical limits.</p>"
    )
    search_terms = "blade receptacle solderless car audio speaker fuse block"
    claims = [
        {
            "claim_id": "C1", "module": "bullet_1", "claim_text": bullets[0],
            "claim_type": "product_fact", "scene_task_result": "Workbench selection -> choose the correct gauge and gender -> avoid wrong-part rework",
            "evidence_type": "product_document", "evidence_refs": ["variant_matrix", "feishu_listing"],
            "boundary": "220PCS specification is user-confirmed; its child Catalog/Feishu record must be synchronized before publishing.",
            "proof_needed": "Child catalog record synchronization for B0G34JWG2W", "status": "approved" if asin != "B0G34JWG2W" else "conditional",
        },
        {
            "claim_id": "C2", "module": "bullet_3", "claim_text": bullets[2],
            "claim_type": "usage_boundary", "scene_task_result": "Crimping -> verify connection before installation -> reduce undetected bad crimps",
            "evidence_type": "review_pattern", "evidence_refs": ["R3BF53Z293I0ZY", "R2GCJVIZ7C0I0W", "R1TI2SJFAT8HP3"],
            "boundary": "No universal tool compatibility or pull-force threshold is claimed.",
            "proof_needed": "Confirm recommended die profile for all three sizes", "status": "conditional",
        },
        {
            "claim_id": "C3", "module": "bullet_4", "claim_text": bullets[3],
            "claim_type": "scenario_value", "scene_task_result": "Maintenance -> disconnect a component without cutting wire -> faster service",
            "evidence_type": "review_direct", "evidence_refs": ["R3BF53Z293I0ZY", "R3GCAQJZXPUBXI"],
            "boundary": "Does not claim unlimited mating cycles; disconnect from the connector body.",
            "proof_needed": "Validate recommended disconnection method", "status": "conditional",
        },
        {
            "claim_id": "C4", "module": "bullet_5", "claim_text": bullets[4],
            "claim_type": "usage_boundary", "scene_task_result": "Wet environment choice -> select the right connector family -> avoid false waterproof expectation",
            "evidence_type": "review_direct", "evidence_refs": ["R2PNNGGVVEKT8W"],
            "boundary": "Fully insulated nylon is not a sealed waterproof joint.",
            "proof_needed": "None for boundary statement", "status": "approved",
        },
        {
            "claim_id": "C5", "module": "title", "claim_text": title,
            "claim_type": "product_fact", "scene_task_result": "Search and selection -> identify pack, category, gauge, and gender",
            "evidence_type": "product_document", "evidence_refs": ["feishu_listing", "variant_matrix"],
            "boundary": "Pack facts must match the selected child.",
            "proof_needed": "Catalog verification for B0G34JWG2W", "status": "approved" if asin != "B0G34JWG2W" else "conditional",
        },
        {
            "claim_id": "C6A", "module": "item_highlights", "claim_text": "Color-Coded Size Identification",
            "claim_type": "product_fact", "highlight_class": "benefit_led_feature", "decision_role": "selection_relevant",
            "scene_task_result": "Workbench selection -> identify the wire-size family faster",
            "evidence_type": "product_document", "evidence_refs": ["feishu_listing", "variant_matrix"],
            "boundary": "Color identifies the listed wire range; it does not verify mating-tab dimensions.",
            "proof_needed": "None", "status": "approved",
        },
        {
            "claim_id": "C6B", "module": "item_highlights", "claim_text": "Quick-Disconnect Design",
            "claim_type": "product_fact", "highlight_class": "feature", "decision_role": "comparison_relevant",
            "scene_task_result": "Maintenance -> disconnect a compatible component without cutting the wire",
            "evidence_type": "product_document", "evidence_refs": ["feishu_listing"],
            "boundary": "Requires a compatible mating tab; no mating-cycle claim is made.",
            "proof_needed": "Publish mating-tab dimensions", "status": "conditional",
        },
        {
            "claim_id": "C6C", "module": "item_highlights", "claim_text": "Fully Insulated Sleeves",
            "claim_type": "product_fact", "highlight_class": "feature", "decision_role": "comparison_relevant",
            "scene_task_result": "Connection setup -> cover the terminal connection area",
            "evidence_type": "product_document", "evidence_refs": ["feishu_listing"],
            "boundary": "Fully insulated does not mean heat-shrink sealed or waterproof.",
            "proof_needed": "None", "status": "approved",
        },
        {
            "claim_id": "C6D", "module": "item_highlights", "claim_text": "Organized Storage Case",
            "claim_type": "product_fact", "highlight_class": "benefit_led_feature", "decision_role": "comparison_relevant",
            "scene_task_result": "Workbench storage -> keep connector families separated for selection",
            "evidence_type": "product_document", "evidence_refs": ["feishu_listing"],
            "boundary": "No durability or spill-resistance claim is made for the case.",
            "proof_needed": "None", "status": "approved",
        },
        {
            "claim_id": "C7", "module": "bullet_2", "claim_text": bullets[1],
            "claim_type": "usage_boundary", "scene_task_result": "Workbench selection -> avoid wrong gauge or wrong gender",
            "evidence_type": "review_pattern", "evidence_refs": ["R1K9SBSE44H2B6", "RSDSAW5YFGR7J"],
            "boundary": "User must confirm conductor gauge before crimping.",
            "proof_needed": "Accurate image matrix", "status": "approved",
        },
        {
            "claim_id": "C8", "module": "product_description", "claim_text": "Quick-disconnect spade terminals make components easier to install, test, remove, and replace",
            "claim_type": "scenario_value", "scene_task_result": "Maintenance -> remove and replace a compatible component without cutting wire",
            "evidence_type": "review_direct", "evidence_refs": ["R3BF53Z293I0ZY", "R3GCAQJZXPUBXI"],
            "boundary": "Does not claim unlimited mating cycles.",
            "proof_needed": "None for task narrative", "status": "approved",
        },
    ]
    return {
        "product_asin": asin, "generation_mode": "voc_enhanced_optimization",
        "listing_language": "en", "target_marketplace": "amazon.com",
        "title": {"text": title, "char_count": len(title), "structure": "brand + pack + category + gauge + gender", "keywords_embedded": ["nylon spade connectors", "22-10 AWG", "male female"], "cdq_checks": {"no_keyword_stuffing": True, "no_promo_words": True, "no_unsupported_claim": True}},
        "item_highlights": {"text": highlights, "char_count": len(highlights), "phrases": [part.strip() for part in highlights.split(",")], "coverage": "benefit-led selection, connector structure, insulation, organized storage"},
        "bullet_points": {"bullets": bullets, "char_counts": [len(item) for item in bullets], "structure_notes": "B1 package, B2 selection, B3 process, B4 scenarios, B5 boundary"},
        "product_description": {"text": description, "char_count": len(description), "paragraph_count": 3, "scenes_covered": ["automotive service", "appliance repair", "trailer wiring", "workbench inventory"]},
        "search_terms": {
            "text": search_terms,
            "byte_count": len(search_terms.encode("utf-8")),
            "phrases": ["blade receptacle", "solderless", "car audio", "speaker", "fuse block"],
            "coverage": "category, gender, task, scenario",
        },
        "keyword_layers": {"layer1_title": ["nylon spade connectors", "22-10 AWG"], "layer2_highlights": ["color coded", "quick disconnect", "fully insulated", "storage case"], "layer3_bullets": ["male female", "automotive", "appliance", "trailer"], "layer4_search_terms": ["blade receptacle", "solderless", "car audio", "fuse block"]},
        "claim_ledger": claims,
        "verified_facts": {
            "total_pieces": total_pieces,
            "male_total": male_total,
            "female_total": female_total,
            "required_decision_fields": ["mating_tab_width", "mating_tab_thickness"],
            "verified_decision_fields": {},
            "components": [
                {"label": "red 22-16 AWG", "male": red["male"], "female": red["female"]},
                {"label": "blue 16-14 AWG", "male": blue["male"], "female": blue["female"]},
                {"label": "yellow 12-10 AWG", "male": yellow["male"], "female": yellow["female"]},
            ],
        },
        "voc_anchors": {"title": ["RSDSAW5YFGR7J"], "item_highlights": ["R1TNOLDEAG1PEJ", "R3QK9KR7OZZI9L"], "bullet_points": ["R3BF53Z293I0ZY", "R2GCJVIZ7C0I0W", "R34OM7W3CH8MWQ", "R2PNNGGVVEKT8W"]},
        "compliance_report": {"violations": [], "warnings": ["Verify B0G34JWG2W pack facts before publish", "Tinned copper, corrosion resistance, heat resistance, current rating, and waterproof claims are excluded pending proof", "Measure and publish mating-tab width and thickness before making compatibility claims"], "recommendations": ["Add verified crimper compatibility after testing", "Use the child-specific quantity split in image 2 and bullet 1", "Add verified mating-tab dimensions to the specification image"]},
    }


def _build_development_plan():
    return {
        "analysis_intent": "both",
        "opportunity_routing": [
            {"finding": "Selection and crimp guidance gap", "route": "existing_listing", "reason": "Can be answered with gauge, tool, and pull-check content without changing the product."},
            {"finding": "Sleeve/connection failure during repeated disconnection", "route": "current_product_improvement", "reason": "Direct behavior evidence from R34OM7W3CH8MWQ and R2HNK01ZY7NIEQ requires physical validation."},
            {"finding": "Matched crimper uncertainty", "route": "validation_candidate", "reason": "Reviews and Alexa prove a compatibility problem; basket co-purchase does not prove the tool must be bundled."},
            {"finding": "Waterproof expectation", "route": "existing_listing_or_cross_family_guide", "reason": "Evidence supports clearer connector-family routing, not a preconfigured scene bundle."},
        ],
        "product_concepts": [
            {
                "concept_id": "P1", "concept_name": "Service-Cycle Spade Terminal",
                "target_scene": "Components that are disconnected and reconnected during maintenance",
                "job": "Maintain a removable connection without sleeve separation or loss of terminal grip",
                "failure_mode": "Sleeve or crimped connection can separate during repeated disconnection",
                "root_cause_hypothesis": "Sleeve-to-terminal retention, crimp geometry, and female contact retention may not tolerate the applied removal method",
                "product_response": "Develop a retention-controlled terminal and publish a validated disconnection method",
                "evidence": ["R34OM7W3CH8MWQ", "R2HNK01ZY7NIEQ"],
                "proof_needed": "Benchmark sleeve retention, insertion/withdrawal force, and repeated mating cycles across all gauges",
                "status": "concept",
            },
            {
                "concept_id": "P2", "concept_name": "Crimp-Confidence Matched System",
                "target_scene": "First-time or occasional users making insulated-terminal crimps",
                "job": "Use a known-compatible die and terminal combination and verify the finished crimp",
                "failure_mode": "Tool profile, wire preparation, and terminal geometry can produce deformation or pull-out",
                "root_cause_hypothesis": "The system is sold as separate parts without a validated setup window",
                "product_response": "Validate a terminal-to-die compatibility system, then compare guidance-only, optional-tool, and physical-bundle solutions",
                "evidence": ["R1TI2SJFAT8HP3", "R3BF53Z293I0ZY", "basket:B07WMB61J5", "basket:B0BGXDD5Z8"],
                "proof_needed": "Tool-terminal matrix across 22, 18, 16, 14, and 12 AWG with pull-out and deformation observations",
                "status": "concept",
            },
            {
                "concept_id": "P3", "concept_name": "Protected-Environment Connector Routing",
                "target_scene": "Boat, trailer, outdoor, or water-adjacent wiring",
                "job": "Choose a removable insulated connection or a sealed waterproof connection based on the task",
                "failure_mode": "Marine wording is interpreted as waterproof performance",
                "root_cause_hypothesis": "Connector-family boundaries are not visible at selection time",
                "product_response": "Create a cross-family selection guide first; only test a physical kit after direct task evidence exists",
                "evidence": ["R2PNNGGVVEKT8W", "basket:B07Q3JJRY8", "basket:B08HK1Q4F6"],
                "proof_needed": "Confirm environmental ratings and packaging language for each included connector family",
                "status": "concept",
            },
        ],
        "bundle_architecture": [
            {
                "sku_id": "S1", "sku_name": "Crimp Compatibility Validation Candidate",
                "target_scene": "Occasional auto, appliance, and DIY repair",
                "task_chain": "Select gauge -> strip wire -> crimp with matched die -> pull-check -> connect",
                "based_on_concept_ids": ["P2"],
                "included_components": ["mixed nylon spade assortment with ratio TBD", "candidate insulated-terminal crimper/die", "strip-length and die-position card", "practice wire samples"],
                "voc_anchors": ["R1TI2SJFAT8HP3", "R3BF53Z293I0ZY", "basket:B07WMB61J5"],
                "validation_needed": "First prove tool compatibility; then test whether users prefer guidance, optional add-on, or a physical bundle. No bundle approval yet.",
                "evidence_level": "Problem is directly supported; physical bundle demand is not directly supported.",
                "status": "validation_candidate",
            },
            {
                "sku_id": "S2", "sku_name": "Single-Spec Replenishment Candidate",
                "target_scene": "Users who deplete one gauge or gender before the rest of a mixed box",
                "task_chain": "Observe depletion -> identify exhausted gauge/gender -> replenish without rebuying unused stock",
                "based_on_concept_ids": [],
                "included_components": ["single gauge or single gender quantity TBD"],
                "voc_anchors": ["R34OM7W3CH8MWQ", "search:female spade connectors", "catalog:B0G34Q2QWP", "catalog:B0G34QRYGM"],
                "validation_needed": "Collect gauge/gender depletion data and replenishment quantities; search/catalog presence does not establish demand size.",
                "evidence_level": "Cross-source candidate; direct replenishment demand is insufficient.",
                "status": "validation_candidate",
            },
            {
                "sku_id": "S3", "sku_name": "Scene-Specific Connector Box",
                "target_scene": "Automotive, marine, appliance, or maintenance-specific preset assortments",
                "task_chain": "Not defined because no direct preset-kit request was found",
                "based_on_concept_ids": ["P1", "P3"],
                "included_components": ["not defined"],
                "voc_anchors": [],
                "validation_needed": "Obtain direct task-level evidence that users want a preset scene kit and identify exact components and quantities.",
                "evidence_level": "Insufficient evidence; scenes alone do not prove bundle demand.",
                "status": "hold",
            },
        ],
        "prototype_validation_plan": [
            {"test_id": "T1", "task": "Crimp completion", "method": "Test each gauge with the proposed die, inspect deformation and sleeve movement, then compare pull-out behavior with current product and selected competitors", "pass_gate": "Engineering-defined baseline after benchmark; no marketing threshold before approval", "failure_modes": ["wire pull-out", "barrel springback", "sleeve movement", "conductor damage"]},
            {"test_id": "T2", "task": "Repeated disconnection", "method": "Measure insertion/withdrawal behavior and sleeve retention at planned cycle checkpoints while following the proposed disconnection method", "pass_gate": "No sleeve separation or unacceptable grip loss within the approved service profile", "failure_modes": ["sleeve separation", "female grip loss", "wire loosening", "terminal deformation"]},
            {"test_id": "T3", "task": "Electrical boundary", "method": "Temperature-rise and continuity testing across supported wire sizes and approved equipment conditions", "pass_gate": "Meets documented engineering and safety requirements", "failure_modes": ["overheating", "voltage drop", "oxidation", "intermittent contact"]},
            {"test_id": "T4", "task": "Packaging accuracy", "method": "Count male/female/color quantities for every child and verify divider layout against all images and copy", "pass_gate": "Catalog, package, image, and physical count match", "failure_modes": ["wrong count", "wrong gender ratio", "mixed compartments", "220PCS catalog mismatch"]},
            {"test_id": "T5", "task": "User setup", "method": "Observe first-time and experienced users selecting gauge, positioning the tool, crimping, checking, and disconnecting", "pass_gate": "Users complete the task without hidden instruction or unsafe workaround", "failure_modes": ["wrong gauge", "wrong die", "pulling wire to disconnect", "waterproof misunderstanding"]},
        ],
        "recommended_target": {"concept_id": "P2", "sku_id": "S1", "rationale": "Prioritize compatibility validation, not bundle launch. Reviews and Alexa prove the setup problem; basket data only shows separate tool co-purchase."},
        "current_listing_exclusions": [
            "Do not claim matched-crimper compatibility until T1 is complete.",
            "Do not claim improved sleeve retention or mating-cycle life on current inventory.",
            "Do not claim waterproof, heat-shrink sealing, amperage, pull force, wall thickness, alloy grade, or corrosion duration without proof.",
            "Do not use future bundle components in current 120/220/420 package images or copy.",
        ],
        "evidence_boundary": {"review_sample": "24 unique parent review IDs; 75% Vine", "child_attribution": "Most text references 120PCS; 220/420 direct evidence is insufficient", "supplemental": "Basket, search, catalog, Listing, Alexa, and demographics may validate context; they do not independently approve a bundle, ratio, or scene kit"},
    }


def _build_new_product_outputs(plan):
    publish_gates = [
        {
            "gate_id": "G1",
            "gate": "problem_proven",
            "label": "问题成立",
            "status": "passed",
            "evidence": "Reviews and Alexa directly support crimp setup and compatibility failure.",
        },
        {
            "gate_id": "G2",
            "gate": "response_route_selected",
            "label": "回应路线选定",
            "status": "pending",
            "evidence": "Guidance-only, optional tool, and physical bundle routes have not been compared.",
        },
        {
            "gate_id": "G3",
            "gate": "prototype_tested",
            "label": "样品完成测试",
            "status": "blocked",
            "evidence": "T1 crimp matrix, BOM, and component-count validation are incomplete.",
        },
        {
            "gate_id": "G4",
            "gate": "task_test_passed",
            "label": "用户任务测试通过",
            "status": "blocked",
            "evidence": "No observed first-time-user task test has passed yet.",
        },
        {
            "gate_id": "G5",
            "gate": "product_definition_approved",
            "label": "产品定义批准",
            "status": "blocked",
            "evidence": "Component list, assortment ratio, quantity, and claims are not approved.",
        },
    ]
    contract = {
        "development_stage": "concept", "target_id": "S1",
        "publication_status": "blocked_wireframe_only",
        "selection_status": "validation_candidate_not_approved",
        "selected_concept_id": "P2", "selected_sku_id": "S1",
        "conditional_claims": ["matched tool-terminal system", "verified setup window", "practice samples included"],
        "proof_needed": ["T1 crimp matrix", "package economics", "tool documentation", "component count verification"],
        "publish_gates": publish_gates,
        "publish_rule": "Publishable image, A+, and Listing copy generation stays blocked until G1-G5 all pass.",
    }
    image = {
        "contract": contract,
        "generation_status": "wireframe_only",
        "overall_strategy": "Reserve a task-flow wireframe for choose, practice, crimp, check, and repair. Do not commission publishable creative until all publish gates pass.",
        "images": [
            {"image_id": f"image_{i}", "status": "blocked_wireframe", "direction": direction}
            for i, direction in enumerate([
                "Main-image slot reserved until the approved BOM and physical sample exist",
                "Included-components slot reserved until every component has a task-chain reason",
                "Gauge-to-die chart slot blocked until T1 validates the compatibility window",
                "Practice workflow slot blocked until the task test identifies pass/fail examples",
                "Scene slot limited to evidence-backed tasks after the final product route is selected",
                "Boundary slot reserved for verified environment and connector-family limits",
                "Proof slot reserved for approved test evidence; never fill it with assumed numbers",
            ], 1)
        ],
    }
    aplus = {
        "contract": contract,
        "generation_status": "wireframe_only",
        "primary_strategy": "guided_success_after_approval",
        "modules": [
            {"module_id": "module_1", "buyer_question": "What task does the approved product help complete?", "status": "blocked_wireframe"},
            {"module_id": "module_2", "buyer_question": "How are wire, terminal, and tool matched?", "status": "blocked_until_T1"},
            {"module_id": "module_3", "buyer_question": "What must a first-time user practice?", "status": "blocked_until_task_test"},
            {"module_id": "module_4", "buyer_question": "How does the user verify the result?", "status": "blocked_until_T1"},
            {"module_id": "module_5", "buyer_question": "What are the environment and connector-family boundaries?", "status": "blocked_until_product_definition"},
        ],
    }
    listing = {
        "contract": contract,
        "generation_status": "blocked",
        "blocked_reason": "The response route, prototype, user task test, and final product definition are not approved.",
        "publishable_copy": None,
        "content_allocator_wireframe": [
            "Title: exact approved product type, wire range, and verified contents",
            "Highlight: approved system role without unverified compatibility claims",
            "Bullet 1: exact BOM and quantity",
            "Bullet 2: validated selection and tool-matching window",
            "Bullet 3: validated task workflow and result check",
            "Bullet 4: evidence-backed use scenes and maintenance role",
            "Bullet 5: verified environment, safety, and connector-family boundaries",
        ],
    }
    return contract, image, aplus, listing


def _simple_html(markdown_text: str):
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>盒装尼龙铲型 VOC 校正版</title><style>
body{{margin:0;background:#f4f6f8;color:#1f2933;font-family:Arial,'Microsoft YaHei',sans-serif;line-height:1.65}}
main{{max-width:1120px;margin:24px auto;background:#fff;padding:40px 52px;border:1px solid #d8dee6}}
pre{{white-space:pre-wrap;word-wrap:break-word;font:15px/1.7 Arial,'Microsoft YaHei',sans-serif;margin:0}}
@media(max-width:720px){{main{{margin:0;padding:20px;border:0}}pre{{font-size:14px}}}}
</style></head><body><main><pre>{html.escape(markdown_text)}</pre></main></body></html>"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    checkpoint_dir = output_dir / "tagging_checkpoints"
    supplemental = json.loads((output_dir / "supplemental_evidence.json").read_text(encoding="utf-8"))
    reviews = _load_checkpoints(checkpoint_dir)
    evidence, own, _ = _build_evidence(reviews, supplemental)

    _write_json(output_dir / "target_voc_evidence.json", evidence)
    _write_json(output_dir / "product_fact_ledger.json", {
        "variant_specs": evidence["variant_specs"],
        "claim_status": [
            {"claim": "22-10 AWG in three color ranges", "status": "approved", "evidence": ["feishu_listing", "direct_reviews"]},
            {"claim": "tinned copper core", "status": "pending_substantiation", "evidence": ["current_listing", "buyer_statement"], "proof_needed": "material specification"},
            {"claim": "corrosion resistance", "status": "conditional", "evidence": ["current_listing", "buyer_expectation"], "proof_needed": "coating/material and corrosion test"},
            {"claim": "heat resistance", "status": "pending_substantiation", "evidence": ["current_listing"], "proof_needed": "temperature rating"},
            {"claim": "waterproof", "status": "rejected_for_current_product", "evidence": ["R2PNNGGVVEKT8W"]},
            {"claim": "universal secure crimp", "status": "rejected_as_absolute", "evidence": ["R1TI2SJFAT8HP3", "R2HNK01ZY7NIEQ"]},
        ],
    })

    report = _build_report(evidence, own)
    report_path = output_dir / "深度洞察报告_盒装尼龙铲型父体_校正版.md"
    report_path.write_text(report, encoding="utf-8")
    (output_dir / "深度洞察报告_盒装尼龙铲型父体_校正版.html").write_text(
        _simple_html(report), encoding="utf-8"
    )
    ai_reference_source = output_dir.parent / "vox_report_nylon_spade_2026-07-21.md"
    ai_reference_name = "AI长报告_仅供参考_未按本品竞品分层.md"
    if ai_reference_source.exists():
        shutil.copy2(ai_reference_source, output_dir / ai_reference_name)

    now = datetime.now().isoformat(timespec="seconds")
    image_data = _build_image_brief()
    image_brief = parse_image_brief(image_data, product_asin=image_data["product_asin"], generated_at=now)
    save_image_brief(image_brief, output_dir / "image_strategy_brief.json")
    _write_json(output_dir / "image_strategy_integrity.json", run_brief_integrity_check(image_brief))

    aplus_data = _build_aplus_plan()
    aplus_plan = parse_aplus_plan(aplus_data, product_asin=aplus_data["product_asin"], generated_at=now)
    save_aplus_plan(aplus_plan, output_dir / "aplus_content_plan.json")

    specs = _variant_specs()
    variant_outputs = {}
    variant_integrity = {}
    for asin, spec in specs.items():
        payload = _listing_payload(asin, spec["variant"], spec)
        listing = parse_listing_copy(payload, product_asin=asin, generated_at=now)
        variant_outputs[asin] = payload
        integrity = run_copy_integrity_check(listing)
        variant_integrity[asin] = integrity
        if not integrity["passed"]:
            failed = [item for item in integrity["checks"] if item["status"] == "FAIL"]
            raise ValueError(f"Listing integrity failed for {asin}: {failed}")
        if asin == PRIMARY_ASIN:
            save_listing_copy(listing, output_dir / "listing_copy.json")
            save_listing_copy_markdown(listing, output_dir / "listing_copy.md")
            _write_json(output_dir / "listing_copy_integrity.json", integrity)
    _write_json(output_dir / "listing_copy_variants.json", {"variants": variant_outputs})
    _write_json(output_dir / "listing_copy_variant_integrity.json", variant_integrity)

    development = _build_development_plan()
    save_product_development_outputs(development, output_dir)
    _write_json(output_dir / "product_development_integrity.json", run_plan_integrity_check(development))

    contract, new_image, new_aplus, new_listing = _build_new_product_outputs(development)
    _write_json(output_dir / "new_product_generation_contract.json", contract)
    _write_json(output_dir / "new_product_image_strategy_brief.json", new_image)
    _write_json(output_dir / "new_product_aplus_content_plan.json", new_aplus)
    _write_json(output_dir / "new_product_listing_copy.json", new_listing)

    manifest = {
        "authoritative_report": report_path.name,
        "evidence": ["target_voc_evidence.json", "product_fact_ledger.json"],
        "current_listing_outputs": ["image_strategy_brief.json", "aplus_content_plan.json", "listing_copy.json", "listing_copy.md", "listing_copy_variants.json", "listing_copy_variant_integrity.json"],
        "development_outputs": ["product_development_brief.json", "bundle_architecture.json", "prototype_validation_plan.json", "new_product_generation_contract.json", "new_product_image_strategy_brief.json", "new_product_aplus_content_plan.json", "new_product_listing_copy.json"],
        "superseded_or_reference_only": ["分析洞察报告_评论数据库_尼龙铲型.md", ai_reference_name],
    }
    _write_json(output_dir / "deliverable_manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
