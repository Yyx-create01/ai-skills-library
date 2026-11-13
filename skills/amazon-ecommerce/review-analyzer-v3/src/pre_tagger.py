"""
Python 预打标模块 — 规则预标 ~60% 字段，AI 只处理需要语义理解的 ~40%

原则: 宁可标"未提及"也不猜错。高置信度才填值，低置信度留给 AI。
"""

import re
from typing import List, Dict, Optional


# ==================== 规则库 ====================

# 星级 → 情感映射
STAR_TO_SENTIMENT = {
    5: "强烈推荐", 4: "推荐", 3: "中立", 2: "不推荐", 1: "强烈不推荐",
}

# 场景关键词
SCENE_PATTERNS = [
    (r"\b(truck|jeep|motorcycle|car\s?audio|dash|engine\s?bay|headlight|taillight|trailer|automotive|vehicle|driving)\b", "开车"),
    (r"\b(boat|marine|sail|outdoor|camping|tarp|canvas|awning)\b", "户外"),
    (r"\b(home|house|garage|basement|kitchen|dryer|washer|fridge|appliance)\b", "家用"),
    (r"\b(office|desk|computer|server|network|cable\s?management)\b", "办公"),
    (r"\b(speaker|audio|stereo|amplifier|subwoofer|arcade|gaming)\b", "家用"),
]

# 竞品品牌
COMPETITOR_BRANDS = [
    "Gardner Bender", "3M", "AMP", "Tyco", "Klein", "Molex",
    "Thomas", "Betts", "Sta-Kon", "Ticonn", "Wirefy",
    "Ace Hardware", "Home Depot", "Lowes",
]

# 购买角色
PURCHASE_ROLE_PATTERNS = [
    (r"\b(bought|buy|purchased).*?(for|gift|husband|wife|son|daughter|dad|mom|friend)\b", "礼物"),
    (r"\b(for my|for the|on my|in my|installed in|wired my)\b", "自用"),
    (r"\b(business|shop|company|customer|client|commercial)\b", "商用"),
]

# 对象拆分
OBJECT_PATTERNS = [
    (r"\b(crimp|terminal|connector|spade|metal|brass|copper|insulation|sleeve|barrel|ferrule)\b", "耗材(配件)"),
    (r"\b(box|case|container|package|packaging|lid|latch|divider|compartment)\b", "说明书(包装)"),
    (r"\b(instruction|manual|guide|direction|diagram|label|marking|print)\b", "说明书(包装)"),
    (r"\b(listing|description|title|photo|picture|image|advertised|claims?|says)\b", "Listing页面宣称"),
    (r"\b(fit|compatible|works? with|doesn'?t fit|too (big|small|tight|loose)|wrong size)\b", "使用边界(兼容性)"),
    (r"\b(tool|crimper|plier|ratchet|press)\b", "工具本体"),
]

