---
name: voc-insight
description: Use when the user provides reviews, Q&A, image reviews, listing evidence, upstream alignment cards, or PM hypothesis cards and asks to run VOC insight, validate task failure, pain severity, buyer uncertainty, persona/task-chain evidence, VOC intuition, operations visual expression, evidence-derived product definition, or report-readiness. Use this beta skill to avoid summary-only VOC reports, require semantic review coding, audit tag pollution, keep evidence boundaries explicit, downgrade incomplete evidence, and produce shareable HTML without leaking local paths.
---

# VOC Insight

## Status

This is `voc-insight v0.1.5 beta`.

Patch history:

- `v0.1.1`: block `regex/script tags -> polluted row-tags -> inflated statistics -> plausible but unreliable report`.
- `v0.1.2`: separate mixed product objects and require visible image proof in the main HTML when images support claims.
- `v0.1.3`: block demographic fantasy and translate operations gaps into scene / close-up / proof / boundary.
- `v0.1.4`: protect the method-owner rule: product-manager intuition is the main brain; professional structures are guardrails.
- `v0.1.5`: add delivery-readiness gates: report tier, mandatory quadrant visibility when used, shareable HTML path hygiene, operations visual landing table, and target-ASIN downgrade.

It is a method skill, not an automation script. Do not expect bundled scripts to clean reviews, tag rows, or generate reports automatically. The agent must still reason from the evidence, write files, and self-check the report.

Use trial outputs only as calibration rules. Do not copy a previous report structure blindly, and do not treat any prior report as a perfect template.

## Goal

Turn real user voices into a product-manager evidence system.

VOC Insight validates whether upstream task-chain hypotheses are supported by reviews, Q&A, image reviews, and listing evidence. It identifies task failures, buyer uncertainty, consequences, pain severity, evidence gaps, operations visual expression, and evidence-derived product definition.

Write user-facing deliverables in Chinese by default unless the user explicitly asks for another language.

The core unit is:

`specific task + pre-purchase uncertainty or use-stage failure + consequence`

This skill is not a review summary, market insight report, segment-positioning report, SKU plan, packaging plan, image plan, supplier brief, or pricing plan.

It may output a `产品定义` section when VOC evidence supports it. In that section, product definition means the PM-level definition derived from validated user task failure: what the product must prove, improve, include, exclude, or clarify. Do not turn that section into SKU execution, packaging execution, image execution, supplier sampling, or pricing.

## Method Spine

Run VOC from the user's PM method first, then use professional structure only as evidence guardrails.

### 1. Main Brain

The main analysis line is:

`buyer task -> what cannot be judged before purchase or what fails in use -> consequence -> PM judgment`

Always ask:

- What job is the buyer trying to complete?
- What key success condition can they not judge before buying or before use?
- What fails after purchase or use?
- What consequence follows: misbuy, rework, wasted time, repair failure, distrust, return, churn, or forced compromise?

If a report cannot answer this in plain language, it is not a good VOC report even if the tables are complete.

### 2. VOC Intuition

`VOC直觉` is not a slogan and not a template conclusion. It is the product manager's plain-language reading of the evidence.

It should say what the buyer is really afraid of, where the uncertainty appears, why the consequence matters, and whether the evidence is strong enough.

Avoid empty lines such as:

`建议加强 Listing 表达。`

Write something that changes how the user sees the task:

`买家不是只想看 Clear 这个颜色词，而是想在缩完以后确认胶有没有流到位、接头有没有压好、后面会不会进水；如果页面只给透明外观，不给检查证据，买前还是在赌。`

### 3. Guardrails

Professional or external Skill methods may be used only for guardrails:

- CSV cleaning and row-count reconciliation
- evidence coverage and missing-source downgrade
- semantic coding QA
- tag pollution audit
- PASS / DEGRADED / FAIL status
- claim audit: whether the report says more than the evidence proves
- data freshness
- visible image/listing proof QA

