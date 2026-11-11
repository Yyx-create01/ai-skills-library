# VOC Methodology

## Definition

VOC is an evidence system, not a review summary.

It validates whether real users experience task failure, buyer uncertainty, misbuy, rework, regret, return, low trust, or churn in a specific buying or usage task.

## Method Owner

VOC Insight uses the user's product-manager method as the main brain.

Professional Skill structures are allowed only as guardrails. They can make the work more stable, but they cannot decide what matters.

Use this division:

| Layer | Job | What It Must Not Do |
| --- | --- | --- |
| Main brain | Read user voices through task, uncertainty, failure, consequence, and PM judgment. | Become a generic review summary or tag dashboard. |
| VOC intuition | Say the plain PM reading that helps the user see the task differently. | Become a slogan, empty recommendation, or methodology sentence. |
| Guardrails | Check cleaning, evidence coverage, semantic coding, tag pollution, claims, image proof, and downgrade status. | Replace judgment with process, or bury the report in governance language. |

When absorbing methods from another Skill, keep only the parts that prevent evidence mistakes:

- input and report contracts
- PASS / DEGRADED / FAIL status
- data freshness
- semantic consistency checks
- claim audit
- visual proof audit
- evidence coverage and downgrade rules

Do not absorb:

- single-ASIN assumptions when the current run uses a multi-competitor review library
- heavy governance terminology
- process documents that do not change the VOC judgment
- automation structure that hides how the evidence was interpreted
- output language that sounds professional but does not explain buyer task failure

## Core Unit

Always analyze:

`specific task + pre-purchase uncertainty or use-stage failure + consequence`

If a finding cannot be expressed in this shape, keep it as a tag, clue, or hypothesis. Do not promote it to a VOC conclusion.

Avoid using only:

- persona
- feature
- positive/negative sentiment
- competitor advantage
- generic demand

Before this unit is coded, confirm the product identity and object scope. Many Amazon products are kits or systems, not one object. A review may discuss the main tool, a consumable, a missing accessory, instructions, packaging, listing promises, or an unsuitable use boundary. These must be separated before pain severity or product definition.

## Stage Boundary

VOC receives upstream hypotheses. It does not redo:

- market insight
- segment positioning
- PM reverse hypothesis
- operations alignment

VOC hands off validated questions and may output evidence-derived `产品定义`. It does not produce downstream execution plans:

- SKU/kit/roll plan
- packaging plan
- image plan
- supplier sampling plan
- pricing

## Evidence Layers

Use three layers:

1. Raw evidence: what users actually said or showed.
2. Tag logic: how evidence was coded and grouped.
3. Report judgment: what the evidence can and cannot support.

If raw evidence, tags, and report conclusions conflict, preserve the conflict and downgrade the conclusion.

Add one quality layer for CSV-based runs:

4. Coding QA: whether the row-level coding actually matches the raw evidence.

If coding QA finds false positives, the affected tag counts, pain severity, product definition, and operations visual expression must be corrected or downgraded before final reporting.

Add one visual layer when image or listing evidence exists:

5. Visual proof QA: whether the images used in the report were actually viewed, what they prove, and what they do not prove. If images exist but the main report only links a gallery at the end, image-supported claims are not sufficiently visible for an ecommerce VOC handoff.

For beta runs, explicitly label the run type:

- formal VOC report
- calibration run
- quick process test
- incomplete evidence review

This prevents a fast run or partial sample from being mistaken for a final VOC report.

## Issue Types

Classify each pain or failure as one or more:

- product-body issue: material, adhesive, shrink ratio, tolerance, waterproofing, durability, structure
- evidence issue: title, bullets, images, video, A+, packaging label, test proof, certification, cutaway, before/after
- use-boundary issue: user applies the product outside its suitable task
- education issue: sizing, heating method, compatibility, installation steps, limits
- positioning-expectation issue: user expected another product category or performance level

This classification determines where the next-stage question goes. Not every VOC pain should become product definition. Some pains should become operations visual expression, use-boundary education, or evidence follow-up.

## Evidence Labels