# 购买触发 — "为什么在这个时刻买"（与购买角色互补：角色=买给谁，触发=为什么是现在）
PURCHASE_TRIGGER_PATTERNS = [
    # 替换旧品
    (r"\b(replaced? (my|the|an?)\b|replacement for|upgrad(e|ing|ed) from|old one (broke|died|stopped|gave|wore)|"
     r"之前的.{0,5}(坏了|不行了|丢了|坏了)|换(了|个)新|替代.{0,3}(旧的|老的)|升级.{0,3}旧)",
     "替换旧品"),
    # 首次需求
    (r"\b(first time (buying|using|trying)|just (moved|started|got|began)|new (house|apartment|baby|job|hobby|project)|"
     r"刚开始.{0,5}(用|买|尝试)|第一次.{0,3}(买|用)|新手|入门|初学)",
     "首次需求"),
    # 礼物（与购买角色"礼物"互补：这里聚焦"送给谁"的具体场景）
    (r"\b(gift (for|to)|bought (this|it|these|them) (for|as).{0,15}(husband|wife|son|daughter|dad|mom|father|mother|"
     r"friend|boyfriend|girlfriend|kid|child|brother|sister|grandma|grandpa)|birthday|christmas|mother'?s day|"
     r"father'?s day|valentine|anniversary|holiday gift|"
     r"送给.{0,5}(老公|老婆|儿子|女儿|爸爸|妈妈|朋友|孩子|男朋友|女朋友)|礼物|生日礼物|圣诞礼物|过节)",
     "礼物"),
    # 竞品不满切换
    (r"\b(returned (the|a|my) .{0,20}(and|to) (got|bought|tried|ordered|picked|switched)|"
     r"switched (from|away)|比.{0,5}(XX|别的|其他|另一).{0,5}(好用|强|好|耐用|便宜|靠谱)|"
     r"(tried|used to use|was using) .{0,10}(but|and).{0,10}(switched|changed|this one|this is))",
     "竞品不满切换"),
    # 促销驱动
    (r"\b(on sale|discount|coupon|lightning deal|prime day|black friday|cyber monday|deal of the day|"
     r"clearance| promo |打折|促销|优惠|优惠券|秒杀|活动|降价|特价|白菜价|划算)",
     "促销驱动"),
    # 推荐跟随
    (r"\b(recommended by|saw (it|this) on|(found|discovered) (it|this) (on|through|from)|"
     r"influencer|youtube|tiktok|instagram|reddit|review (blog|video|channel)|"
     r"博主|网红|小红书|抖音|B站|推荐.{0,5}(买|入|用)|种草|安利|跟风|跟着.{0,5}(买|入))",
     "推荐跟随"),
]

# 职业
JOB_PATTERNS = [
    (r"\b(electrician|electrical|electric|wire|wiring)\b", "电工"),
    (r"\b(mechanic|auto|car|truck|vehicle|diesel)\b", "司机"),
    (r"\b(contractor|builder|carpenter|construction)\b", "体力劳动者"),
    (r"\b(engineer|technician|tech|IT|programmer)\b", "办公室职员"),
    (r"\b(student|college|school)\b", "学生"),
    (r"\b(retired|retiree|senior)\b", "退休人员"),
]

# 服务维度
SERVICE_PATTERNS = {
    "服务_发货速度": [
        (r"\b(fast|quick|rapid)\s*(ship|delivery|arrived|shipping)\b", "快"),
        (r"\b(slow|late|delay|took.*?(week|month|forever))\s*(ship|delivery|arriv)\b", "慢"),
    ],
    "服务_包装质量": [
        (r"\b(broken|shattered|cracked|damaged|crushed)\s*(box|case|container|package)\b", "破损"),
        (r"\b(packaging|package|box|case).*?(good|great|well|nice|sturdy|secure)\b", "完好"),
    ],
    "服务_客服响应": [
        (r"\b(customer\s*service|support|refund|replacement).*?(helpful|responsive|quick|good|great)\b", "及时"),
        (r"\b(customer\s*service|support).*?(ignored|ignoring|no response|never|refused|denied)\b", "迟缓"),
    ],
    "服务_退换货": [
        (r"\b(return|refund|exchange|replace).*?(easy|simple|smooth|no\s*problem|no\s*hassle)\b", "顺畅"),
        (r"\b(return|refund).*?(hard|difficult|impossible|refused|denied|won'?t)\b", "困难"),
    ],
    "服务_保修": [
        (r"\b(warranty|guarantee|life\s*time|lifetime)\b", "有保修"),
    ],
}


