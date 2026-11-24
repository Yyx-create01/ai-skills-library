# Tagging And Severity

## Review Normalization

Create a normalized review pool before analysis.

For CSV or spreadsheet inputs, read `csv-review-cleaning.md` first. This file defines the required row-count reconciliation, field mapping, and cleaning audit. The fields below are the minimum normalized fields, not a substitute for the CSV cleaning audit.

Recommended fields:

| Field | Meaning |
| --- | --- |
| row_id | Stable source row ID. |
| asin | ASIN if available. |
| brand | Brand if available. |
| rating | Star rating. |
| title | Review title. |
| body | Review text. |
| variant | Size/color/quantity/SKU when available. |
| object_scope | Product object being discussed: tool body, consumable, accessory, instruction, listing/page claim, use boundary, or unclear. |
| source_type | review, Q&A, image review, listing, tool field. |
| effective_status | effective, noise, partial, multi-object, unclear. |
| noise_reason | logistics, wrong item, price only, service, unrelated, etc. |

Keep all original rows in the normalized pool. Exclusions and downgrades should be represented by `effective_status` and `noise_reason`, not by silently dropping rows.

## Open Coding Fields

For task-failure coding, preserve:

| Field | Meaning |
| --- | --- |
| task | What the user wanted to complete. |
| journey_stage | Pre-purchase, received, preparation, use, post-use durability, repurchase/churn. |
| uncertainty_or_failure | What could not be judged or what failed. |
| consequence | Misbuy, rework, regret, return, replacement, damage, safety worry, low trust. |
| issue_type | Product body, evidence, boundary, education, expectation. |
| evidence_quote | Original quote or tight paraphrase. |
| confidence | Strong, medium, weak. |
| upstream_hypothesis | Which upstream hypothesis it validates, modifies, or falsifies. |

## Semantic Coding Gate

Open coding is a mandatory semantic step, not a naming exercise.

For high-signal rows, write a row-level judgment before fixed tags or statistics:

| Field | Meaning |
| --- | --- |
| row_id | Stable source row ID. |
| object_scope | Product object or claim scope. |
| buyer_task | What the buyer was trying to do. |
| outcome | success, partial success, failure, uncertainty, noise. |
| primary_code | The one main failure, uncertainty, or success baseline. |
| secondary_codes | Only codes explicitly supported by wording or image evidence. |
| consequence | What happened next: damage, rework, return, regret, time loss, low trust, etc. |
| exclude_nearby_tags | Tags that may look related but are not actually supported. |
| confidence | strong, medium, weak. |

High-signal rows include:

- low-star reviews
- image reviews
- high-star caveats
- repeated complaint patterns
- representative positive reviews
- rows used as examples for top pains

One review may discuss several failures, but the coder must prove each secondary code from the text or image. Do not infer every downstream consequence from one broad complaint.

If one review discusses multiple product objects, split the judgment by object before tagging. Example:

`tool handle broke -> object_scope: tool body -> primary: tool durability failure`

is not the same as:

`grommet rusted -> object_scope: consumable -> primary: consumable material failure`

or:

`no refill available -> object_scope: replenishment/accessory -> primary: refill compatibility uncertainty`.

Do not merge these into one broad "quality problem" unless the report explicitly says the statistic is directional.

## Script And Regex Boundary

Scripts, keyword rules, regex rules, AI classifiers, and existing exported labels may be used for:

- field normalization
- row pre-sorting
- candidate tag suggestions
- rough volume estimates
- finding rows to inspect

They may not directly produce final VOC conclusions, formal pain severity, product definition, operations visual expression, or `formal VOC` status.

If a script generated the initial tags, the report must say:

- what the script did
- which rows were semantically checked
- which false-positive patterns were found
- whether the final counts are audited or only directional

## Tag Stabilization

After open coding, build a fixed codebook:

- tag name
- definition
- include examples
- exclude examples
- severity hint
- allowed issue type

Do not mix persona, scenario, need, pain, and journey phase into one label.

Tags are not the insight. After tag statistics, translate every high-priority tag into:

`task -> failure or uncertainty -> consequence`

If this translation is weak, the tag should stay as a descriptive label, not a VOC conclusion.

For high-star reviews, preserve caveats such as "works after adjustment", "takes practice", "best for one gauge", "needs mounting", or "requires test runs". These caveats often expose buyer uncertainty even when the rating is positive.

## Primary And Secondary Tags

Every coded row should have one primary code:

- primary failure
- primary uncertainty
- primary success baseline
- noise or context only

Secondary tags are allowed only when the evidence explicitly supports them.

Bad:

`tool broke after two uses -> crimp failure + material thickness + rust + durability`

Good:

`tool broke after two uses -> primary: tool durability failure; secondary: none unless the text also says crimping, material, or rust failed`

Do not let generic words such as `heavy duty`, `fabric`, `material`, `cheap`, `junk`, `works`, or `quality` trigger several unrelated tags without a task-failure sentence.

Before a row receives 4 or more tags, ask whether the review is truly multi-object or multi-failure. If not, the extra tags are probably pollution.

## Tag Pollution Audit

Before reporting tag statistics, audit tag quality.

Minimum checks:

1. Sample rows with 4 or more tags.
2. Sample top example rows for every high-priority pain.
3. Sample high-star rows that received negative tags.
4. Sample rows where one review is reused across several pain examples.
5. For each sampled row, decide whether every tag is `supported`, `overreach`, or `wrong`.
6. Check object-scope mixing: tool-body failures, consumable failures, missing parts/refills, instruction gaps, and listing promises must not be counted as the same failure unless the user wording directly connects them.

If false positives are found:

- correct the row tags, or
- split the tag definition, or
- downgrade the statistic to directional, or
- rerun coding.

Never use a polluted tag count as a formal severity ranking.

## Severity Scoring

Pain severity must not be frequency-only.

Score each pain against:

| Dimension | Question |
| --- | --- |
| Frequency | How often does it appear in relevant evidence? |
| Negative intensity | How angry, disappointed, or worried is the user? |
| Task failure | Did the core task fail? |
| Loss/rework | Did it cause rework, replacement, time/material loss, damage, or safety worry? |
| Pre-purchase unknowability | Could the buyer know before purchase? |
| Target-task concentration | Is it concentrated in the target VOC task? |
| Cross-ASIN recurrence | Does it recur across brands or ASINs? |
| Solvability | Can it be addressed by product, evidence, instructions, boundary, or listing expression? |

Use high/medium/low or numeric scores, but explain the reason. If scores are numeric, keep source counts and criteria visible.

Numeric severity scores must not be filled from a static template. Every dimension needs a short current-evidence reason.

If the evidence pool for a pain mixes different causes, split or downgrade it. Example:

- `hole punch does not cut`
- `plier jaw does not open`
- `handle broke`
- `grommet rusted`

These can all stop a project, but they are not the same failure and should not be counted as one clean pain.

## Success Baseline And Experience Divergence

When high ratings coexist with severe failures, do not write only a pain list.

Add a success/failure contrast:

| Layer | Question |
| --- | --- |
| Highlights | In which tasks does the product clearly work? |
| Blockers | In which tasks does the product fail badly? |
| Divergence | Why do some buyers love it while others call it unusable? |
| Boundary | What material, size, force, frequency, or expectation separates success from failure? |

This layer is especially important for standard tools and mature products. Sometimes the VOC result is not "innovate the product"; it is "express the correct task boundary and proof better."

## Downgrade Rules

Downgrade the claim when:

- review coverage is partial or concentrated in only one or two ASINs
- Q&A is missing for a pre-purchase uncertainty claim
- image evidence exists as URLs or flags but was not visually inspected
- a premium or target product is inferred from low-price product failures
- a tag is frequent but has weak task consequences
- a tag is frequent but the tag pollution audit found false positives
- top evidence rows do not directly support the pain they are attached to
- a pain is severe but appears in too few rows to generalize

The report may still be useful, but it must say what the data can prove and what it cannot prove.

## Quadrants

Quadrants are optional and must serve judgment.

Allowed quadrants:

| Quadrant | Use |
| --- | --- |
| scenario/task x failure severity | See where real task risk concentrates. |
| journey stage x pre-purchase uncertainty | Separate buying uncertainty from use-stage failure. |
| issue type x solution path | Separate product, proof, instruction, and boundary problems. |
| persona/task x evidence strength | Prevent weak personas from becoming strong conclusions. |

Rules:

- Percentages must trace to row-level tags.
- Do not draw quadrants on weak sample size.
- Do not treat a quadrant as a design answer.
- Include what the quadrant changes in PM judgment.
- If a quadrant is used in analysis, show it in `final-voc-report.html`; otherwise do not claim the report used a quadrant method.
- Name the denominator in plain language. In review CSV work, most percentages are `review-risk concentration`, `tag coverage`, or `coded evidence share`, not user share or market share.
- Do not write `buyer percentage`, `user proportion`, `market share`, or `purchase share` unless the input evidence actually has that population denominator.

A quadrant is optional. Use one only if it helps the user see where task risk concentrates. A simpler table is better than a decorative quadrant.
