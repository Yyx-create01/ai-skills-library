# `voc_findings.json` schema — the downstream contract

`voc_findings.json` is the **single source of truth** the three downstream skills (bundle / listing / image) read. Keep numbers identical to the md/html. Every count traces to a DB query; every quote carries a review-id.

```jsonc
{
  "meta": {
    "version": "v2",
    "category": "<category>", "segment": "<segment>",
    "source_table": "<feishu base+table>",
    "data_pulled": "YYYY-MM-DD",
    "status": "PASS | DEGRADED | FAIL",        // Phase-0 readiness gate + reconcile result
    "readiness": {"total_rows":0,"negatives":0,"verdict":"PASS|DEGRADED|FAIL","blockers":["missing field / sample too small / mixed identity"]},
    "tag_source": "人工标注 | AI预标 YYYY-MM-DD (pilot/tagcheck N rows) | mixed",
    "tag_backfill": {"field":"问题大类","coverage_before":"0/0%","coverage_after":"0/0%","remaining_empty":0,"plan_files":["..."],"safety":"fill-empty only; no overwrites"},
    "next_action": "open report / fill L2 after PO / fix data & re-run / re-pull (data older than 45d)",
    "method": "防幻觉: 频次=DB聚合(全N条); 原话=有界采样带review_id; recency=本地分桶; AI不生产数字",
    "amazon_playbook_alignment": "Rufus/COSMO, Customers-say aspect, 退货费, claim合规, recency"
  },

  "structure_note": "L1=现在定稿(喂组套) | L2=下单后回填(喂listing/做图)",

  // ---- synthesis layer (lead the report; product-thinking) ----
  "degradation_note": "缺哪些证据(Q&A/目标ASIN完整图/A+/视频/竞品页面图)→页面表达类结论降级为方向",
  "core_thesis": "买家到底在买什么(如'不是钳子,是不可逆安装结果'); 核心风险=结果买前看不见、失败不可逆",
  "task_chain": [{"stage":"1 买前判断","judges":"...","invisible":"...","fail":"..."}],   // 阶段数按产品拆，常见 6-8 段（非固定 6）
  "quadrant_2x2": {"axis":"买前能否判断 × 结果是否成功(比例=风险热度非市场占比)",
    "judgeable_success":{"name":"成功基线","desc":"...","pm":"..."},
    "judgeable_fail":{"name":"边界错配","desc":"...","pm":"..."},
    "unjudgeable_success":{"name":"表达机会","desc":"...","pm":"..."},
    "unjudgeable_fail":{"name":"核心风险(主战场)","desc":"...","pm":"..."}},

  "cleaning_audit": {
    "total_rows": 0, "star_reconcile": "Σ=total ✓", "image_rows": 0, "distinct_asins": "",
    "dedup_note": "如实说明去重/空值/CLI限制", "denominator_note": "痛点%给占全量与占负面两口径; 标签命中率=风险浓度非购买人群占比"
  },
  "coverage_ledger": {
    "by_star": {"★5":0,"★4":0,"★3":0,"★2":0,"★1":0},
    "by_problem_category": {"...":0}, "by_brand": {"...":0},
    "sentiment_split": {"正面(★4-5)":0,"中(★3)":0,"负面(★1-2)":0},
    "gaps": ["untagged / under-tagged stated explicitly"],
    "qualitative_sample": {"negatives_read":0,"positives_read":0,"image_negatives_read":0,"selection":"Helpful Top-N, id-traced"}
  },

  // ---- L1: lock now, feeds bundle ----
  "pain_themes": [{
    "id":"P1", "theme":"...", "title":"...",   // title = theme 的同义字段，两者必须同时存在且同值（2026-06-12 起；存量产物曾各用一个，咬过下游脚本）
    "count":0, "share_total":"x.x%",           // 该主题"问题大类"DB 全量聚合条数/占比 — 必填，组套决策表的规模列消费它
    "low_star_count":0, "share_low_star":"x.x%", // 低星(★1-3)条数/占低星比 — 必填
    "severity":"高/中高/中 (+deal-killer/退货 if so)",
    "universal": true,                       // 跨全部主竞品? (true=最安全主张)
    "scope":"[DB全量] 'kw' Nc  /  [采样]",     // 数据来源标注
    "recency":"近12月X%/近6月Y → [仍活跃]或[疑似已修]；多个关键词用分号分隔，禁用竖线|（会撑破下游 markdown 表格）",
    "brands_most":["Brand(n)"], "aspect":"Quality/Durability/Functionality/Ease/Value",
    "task":"用户要完成的任务", "stage":"任务链阶段#", "irreversible":"不可逆后果", "buy_time_invisible":true,
    "quotes":[{"id":"R...","star":"★1","brand":"...","img":true,"text":"verbatim"}],
    "evidence_boundary":"这条证据不证明什么(防过度解读)",
    "maps_to":{"bundle":"工程化对策(标[需工厂确认]或低风险组合层)","listing":"卖点表达","image":"视觉证明"},
    "subthemes":[{                           // Phase 7 痛点细分（按需；只在该痛点被细分后存在，additive）
      "code":"D1/S1/U1/L1...", "name":"机理子类中文名",
      "count":0, "share_of_pain":"x.x%", "low_star_count":0,  // count 合计必须==该痛点 count
      "attribution":"哪里的问题(产品结构/材料 | 锚固机理/承重 | 规格表达/Listing | 安装预期/使用体验 | 制造一致性/QC | 夸大/虚假宣传)",
      "downstream":"下游动作(由 attribution 路由，见 SKILL.md Phase 7 映射表)",
      "top_asins":[["asin",0]], "top_brands":[["brand",0]],
      "quotes":[{"id":"R...","star":"★1","brand":"...","asin":"...","text":"verbatim","boundary":"不证明什么"}]
    }]
  }],
  "purchase_drivers":[{"id":"D1","driver":"...","aspect":"...","success_condition":"在什么条件下成功","quotes":[{"id":"...","star":"...","text":"..."}]}],
  "claim_gaps":[{"claim":"竞品宣称","reality":"VOC实际","evidence":["review_id"]}],
  "scenes":[{"scene":"...","kw":"tarp","scope":"[DB] N","weight":"极高/高/中"}],
  "task_role_personas":{"note":"拒编年龄性别; 只给任务角色","roles":[{"role":"...","evidence_level":"inferred|image-supported","evidence":["review_id"],"task":"...","unjudge":"买前不可判断什么","loss":"..."}]},
  "brand_defect_map":{"Brand":{"total":0,"neg_rate":"...","top_pains":["..."],"note":"..."}},
  "per_asin":{"weakest_targets":[{"asin":"...","brand":"...","reviews":0,"pos":"%","ux_neg":"%","verdict":"最该打/避开"}],"mid":[],"avoid_headon":[]},
  "asin_subclass_matrix":{"P1":{"<asin>":{"D1":0,"D2":0}},"P2":{},"P3":{},"P4":{}},  // Phase 7（按需）：每个被细分痛点的 Top ASIN × 子类计数；格子数必须==classified 重算
  "return_drivers":{"note":"FBA退货费+frequently-returned标","explicit_refund_mentions":0,"deal_killer_return_pains":["..."],"evidence":["review_id"]},
  "buyer_questions":[{"q":"Will it rust outdoors?","answer_with":"P1→...","rufus_critical":true}],
  "aspect_map":{"Quality":{"neg":["P.."],"pos":["D.."]}, "Durability":{}, "Functionality":{}, "Ease of use":{}, "Value for money":{}},
  "universal_vs_brand":{"universal_safe_wedges":["P1","P4"],"note":"低供应风险+通用=首选头条"},

  // ---- synthesized handoff tables (feed image & bundle) ----
  "operations_visual":{"note":"逐场景: 拍什么/要证明什么/不要过度承诺什么(给做图)","items":[{"scene":"...","show":"...","close_up":"必须特写","prove":"要证明的点","not_overpromise":"不要过度承诺","asset":"main/secondary/A+/video"}]},
  "persona_scene_cards":{                     // 做图人群画像层(additive)——深化 task_role_personas+operations_visual+scenes; image skill 直接消费
    "note":"每卡=一个人群×场景; 差评三层读法(用户说的=症状 → 什么场景 → 真正要的需求)还原; 拒编年龄性别, 身份/动机标[推断]; 只产画像不出文案(headline/subhead/构图归 image skill)",
    "cards":[{
      "persona":"人群(任务角色)", "scale":"评论命中Nc/低星Mc [关键词组·相对量非精确计数]", "evidence_level":"image-supported | text-supported | inferred",
      "scene_restore":"场景还原: 谁、在什么情境下拿出工具、做什么活、然后写下这条评论",
      "identity_motivation":"身份/动机[推断]: 专业/爱好 · 谋生/DIY · 批量/偶尔",
      "job":"真正的任务(JTBD): 雇这个工具完成什么",
      "pain_now":[{"maps_to":"P1-Q5 / D2 ...", "desc":"现状最不爽", "quotes":[{"id":"R...","star":"★1","brand":"...","text":"verbatim 单句"}]}],
      "perfect_picture":["完美的样子→购买点画面清单(做图照着画): 成品量级 / 环境 / 道具 / 必须特写 / 条件化标注"],
      "boundary":"证据边界 + 不过度承诺(如户外避 rust)"
    }]
  },
  "product_definition":{"note":"失败→产品定义问题(给组套/下一阶段)","items":[{"failure":"已验证失败","define":"产品定义","evidence":["P..."],"boundary":"评论能/不能定什么","next":"下一阶段判断"}]},
  "next_stage_questions":["产品定义要判断…","运营表达要判断…","证据要补…"],

  // ---- L2: fill after PO real specs ----
  "image_evidence":{"note":"含图片=true负面真实缺陷实拍URL,供做图对比","items":[{"id":"R...","brand":"...","pain":"P1","img":"https://m.media-amazon.com/images/I/....jpg","boundary":"这张图不证明什么"}]},
  "pending_substantiation":{"note":"强宣称须实证+视频,禁绝对化未证词","claims":[{"claim":"Stainless/Rustproof","need":"材质证书+盐雾/户外实测+对比图","from":"PO材质参数"}]},

  "downstream_handoff":{
    "to_bundle_skill1":"通用低风险硬楔子=首选头条; 结构差异化[需工厂确认]; 主攻/避开哪些ASIN; return_drivers必修; drivers基线",
    "to_listing_skill2":"标题场景锚; 五点逐条打痛点+答buyer_questions; aspect_map赢Customers-say标; claim_gaps证明型语气; pending_substantiation下单回填",
    "to_image_skill3":"证明型视觉优先,用image_evidence实拍做对比; 主图卖点排序=top痛点; 场景图按scenes权重"
  }
}
```