def pre_tag(review: Dict) -> Dict[str, str]:
    """对单条评论进行规则预打标。

    Args:
        review: {"review_id": str, "body": str, "title": str, "rating": int}

    Returns:
        预标标签 dict + "_confidence" 字段表示置信度
    """
    rid = review.get("review_id", "")
    title = str(review.get("title", ""))
    body = str(review.get("body", ""))
    rating = review.get("rating", 0)
    text = f"{title} {body}".lower()

    tags = {}
    conf = {}  # per-field confidence: "high" | "medium" | "ai_needed"

    # ---- 星级 → 情感（高置信度） ----
    if rating in STAR_TO_SENTIMENT:
        tags["情感_总体评价"] = STAR_TO_SENTIMENT[rating]
        conf["情感_总体评价"] = "high"

    # ---- 场景 ----
    for pattern, scene in SCENE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            tags["场景_使用场景"] = scene
            conf["场景_使用场景"] = "medium"
            break

    # ---- 竞品 ----
    found_brands = [b for b in COMPETITOR_BRANDS if re.search(re.escape(b), text, re.IGNORECASE)]
    if found_brands:
        tags["竞品_竞品对比"] = "/".join(found_brands[:3])
        conf["竞品_竞品对比"] = "high"
    else:
        tags["竞品_竞品对比"] = "无"
        conf["竞品_竞品对比"] = "high"

    # ---- 购买角色 ----
    for pattern, role in PURCHASE_ROLE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            tags["人群_购买角色"] = role
            conf["人群_购买角色"] = "medium"
            break

    # ---- 购买触发 ----
    for pattern, trigger in PURCHASE_TRIGGER_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            tags["购买触发_触发类型"] = trigger
            conf["购买触发_触发类型"] = "medium"
            break

    # ---- 对象 ----
    for pattern, obj in OBJECT_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            tags["对象_产品对象"] = obj
            conf["对象_产品对象"] = "medium"
            break

    # ---- 职业 ----
    for pattern, job in JOB_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            tags["人群_职业"] = job
            conf["人群_职业"] = "low"  # 低置信度，留给 AI 确认
            break

    # ---- 服务维度 ----
    for field, patterns in SERVICE_PATTERNS.items():
        for pattern, value in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                tags[field] = value
                conf[field] = "medium"
                break

    return {"tags": tags, "confidence": conf}


# ==================== AI 需要的字段 ====================

# 这些字段 Python 搞不定，需要 AI 做语义理解
AI_REQUIRED_FIELDS = {
    "场景_使用场景": "基于原文提取具体任务场景，格式为环境/对象+任务，如拖车线路维修/船舱接线/家庭电器维护；无证据填未提及",
    "功能_满意度": "超出预期/符合预期/低于预期/未提及",
    "功能_具体功能": "用户提到的具体功能点",
    "质量_材质": "优秀/良好/一般/差/未提及",
    "质量_做工": "精细/一般/粗糙/未提及",
    "质量_耐用性": "耐用/一般/易坏/未提及",
    "体验_易用性": "简单/适中/困难/未提及",
    "体验_舒适度": "舒适/一般/不适/未提及",
    "体验_外观设计": "满意/一般/不满意/未提及",
    "体验_价格感知": "超值/合理/偏贵/未提及",
    "复购_复购意愿": "会复购/可能/不会/未提及",
    "任务_核心任务": "用户雇佣产品完成的核心任务",
    "任务_任务完成度": "完全满足/部分满足/未满足/未提及",
}

BEHAVIOR_EVIDENCE_FIELDS = {
    "scene_name": "可聚合的具体任务场景，格式为环境/对象+核心任务；没有证据填未提及",
    "person": "评论明确出现的任务角色；没有证据填未提及",
    "moment": "需求被触发的时刻；没有证据填未提及",
    "environment": "真实使用环境或配合对象；没有证据填未提及",
    "constraint": "时间/空间/工具/规格/兼容性/风险限制；没有证据填未提及",
    "action": "用户实际做了什么，必须是可观察行为；没有证据填未提及",
    "task": "用户真正想取得的进展，使用动词+对象+结果表达；没有证据填未提及",
    "result": "行为后的实际结果或后果；没有证据填未提及",
    "why_chain": "评论直接支持的原因链；不能确认根因时填待验证，不得补造",
    "evidence_quote": "支持上述行为链的最短评论原句，必须逐字来自原文",
    "confidence": "direct/partial/none",
}