Do not absorb heavy governance language, single-ASIN assumptions, or automation structure that makes the report harder to read. Guardrails exist to protect intuition from bad data, not to replace intuition.

## Beta Quality Bar

A valid VOC report must be readable as a judgment chain:

`input evidence -> task -> failure or uncertainty -> consequence -> severity -> evidence boundary -> next-stage question`

It is not enough to produce row tags, tag statistics, or a clean-looking HTML. If the user cannot understand what buyers were trying to do, where the task failed, and why the consequence matters, the report is not acceptable.

Good report traits:

- judgment-first: the total judgment appears before long tables
- tier-clear: the first screen names whether this is an internal discussion report, operations-direction report, formal VOC report, or product-definition-ready report
- evidence-bounded: missing Q&A, images, listings, or ASIN coverage lowers claim strength
- task-readable: journey stages explain what users are trying to judge or complete
- practical VOC intuition: each main block contains plain-language PM judgment
- operations-useful: visual expression gaps show what evidence operations should strengthen
- visually-operational: operations handoff names task scene, background/context, close-up proof, proof target, and claim boundary
- product-useful: product definition translates validated task failure into a PM-readable definition, with evidence boundaries visible

Failure traits:

- has tables but no task-failure story
- has labels but no consequence
- uses keyword or regex tags as if they were semantic VOC coding
- assigns many failure tags to one review without proving each tag from the wording
- uses one row as evidence for unrelated pains
- ranks pains from contaminated tag counts
- uses hard-coded severity scores without evidence-specific reasoning
- has persona names that repeat product scenarios
- invents gender, age, occupation, or lifestyle percentages from review text without explicit evidence
- has a quadrant that does not change the PM reading
- has a listing section that becomes a full image/title/bullet plan
- has an operations listing section that stops at abstract gaps and does not tell operations which scenario, close-up, proof point, or boundary to express
- has a product definition section that writes SKU, packaging, pricing, supplier, or image execution without evidence
- treats incomplete samples as final proof
- hides report tier or lets a downgraded run look final
- uses quadrant percentages as user proportions, market shares, or purchase shares
- exposes local absolute paths such as `/Users/...` in the main HTML body, header, footer, or share-facing text

## Formal Report Entry Gates

Do not call a run `formal VOC` only because row counts reconcile or `csv-cleaning-audit.csv` exists.

A CSV-based formal VOC run must pass all gates below:

1. CSV row count reconciles.
2. High-signal rows have semantic open coding before fixed tags are applied.
3. Each selected evidence row has one primary task failure or success baseline; secondary tags require explicit wording.
4. Tag pollution audit is clean enough: multi-tag rows were sampled, false positives were corrected or downgraded, and no top pain uses unrelated example rows.
5. Pain severity explains evidence-specific reasons, not only frequency or hard-coded scores.
6. The final report separates success baseline, blockers, and experience divergence when high ratings coexist with severe failures.
7. Product identity and object scope are stable enough: the run distinguishes tool body, consumables, accessories, instructions, listing claims, and use boundary when reviews mix multiple objects.
8. Selected image or listing proof is visible in the main HTML when visual evidence exists and supports any main claim.
9. If operations visual expression is included, it contains a visual landing table with scene/background, close-up, proof target, evidence rows, and claim boundary.
10. The first screen and evidence ledger state the report tier and downgrades. Missing Q&A, target ASIN, complete listing images, A+, or video must downgrade any affected operations/product-definition claim.
11. Share-facing HTML does not expose local absolute paths. Local links may exist in the final attachment section, but body/header/footer text should use clean labels such as `internal review CSV`.
12. If a quadrant is used, it appears in the main HTML and explains what it changes in PM judgment. Percentages must be labeled as review-risk concentration or tag coverage unless a true denominator supports a stronger claim.

If any gate fails, label the output as `beta evidence scan`, `calibration run`, or `incomplete evidence review`, then write what must be rerun.

## Report Tier

Before writing the final HTML, name the run tier on the first screen and in the ledger/quality audit:

- `内部讨论版`
- `运营方向版`
- `正式 VOC 报告`
- `可进入产品定义`

Do not let a report look final just because it is polished. Visual polish without evidence coverage is still downgraded evidence.

## Position In Workflow

Use this skill only after upstream market insight, segment positioning, task-chain hypothesis, or operations alignment has handed off a VOC question.

Workflow boundary:

`市场洞察 -> 细分定位 -> 任务链假设 -> 运营竞品对齐 -> VOC 洞察 -> 产品创新定义`

VOC should not reselect the market or rewrite the upstream positioning. It should verify, correct, or falsify the task-failure hypotheses with real user evidence.

## Required References

Load only the reference needed for the current step:

1. `references/voc-methodology.md`: core method, evidence labels, issue types, and stage boundaries.
2. `references/csv-review-cleaning.md`: review CSV cleaning, field mapping, row-count reconciliation, and cleaning audit.
3. `references/tagging-and-severity.md`: review normalization, tagging, severity scoring, and quadrants.
4. `references/persona-task-chain.md`: persona evidence levels, task-chain validation, and VOC intuition writing.
5. `references/operations-visual-expression.md`: operations visual expression audit when a target ASIN or listing exists.
6. `references/html-report-design.md`: HTML report readability, visual hierarchy, and Product Design usage boundary.
7. `references/output-template.md`: final HTML, evidence ledger, CSV outputs, and delivery checks.

For any run based on a review CSV or spreadsheet, load `references/csv-review-cleaning.md` before cleaning or tagging. For formal runs, load `references/output-template.md` before writing the final report. Before styling or polishing `final-voc-report.html`, load `references/html-report-design.md`. For runs involving personas or journey stages, load `references/persona-task-chain.md`. For target ASIN or operations handoff, load `references/operations-visual-expression.md`.

When using any script, regex rules, AI classifier, or existing exported labels, load `references/tagging-and-severity.md` and apply the semantic coding gate and tag pollution audit before writing severity, quadrants, operations visual expression, or product definition.

## Input Contract

Preferred inputs:

- upstream alignment card
- PM reverse-hypothesis card
- raw review CSV or spreadsheet
- Q&A
- image reviews
- target ASIN or company listing
- competitor ASINs
- existing codebook, tag table, or prior report

If review CSV or equivalent raw user voice is missing, do not produce a formal VOC report. Provide an input-gap note and ask for the missing evidence.

If Q&A, image reviews, or target listing evidence is missing, continue only with downgraded claims and mark the affected sections as evidence gaps.

If the target company ASIN or complete target listing is missing, operations visual expression may still be written as `表达方向`, but do not write a page-specific diagnosis such as "your current image/title/bullet fails" unless the actual page asset was inspected.

When target ASINs or competitor ASINs are provided, use available Amazon/SellerSprite/browser evidence paths to fetch or inspect reviews, Q&A, listing text, and listing images when feasible. Record every unavailable or failed evidence path in the ledger before calling it a gap.

If the sample is partial, proceed only with a downgraded beta claim. Say what this sample can prove and what it cannot prove. Example: a review pool for two low-price ASINs may prove base-product failures, but it cannot prove that a premium ASIN is already the winning answer.

## Mandatory Workflow

Run these steps in order. Write file-based deliverables; do not leave the work as a chat-only analysis.

### 0. Input Audit

Confirm:

- which upstream files were read
- product identity and object scope: what product/object the run is actually judging
- review/Q&A/image/listing evidence available
- whether available tools can fetch missing Q&A, listing text, listing images, or review samples from provided ASINs
- sample size and effective sample size
- field coverage and missing fields
- what judgments are blocked or downgraded

Never treat upstream hypotheses as validated facts.

If the product identity is not stable, pause before coding and write a semantic boundary note. For example, a `grommet tool kit` may contain a handheld plier, a hole punch, dies, grommets, washers, refills, instructions, and listing claims. These objects can fail in different ways and cannot be merged into one pain without proof.

### 1. CSV Cleaning And Row Audit

