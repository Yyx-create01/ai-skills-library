# `analysis_findings.json` Schema — 下游契约

`analysis_findings.json` 是 review-analyzer V2 产出的机器可读 SSOT（Single Source of Truth）。下游 Skill（listing 文案、做图、产品组套）直接消费此文件。所有数字来自全量打标 CSV，所有引文带 review_id。

```jsonc
{
  "meta": {
    "version": "v2",
    "asin": "B09XYZ123",
    "product_name": "产品名称",
    "data_pulled": "YYYY-MM-DD",
    "status": "PASS | DEGRADED | FAIL",
    "readiness": {
      "total_reviews": 0,
      "tagged_reviews": 0,
      "negative_reviews": 0,
      "tag_success_rate": "X%",
      "verdict": "PASS"
    },
    "tag_source": "AI打标 YYYY-MM-DD",
    "next_action": "...",
    "method": "防幻觉: 频次=全量打标CSV聚合; 原话=带review_id采样; AI不生产数字"
  },

  "degradation_note": "缺失哪些数据 → 哪些结论降级",

  // ---- synthesis layer ----
  "core_thesis": "用户买的不是X，而是Y",
  "task_chain": [{"stage": "1 阶段名", "judges": "...", "invisible": "...", "fail": "..."}],
  "quadrant_2x2": {
    "judgeable_success": {"name": "成功基线", "desc": "..."},
    "judgeable_fail": {"name": "边界错配", "desc": "..."},
    "unjudgeable_success": {"name": "表达机会", "desc": "..."},
    "unjudgeable_fail": {"name": "核心风险", "desc": "..."}
  },

  "coverage_ledger": {
    "total": 0, "tagged": 0, "failed": 0,
    "by_star": {"★5": 0, "★4": 0, "★3": 0, "★2": 0, "★1": 0},
    "sentiment_split": {"正面": 0, "中性": 0, "负面": 0},
    "gaps": ["低信度维度列表"]
  },

  // ---- pain themes ----
  "pain_themes": [{
    "id": "P1",
    "theme": "痛点名称",
    "count": 0,
    "share_total": "X%",
    "share_negative": "X%",
    "severity": "致命 | 严重 | 一般 | 轻微",
    "severity_score": 5,
    "frequency_pct": 15.8,
    "need_tier": "basic | performance | excitement",
    "priority_score": 20.0,
    "quadrant": "critical_mass | silent_killer | market_signal | noise",
    "task_failure_lens": {
      "stage": "任务链阶段",
      "judgeable_before_buy": false,
      "failure_reversible": false
    },
    "universal": true,
    "recency_flag": "仍活跃 | 疑似已修",
    "root_cause": "根源分析",
    "attribution": "产品设计缺陷 | 质量控制 | 预期管理 | 物流 | 使用不当",
    "quotes": [{"id": "R...", "star": "★1", "text": "verbatim", "boundary": "不证明什么"}],
    "maps_to": {"product": "...", "listing": "...", "image": "..."}
  }],

  // ---- selling points ----
  "selling_points": [{
    "id": "S1",
    "point": "卖点名称",
    "share_positive": "X%",
    "expectation_gap": "无明显落差 | 有落差: ...",
    "quotes": [{"id": "R...", "star": "★5", "text": "verbatim"}]
  }],

  // ---- personas (task-role focused) ----
  "personas": [{
    "role": "任务角色名",
    "positioning": "一句话定位",
    "task": "核心任务 (JTBD)",
    "core_need": "核心诉求",
    "sample_share": "X%",
    "evidence_level": "inferred | text-supported | image-supported",
    "quotes": [{"id": "R...", "star": "★4", "text": "verbatim"}]
  }],

  // ---- scenes ----
  "scenes": [{
    "scene": "场景名",
    "review_count": 0,
    "share_total_reviews_pct": 0.0,
    "share_identified_scenes_pct": 0.0,
    "average_rating": 0.0,
    "negative_share_within_scene_pct": 0.0,
    "pain_coverage_within_scene_pct": 0.0,
    "top_tasks": [{"task": "动词+对象+情境", "count": 0, "share_within_scene_pct": 0.0}],
    "pain_points": [{
      "pain": "场景内痛点",
      "count": 0,
      "share_within_scene_pct": 0.0,
      "top_details": [{"detail": "失败细节", "count": 0}],
      "review_ids": ["R..."],
      "quotes": [{"id": "R...", "star": "★2", "text": "verbatim"}],
      "behavior_chains": [{"review_id": "R...", "constraint": "约束", "action": "行为", "result": "结果"}]
    }],
    "quotes": [{"id": "R...", "star": "★4", "text": "verbatim"}]
  }],

  "scene_analysis": {
    "total_reviews": 0,
    "identified_scene_reviews": 0,
    "scene_coverage_pct": 0.0,
    "unidentified_scene_reviews": 0,
    "unidentified_scene_share_pct": 0.0,
    "methodology": {
      "scene_assignment": "one primary scene per review",
      "pain_counting": "multi-label"
    },
    "scenes": [],
    "cross_scene_pain_matrix": []
  },

  // ---- optional future-product branch ----
  "product_development": {
    "recommended_target": {"concept_id": "P1", "sku_id": "S1"},
    "opportunity_routing": [],
    "product_concepts": [],
    "bundle_architecture": [],
    "prototype_validation_plan": [],
    "current_listing_exclusions": []
  },
  "new_product_generation_contract": {
    "development_stage": "concept | prototype | validated",
    "publication_status": "draft_unvalidated | publish_candidate",
    "selected_target": {"target_id": "P1 or S1"}
  },
  "new_product_outputs": {
    "image_strategy": "new_product_image_strategy_brief.json",
    "aplus_plan": "new_product_aplus_content_plan.json",
    "listing_copy": "new_product_listing_copy.json"
  },

  // ---- optional supplemental evidence, separated from VOC ----
  "supplemental_evidence": {
    "policy": {
      "mode": "semantic_only | contextual_validation",
      "source_separation": "does not change VOC review frequencies"
    },
    "basket_behavior": {"pairs": []},
    "brand_demographics": {"segments": []},
    "search_query_semantics": {"terms": []},
    "search_catalog_context": {"products": []}
  },

  // ---- JTBD ----
  "jtbd": [{
    "job_id": "J1",
    "job_statement": "动词+对象+情境",
    "job_type": "功能型 | 情感型 | 社交型",
    "completion": "完全满足 X% | 部分满足 X% | 未满足 X%",
    "alternatives": ["替代方案"],
    "quotes": [{"id": "R...", "star": "★3", "text": "verbatim"}]
  }],

  // ---- downstream tables ----
  "operations_visual": [{
    "scene": "场景",
    "must_show": "必须特写什么",
    "must_prove": "要证明什么",
    "do_not_overpromise": "不要过度承诺什么"
  }],
  "product_definition": [{
    "failure": "已验证失败",
    "define": "产品定义问题",
    "boundary": "评论能/不能定什么",
    "next": "下一阶段判断"
  }],

  "pending_substantiation": [{
    "claim": "待证实宣称",
    "need": "需要的证据",
    "from": "PO | 测试报告 | 材质证书"
  }],

  "downstream_handoff": {
    "to_listing": "文案要点",
    "to_image": "做图要点",
    "to_bundle": "组套要点"
  }
}
```

## Field Rules

- `pain_themes[].quotes[].id` 是强制字段；无 ID 的引文禁止出现
- `meta.status` 必须反映状态门判定
- `universal: true` 仅当痛点跨所有主要品牌出现
- 所有 share 百分比标注为"风险浓度"而非"市场占比"
- `task_failure_lens.judgeable_before_buy` 决定该痛点归产品修还是页面表达
- L2 字段（`pending_substantiation`）在下单前为占位，PO 回填后更新
- 下游 Skill 应将此文件视为只读真源，不得重新推导数字