## Field rules
- `pain_themes[]` must carry **both** `theme` and `title` (same value) plus the four count fields (`count/share_total/low_star_count/share_low_star`, DB-aggregated; names follow the deployed drywall/toggle v2 findings). History: drywall/toggle runs emitted `title`+counts only, molly emitted `theme` without counts — the split broke `the downstream bundle skill's decision-table script`. The superset is now mandatory.
- `pain_themes[].scope` must carry `[DB全量]` or `[采样]`; `recency` must carry a flag.
- No `|` characters inside any string field value (`recency`, `scope`, `theme`…) — downstream scripts render these into markdown tables; use `;` instead (2026-06-12 molly lesson).
- `quotes[].id` is required; an item with no quotes/ids cannot be a "finding". `quotes[].text` is the **specific sentence/clause** supporting this finding, not the whole review.
- `meta.status` must reflect the Phase-0 readiness gate; DEGRADED/FAIL runs keep the field honest — downstream skills refuse to build on FAIL.
- `universal:true` only if the pain appears across all major brands (not one).
- `per_asin` satisfaction comes from `group2 ASIN 问题大类`, not estimated.
- L2 sections (`pending_substantiation`, spec-dependent claims) stay as placeholders until the PO provides real numbers.
- Downstream skills MUST treat this file as read-only truth and never re-derive counts.
- **Phase 7 enrichment is additive only.** `pain_themes[].subthemes[]`, top-level `asin_subclass_matrix`, and `meta.subtheme_enrichment` are added when a pain is deep-dived; they NEVER delete or alter any existing key. Σ(subthemes[].count) must equal that pain's `count`; every `subthemes[].downstream` is routed from its `attribution` per the SKILL.md Phase 7 table; matrix cells must equal a recompute from `{pain}-classified.json`. A pre-edit backup diff must show only additions (original keys byte-identical).
- **`persona_scene_cards` is additive (做图人群画像层).** 深化 `task_role_personas` + `operations_visual` + `scenes`；never delete/alter them. Each card = one persona×scene, 用差评三层读法还原(用户说的=症状 → 什么场景 → 真正要的需求). `pain_now[].quotes[].id` 必填(id-traced，禁造句)；`scale` 标相对量(关键词组命中数，非精确计数)；拒编年龄性别，`identity_motivation` 标 `[推断]`. **只产人群画像，不出文案/构图**(headline/subhead/layout 归 image skill). 最大人群即使下游做图要避开(如户外 rust)也忠实保留，用 `boundary` 标边界.