When the input is a review CSV or spreadsheet, clean it before analysis:

- preserve original columns, row order, and stable row IDs
- map source columns into normalized fields
- add category relevance, effective status, object scope, evidence use, and cleaning notes
- keep irrelevant, low-information, duplicate, and unclear rows with status labels instead of deleting them silently
- verify raw row count equals normalized row count
- create `csv-cleaning-audit.csv`

Do not continue to persona, journey, tags, or pain severity if row counts do not reconcile.

### 2. Review Normalization

Clean and classify the evidence base:

- remove or label non-product-task noise such as logistics, wrong item, customer service, price-only complaints
- detect one review discussing multiple products or tasks
- separate high-star caveats from pure satisfaction
- separate severe task failures from light preference complaints
- preserve raw row IDs for audit

### 3. Open Task-Failure Coding

Code from user wording before forcing fixed labels. This is a hard gate.

Keyword, regex, AI-classifier, or existing operations labels may only pre-sort rows. They cannot replace semantic coding and cannot directly create final pain severity or product definition.

Every evidence row should map to:

- object scope: tool body, consumable, accessory, instruction, listing/page claim, use boundary, or unclear
- primary task or success baseline
- optional secondary task/failure only when explicitly supported
- task
- journey stage
- uncertainty or failure
- consequence
- issue type
- evidence quote or paraphrase
- source and confidence

For high-signal rows, write the actual row-level judgment before statistics:

`row_id -> object scope -> what the buyer tried to do -> what failed or succeeded -> consequence -> primary code -> optional secondary code -> confidence -> why not other nearby tags`

High-signal rows include low-star failures, image reviews, high-star caveats, repeated complaint patterns, and representative positive reviews.

### 4. Tag Stabilization And Statistics

Build a stable codebook and row-level tag table. Report low-frequency but high-severity failures separately so they are not buried by high-frequency light issues.

All statistics and quadrant percentages must trace back to the row-level tag table.

Do not stop at tags. After statistics, write the plain task-failure story behind the top pains. If a tag cannot be translated into `what task failed and what happened next`, keep it as a weak label rather than a VOC insight.

Before using tag statistics in the report, run a tag pollution audit:

- sample rows with 4+ tags
- sample top example rows for every top pain
- check whether each tag is directly supported by the quote
- remove or downgrade false-positive tags
- mark statistics as directional when the audit cannot be completed

Never use a row as an example for a pain when the row does not directly prove that pain.

### 5. Persona Evidence Audit

Personas are explanatory variables, not product directions.

Use three levels:

- explicit persona: directly stated occupation, identity, or task role
- inferred persona: inferred from task wording or usage context
- unsupported persona: not enough evidence

Do not invent age, gender, occupation, or buyer identity from the product category.

If the user asks for male/female ratio, age range, or demographic percentages, answer through a demographic evidence gate:

- `explicit`: the CSV has demographic fields or the review directly states identity
- `weak/inferred`: username, avatar, writing style, or product category suggests something but cannot be counted
- `unsupported`: no usable demographic evidence

Only `explicit` evidence may become a demographic claim or percentage. Otherwise write `not supported by current review data` and convert the useful part into task-role and scenario evidence.

For operations, do not confuse demographic identity with visual casting. It is allowed to suggest task-role visuals such as adult hands, craft table, workbench, outdoor tarp, vehicle bay, boat cover, label harness, or repair scene when VOC evidence supports the task. Do not describe the person as a specific age/gender unless evidence or brand direction provides it.

### 6. Task Chain And Journey Validation

Validate the buying and usage task chain:

1. pre-purchase judgment
2. received item and trust confirmation
3. preparation and size/material selection
4. use or installation
5. post-use durability
6. repurchase, recommendation, forced replacement, or churn

For each stage, state what the user is trying to do, what they cannot judge, what fails, what the consequence is, and what evidence supports it.

### 7. Task Clusters And Quadrants

Use task clusters to make the VOC structure visible, not to decorate the report.