Use these labels consistently:

| Label | Meaning |
| --- | --- |
| `已观察` | The agent visually inspected the image/page. |
| `原文支持` | Review or Q&A wording directly supports the claim. |
| `工具字段返回` | A tool returned a field, but the agent did not independently inspect it. |
| `推断` | Reasoned from evidence, but not directly stated. |
| `假设` | A useful hypothesis, not validated. |
| `待验证` | Needs more evidence before judgment. |

Missing evidence is not a blank to fill with intuition. If Q&A, image reviews, target listing, or representative ASINs are absent, the affected claim must stay downgraded.

For image evidence, separate:

- image entry count
- downloaded/local image count
- visually reviewed row count
- selected proof images shown in the main report

## Anti-Misread Rules

- Do not treat high stars as no pain; high-star caveats can reveal innovation clues.
- Do not treat low stars as one pain type; separate severe task failure from light preference.
- Do not equate repurchase with satisfaction; it may be backup purchase or forced replacement.
- Do not let high-frequency light issues bury low-frequency severe failures.
- Do not use one universal threshold for every task or persona.
- Do not confuse product-body issues with evidence, education, boundary, or expectation issues.
- Do not generalize from one task to all buyers.
- Do not turn every VOC pain into product innovation. Standard products may only need clearer listing proof, use-boundary education, or packaging/listing evidence.
- Do not let keyword tags replace semantic reading of the review.
- Do not use one review as proof for several unrelated pains.
- Do not call a report formal when the coding layer has not been checked.
- Do not hide decision-critical image evidence only in attachments.
- Do not mix tool-body, consumable, accessory, instruction, listing, and use-boundary failures into one pain unless the evidence directly connects them.

## Highlights, Blockers, And Experience Divergence

When a product has many positive reviews and serious negative reviews at the same time, do not average them into a generic conclusion.

Analyze three layers:

| Layer | Meaning |
| --- | --- |
| Highlights | The task situations where the product works and buyers are satisfied. |
| Blockers | The task situations where the product fails, creates rework, or destroys trust. |
| Experience divergence | Why the same product can be "great" for one buyer and "unusable" for another. |

Write this as a VOC judgment, not as marketing copy.

Good:

`这类手持工具不是没有需求；它在低频、薄材料、一次性修补里可以很好用。分歧出现在用户把它拿去处理厚材料、连续作业或户外长期使用时，工具结构、孔刀、耗材和说明边界一起暴露。`

Bad:

`用户评价两极分化，因此需要优化产品和 Listing。`

Experience divergence should help decide whether the next-stage question is:

- product definition: product body or included system must change
- operations visual expression: proof and boundary must be clearer
- education/use-boundary: buyer needs to know the limit before buying
- evidence follow-up: current data cannot separate causes

## Product Definition And Next-Stage Routing

For strong findings, write product definition in plain PM language when the evidence supports a product-level change or a clearer product-level promise.

Product definition shape:

`validated task failure -> product definition -> evidence basis -> contradiction or boundary -> what the next stage must judge`

Use the heading `产品定义`. The user's next workflow decides whether it becomes a SKU, packaging, supplier, or launch decision.

Route each finding to one of these next-stage question types:

- product definition: product body, structure, included proof, exclusion, or promise may need definition
- operations visual expression: evidence, proof, scenario, image, title, bullet, Q&A, A+, or boundary expression needs strengthening
- evidence follow-up: Q&A, image reviews, target ASIN, or representative ASIN evidence is missing
- hold: the pain is light, unrelated, or not clearly solvable

VOC should hand off product definition and questions, not final SKU, packaging, pricing, supplier, or image plans.

## Clear Adhesive Heat Shrink Starting Questions

For the current pilot, validate whether buyers hesitate, misbuy, rework, or regret because they cannot judge:

- adhesive layer existence and visibility
- waterproof proof
- shrink ratio sufficiency
- size/length fit
- the inspection value of clear material

Then classify whether the risk is better treated as product-body evidence, kit/roll structure question, page/packaging proof, instruction, or boundary clarification.