# Python 已处理字段（AI 不需要重复）
PYTHON_HANDLED = {
    "情感_总体评价", "竞品_竞品对比",
    "人群_性别", "人群_年龄段", "人群_职业", "人群_购买角色",
    "购买触发_触发类型",
    "对象_产品对象",
    "服务_发货速度", "服务_包装质量", "服务_客服响应",
    "服务_退换货", "服务_保修",
}


def pre_tag_batch(reviews: List[Dict]) -> List[Dict]:
    """批量预打标，返回带 _pre_tags 的评论列表"""
    results = []
    for r in reviews:
        pre = pre_tag(r)
        results.append({
            **r,
            "_pre_tags": pre["tags"],
            "_pre_confidence": pre["confidence"],
        })
    return results


def build_light_prompt(reviews: List[Dict]) -> str:
    """构建轻量级 batch prompt，提取语义标签和独立行为证据链。"""
    import json

    simplified = []
    for r in reviews:
        simplified.append({
            "review_id": r.get("review_id", ""),
            "title": str(r.get("title", ""))[:120],
            "body": str(r.get("body", ""))[:1200],
            "rating": r.get("rating", 0),
            "_prefilled": r.get("_pre_tags", {}),  # Python 已标的给 AI 参考
        })

    reviews_json = json.dumps(simplified, ensure_ascii=False, indent=2)
    ai_fields = json.dumps(AI_REQUIRED_FIELDS, ensure_ascii=False, indent=2)
    behavior_fields = json.dumps(BEHAVIOR_EVIDENCE_FIELDS, ensure_ascii=False, indent=2)

    prompt = f"""你是电商评论分析AI。逐条阅读评论，提取有直接证据的语义标签，并单独还原用户行为证据链。已标注字段(_prefilled)是关键词规则的结果供参考；其中场景只是粗分类，必须根据原文改写为具体任务场景。

# 需要 AI 标注的字段
{ai_fields}

# 行为证据链（独立对象，不放入 tags，不参与标签频次统计）
{behavior_fields}

行为提取规则：
- 观点只是线索：不要把“好用/不好用、方便/不方便”直接当需求。
- 优先还原 person + moment + environment + constraint → action → task → result → why_chain。
- scene_name 与 场景_使用场景 使用同一具体名称，格式为“环境/对象+核心任务”，例如“拖车线路维修”“船舱接线”“家庭电器维护”；不要只写“开车/户外/家用”。
- evidence_quote 必须是评论原文中的连续短句，不能改写。
- 使用稀疏 JSON：tags 中只返回有直接证据的字段，不要输出“未提及/不明/无”；behavior_evidence 同样只返回评论可见字段。
- 完全没有行为线索时，behavior_evidence 只返回 {{"confidence":"none"}}。
- 推断不够形成直接证据时 confidence=partial；有明确原文支持时 confidence=direct。
- why_chain 只写评论能支持的直接机制，无法确定根因时写“待验证”。
- 输出紧凑 JSON，不要为了排版添加多余空格或解释。

# 评论数据（共 {len(reviews)} 条）
{reviews_json}

# 输出
返回纯 JSON 数组。每条输出 review_id、tags 和 behavior_evidence。不要 markdown。

[
  {{{{
    "review_id": "...",
    "tags": {{{{"功能_满意度": "...", "体验_易用性": "..."}}}},
    "behavior_evidence": {{{{
      "scene_name": "...",
      "environment": "...",
      "constraint": "...",
      "action": "...",
      "task": "...",
      "result": "...",
      "why_chain": "...",
      "evidence_quote": "...",
      "confidence": "direct|partial|none"
    }}}}
  }}}}
]"""
    return prompt