Allowed quadrant types include:

- scenario/task x failure severity
- journey stage x pre-purchase uncertainty
- issue type x solution path
- persona/task x evidence strength

Do not draw a quadrant when sample size or tags are too weak. If a quadrant is used, it must change the PM reading of the evidence.

If a quadrant is used in analysis, it must also be visible in `final-voc-report.html`. Do not mention a quadrant in chat, ledger, or notes while omitting it from the main report.

Quadrant percentages must be named carefully:

- allowed: `review-risk concentration`, `tag coverage`, `coded evidence share`
- not allowed without a true population denominator: `buyer share`, `market share`, `user proportion`, `purchase percentage`

When high positive ratings coexist with severe low-star failures, include a task cluster or equivalent table that separates:

- where the product succeeds
- where the product fails
- why different users have opposite experiences
- which task boundary explains the split

### 8. Pain Severity

Do not rank pain only by frequency. Score pain with:

- frequency
- negative intensity
- task failure
- rework/loss/safety consequence
- pre-purchase unknowability
- target-task concentration
- cross-ASIN recurrence
- solvability

Label weak evidence and contradictory evidence clearly.

If numeric scoring is used, each dimension must be traceable to evidence-specific reasoning. Do not fill dimensions from a fixed template without explaining why the current evidence earns that score.

If a pain's evidence pool is polluted or mixed with adjacent causes, either split the pain, downgrade it, or say the severity is directional only.

### 9. Evidence Package

Prepare review, Q&A, and image evidence tables. Use evidence labels:

- `已观察`
- `原文支持`
- `工具字段返回`
- `推断`
- `假设`
- `待验证`

Only write visual claims as `已观察` when images were actually viewed.

If image evidence exists, split image coverage into:

- image entry count: rows or URLs that indicate images exist
- downloaded/local image count
- visually reviewed row count
- selected proof images used in the report

If a final report uses image evidence for breakage, fit, rust, material damage, visual proof, listing expression, or buyer misunderstanding, it must include 3-8 selected image proof cards in the main HTML body. Each card should show the image, row ID or ASIN, the claim it supports, and the evidence boundary. A full gallery can remain in attachments, but it cannot replace selected proof inside the report.

### 10. Operations Visual Expression

Run this step when the user provides a target ASIN/listing or when VOC shows the issue is likely a proof, page, image, title, bullet, A+, packaging-label, instruction, or boundary-expression problem.

Output an operations visual expression work order, not a full listing plan:

`VOC finding -> buyer uncertainty -> current expression gap -> visual/proof direction operations should strengthen -> evidence boundary`

Also include a visual landing table whenever the output is meant to help operations:

`task role/scenario -> scene/background -> required close-up -> proof point -> claim boundary -> evidence rows/source -> asset priority`

This table should tell operations what kind of scene and proof to create without writing the final image script or full listing copy.

The visual landing table is required for operations handoff. If any of these columns are missing, the section is incomplete:

- task role/scenario
- scene/background
- required close-up
- proof point to express
- claim boundary / do not overpromise
- evidence rows/source
- asset priority

Do not write full title copy, full bullet copy, full image plan, packaging plan, promotion plan, or pricing suggestion.

### 11. Product Definition

Output `产品定义` after VOC evidence, operations visual expression, and pain severity are clear.

Use this shape:

`validated task failure -> product definition -> evidence basis -> contradiction or boundary -> what the next stage must judge`

Call the section `产品定义`.

Do not use this section to write SKU plan, packaging plan, image plan, supplier sampling brief, or pricing. The product definition should be readable by a PM and operator, while still showing evidence strength and unresolved questions.

### 12. Final Report And Ledger

Produce:

- `final-voc-report.html`: judgment-first visible report
- `voc-evidence-ledger.md`: backstage audit and downgrade logic
- csv cleaning audit CSV
- normalized review CSV
- row tag CSV
- tag statistics CSV
- task failure evidence CSV
- pain severity CSV
- persona evidence audit CSV
- semantic coding audit or an evidence-ledger section that documents semantic coding QA
- tag pollution audit or an evidence-ledger section that documents multi-tag and top-example checks
- Q&A/image/listing audit file when applicable
- operations visual expression and product definition sections in the HTML when applicable
- selected image proof cards in the HTML when image evidence supports any main claim
- run index

The HTML report must show only decision-relevant tables. Put full intermediate tables at the end as links or in the evidence ledger.

All backstage files should be linked in the final attachment section of `final-voc-report.html`. Do not expand the full cleaning pool, row tags, tag statistics, or evidence ledger in the report body.

Attachment filenames in the HTML must be clickable local links. Plain text filenames are not enough. For each standard backstage file, the run must either create the standard filename, mark it not applicable, or map it to an existing alias in `README-run-index.md`. A CSV-based formal run without `csv-cleaning-audit.csv` or an explicit alias is incomplete.

If the user asks for a more polished HTML report or explicitly mentions Product Design, use Product Design only as a report presentation helper after the VOC content is stable. Product Design may help with visual hierarchy, readability, responsive layout, and design QA. It must not decide evidence strength, pain severity, personas, task chains, VOC intuition, or next-stage routing.

Add a quality audit for beta runs when the report is a trial, rerun, or skill calibration. The audit should say whether the output is a formal VOC report, a beta test, or only a process run.

Add a shareability audit before delivery: no local absolute paths in share-facing HTML text, attachment links clickable, report tier visible, quadrants visible if used, operations table complete, and target-ASIN gaps downgraded.

If the run used any script or bulk classifier, the ledger must state what the script was allowed to do and what was manually or semantically verified. If the script directly created final tags without semantic QA, the report cannot be formal.

## VOC Intuition

Every main section should include a plain-language `VOC直觉`.

Good VOC intuition:

- sounds like a product manager's practical judgment
- names what the buyer is really afraid of
- connects a concrete task to a concrete consequence
- does not jump into a product/SKU/listing solution

Bad:

`用户关注透明、防水、尺寸，因此需要强化 Listing 表达。`

Good:

`clear 的价值不是“看起来透明”，而是买家施工后想确认里面有没有压好、胶有没有流到位、后面有没有进水风险；如果页面只说 Clear，却不给这种检查证据，用户买前就只能赌。`

Another good pattern:

`用户真正烦的不是机器有一点难用，而是机器没法让线稳定经过刀口；一旦他要一直扶线、重喂、重调，省力工具就变成了更麻烦的手工工具。`

## Hard Boundaries

Do not produce market insight, segment positioning, PM reverse hypothesis card, operations alignment card, SKU plan, packaging plan, image plan, supplier sampling brief, or pricing plan.

If the analysis starts to drift into downstream execution design, pull it back to VOC evidence: what user task failed, what evidence proves it, what product definition follows from that evidence, what is still uncertain, and which next-stage question should carry it forward.

Do not use fixed `继续线/停止线` language as if the agent is deciding for the user. Prefer:

- `待判断问题`
- `证据边界`
- `证据缺口`
- `交给下一阶段的问题清单`

## Delivery Check

Before final delivery, verify the full checklist in `references/output-template.md`. At minimum:

- evidence links, image paths, and attachment links exist
- share-facing HTML does not expose local absolute paths in header, body, or footer text
- report tier is visible and matches the evidence coverage
- CSV formal runs include cleaning audit, semantic coding QA, and tag pollution QA
- top pain examples directly prove the pain
- selected image proof is visible in the main HTML when images support claims
- persona, demographic, quadrant, and pain claims are evidence-bounded
- quadrant percentages are not written as user/market/purchase proportions unless the denominator truly supports that
- VOC intuition tells the task-failure story in plain language
- operations visual expression stays at scene/background/close-up/proof/boundary, not full listing execution
- product definition stays evidence-derived and does not become SKU, packaging, image, supplier, or pricing execution
- the report did not redo upstream market insight, segmentation, alignment, or downstream execution planning
