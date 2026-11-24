# Phase 7 — Pain-Point Deep-Dive（痛点机理细分，on-demand）

Open this only when the user asks to drill a specific pain deeper. SKILL.md keeps the trigger + invariants; the full procedure lives here. A runnable reference implementation is `scripts/phase7_report_reference.py`.

**Trigger:** "把 P1/P2/P3 细化", "细分析这几个痛点到底是哪里的问题", "P1 到底哪个产品/哪种缺陷在翻车". The top-level report's one-line-per-pain board is too coarse to drive listing/卖点/做图; this phase turns one pain into mechanism-level, per-ASIN, downstream-routed actions.

**How you run it (single agent — you/Claude do every step):** design the sub-taxonomy → pull the pain's reviews → classify each one → translate → write the reports → enrich the SSOT → QC, all yourself. One hard rule: **pre-pull the pain's reviews to a local JSON first** (via `voc_query.py`), then classify/translate by reading that stored JSON — so every verdict traces to a saved row, never to memory.

## Per pain `Pn`, run these 7 steps

1. **Pre-pull:** export every review of that pain (filter `问题大类 == <category>`) to `outputs/{segment}/_work/{pain}-full.json` (rid/id/brand/asin/star/theme/helpful/title/body), using `voc_query.py`'s record-list access. Record the baseline (total, low-star, theme/brand/top-ASIN counts) — this is the QC truth.
2. **Design a mechanism sub-taxonomy:** ~6 codes, **mutually exclusive + exhaustive**, named by the *failure mechanism / where-the-problem-is* (not by sentiment). Define judgment boundaries (which code wins when two apply → primary; the other → secondary). Past-run examples (design your own per product, don't reuse blindly): P1→D1-D6 (塑料断/金属失效/拉出/机构失效/时效/QC批次), P2→S1-S6 (螺纹/孔径/尺寸错配/墙厚/标注不符/整体大小), P3→U1-U6 (步骤复杂/推展费力/对孔费力/需工具/说明书/容错低), P4→L1-L6 (承重夸大/功能夸大/图片不符/材质不符/规格标注/件数不符). The grommet example under `examples/` shows the full P1/P2/P3 output shape.
3. **Classify every review (you, reading the pre-pulled JSON):** each row → exactly one `primary` (+ optional `secondary`) + `evidence` (a real title/body span, grep-able by id). Write `outputs/{segment}/_work/{pain}-classified.json`. Sum of classes MUST equal the pain total.
4. **Cross-tables (from the classified JSON, never from memory):** ① class distribution (count / % of pain / low-star, Σ=pain total); ② class×ASIN (≥ Top ASINs); ③ class×brand; ④ existing-theme × class (shows how the coarse theme splits); ⑤ **"哪里的问题" attribution + `downstream` tag** per class (table below).
5. **ID-traced citations:** 2-3 per class, `> "verbatim" — \`id\` · ★x · brand · asin` + boundary line; every quote grep-hits the source JSON.
6. **Reports + bilingual review CSV:** `{pain}-analysis.md` + `.html` (same template/白话/sticky/status as the main report). Plus a **bilingual audit CSV** so the user can verify nothing is fabricated: build the skeleton **by script** (id/大类/子类/brand/asin/star/theme/EN-title/EN-body straight from the JSONs — zero LLM room to invent), then translate EN→中文 row-by-row; UTF-8-BOM. Columns: 痛点大类,子分类代码,子分类含义,评论ID,品牌,ASIN,星级,关键主题,标题_EN,正文_EN,标题_中文,正文_中文,次子类,evidence片段.
7. **Enrich the SSOT (additive only — never delete/alter existing keys):** add `pain_themes[Pn].subthemes[]` (code/name/count/share_of_pain/low_star_count/attribution/**downstream**/top_asins/top_brands/quotes-with-id) + top-level `asin_subclass_matrix.{Pn}` + `meta.subtheme_enrichment`. This is what makes the deep-dive consumable by the listing/image skills. Schema in `voc_findings_schema.md`.

## `downstream` routing (assign by attribution — this is the listing/卖点/做图 payoff)

| attribution (哪里的问题) | downstream action |
|---|---|
| 产品结构 / 材料 / 耐久 / 制造缺陷 | 产品要修；做图正面回应；文案不可掩盖、不绝对承诺 |
| 锚固机理 / 承重 | 产品验证；承重 claim 须绑定墙体/孔径/数量条件（需测试报告，见 `pending_substantiation`） |
| 规格表达 / Listing / 图文不符（尺寸/孔径/件数/材质标注） | 文案+主图直接可解决：写清孔径/钻头/件数/尺寸/材质 |
| 安装预期 / 使用体验 / 机构展开 | 步骤图+视频+Rufus QA 降低误用 |
| 制造一致性 / QC | QC 边界化：quality-tested 表达，不承诺零缺陷 |
| 夸大 / 虚假宣传 | 撤掉过度 claim，用条件化真实 claim 替代以防差评 |

## Step 8 — 战略读出回写主报告（细分收尾闸门）

所有要细分的痛点做完后，把**跨痛点的战略读出**综合写回**主报告 `voc-analysis.md` + `.html`** 的「机理细分战略读出」段（紧跟加权痛点榜，如 §3.5；HTML 加吸顶导航锚点、md/html 一致）。这段一句话分清：哪些**产品必须修**、哪些靠**文案/做图就能赢**、哪些是**QC 及格线非卖点**、**该打哪个品牌/ASIN（震中）**——来源＝各 `subthemes[].downstream` + `asin_subclass_matrix` 的综合，不另造数字，并同步更新降级声明里"Phase 7 是否已做"的表述。让细分结论在**报告层就可读**，而不是埋在 per-pain 文件里。**做完机理细分必触发此步；未回写=细分未完成。**

## QC gates（verify independently before delivery — recompute the numbers yourself, don't trust a first pass）

classified total = pain total ✓; six-class sum = total ✓; brand counts = Phase-0 baseline ✓; every id ∈ source JSON ✓; every report citation grep-hits source ✓ (0 fabrication); subtheme counts == classified ✓; `asin_subclass_matrix` cells == classified recompute ✓; CSV EN columns byte-equal to source + subclass == classified ✓; **SSOT diff vs a pre-edit backup shows only additions, original keys byte-identical** ✓; **主报告 `voc-analysis.md`+`.html` 含「机理细分战略读出」段且 md/html 一致、HTML 吸顶导航有其锚点** ✓（step 8 收尾闸门）. If any gate fails, fix that specific step and re-verify — never ship a failing gate.
