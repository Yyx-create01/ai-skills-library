# Output Template

## Deliverables

Formal VOC run should produce:

| File | Purpose |
| --- | --- |
| `final-voc-report.html` | Main visible report for the user. |
| `voc-evidence-ledger.md` | Backstage audit, evidence gaps, and downgrade logic. |
| `csv-cleaning-audit.csv` | Source row count, field mapping, effective status counts, and cleaning boundary. |
| `normalized-review-pool.csv` | Cleaned review pool. |
| `row-tags.csv` | Row-level tags. |
| `tag-statistics.csv` | Tag statistics. |
| `semantic-coding-audit.csv` | High-signal row semantic coding QA, or use an equivalent ledger section. |
| `tag-pollution-audit.md` | Multi-tag and top-example tag quality audit, or use an equivalent ledger section. |
| `task-failure-evidence.csv` | Task failure evidence table. |
| `pain-severity-scoring.csv` | Pain severity scoring. |
| `persona-evidence-audit.csv` | Persona evidence audit. |
| `qna-image-listing-audit.md` | Q&A, image, and listing audit when applicable. |
| `image-evidence/` | Local selected images, image download audit, contact sheet, or gallery when image evidence is available. |
| `operations-visual-expression.md` | Operations visual expression work order when applicable, including scene/background/close-up/proof/boundary table for operator handoff. |
| `product-definition.md` | Evidence-derived product definition when applicable. |
| `README-run-index.md` | Index of all outputs. |

## Report Tier Contract

Every final HTML must show a report tier on the first screen:

| Tier | When To Use |
| --- | --- |
| `内部讨论版` | Review evidence is enough to discuss task failures, but missing sources block stronger claims. |
| `运营方向版` | VOC evidence can guide operations visual expression, but target ASIN or complete listing assets are missing. |
| `正式 VOC 报告` | CSV/review evidence, semantic QA, tag audit, image/listing/Q&A downgrades, and attachment contract all pass. |
| `可进入产品定义` | Validated task failures are strong enough to hand questions to product innovation definition, with unresolved evidence gaps visible. |

The tier must also appear in `voc-evidence-ledger.md` or `voc-quality-audit.md`.

Do not let a polished HTML report imply a stronger tier than the evidence supports.

For new formal runs, write the standard filenames above. If auditing a trial run or legacy run that already has `step*`, `v0.x`, or methodology-specific filenames, do not rename files silently. Instead, add an alias map in `README-run-index.md` or the evidence ledger that maps each standard filename to the existing equivalent artifact.

For CSV-based formal runs, `csv-cleaning-audit.csv` is required. If a legacy run used another filename for the same audit, the run index must map:

`csv-cleaning-audit.csv -> actual existing audit file`

If no equivalent cleaning audit exists, mark the report as incomplete or beta-only before any pain/persona/task-chain conclusion.

For CSV-based formal runs, semantic coding QA and tag pollution QA are also required. They can be separate files or explicit sections in `voc-evidence-ledger.md`. If missing, the report may still be a beta evidence scan, but not a formal VOC report.

## HTML Structure

The HTML report should be judgment-first and easy to read.

For visual hierarchy, first-screen checks, attachment placement, and Product Design usage boundaries, read `html-report-design.md` before polishing the HTML.

The report should read like a product manager understood the buyer's task, not like a system displayed all available analysis.

Before long tables, the first screen must make the method spine visible:

`buyer task -> uncertainty or failure -> consequence -> VOC intuition -> evidence boundary`

Use contracts, status labels, quadrants, and tables to support that reading. Do not let them become the report's main story.

Recommended sections:

1. VOC question and evidence status.
2. Plain-language total judgment.
3. Persona profile and evidence boundary.
4. Purchase task chain.
5. Success baseline, blockers, and experience divergence when ratings are polarized.
6. Task clusters and quadrants when they change the PM reading.
7. Task failure evidence table.
8. Pain severity.
9. VOC intuition cards.
10. Review/Q&A/image evidence, including selected visible image proof when images support claims.
11. Operations visual expression.
12. Product definition.
13. Questions for next stage.
14. Attachment links.

If quadrants were used in analysis, include the quadrant section in the main HTML. Do not leave it only in notes or chat.

If operations visual expression is included, the main HTML must contain the visual landing table with these columns or clear equivalents:

- task role/scenario
- scene/background
- required close-up
- proof point to express
- claim boundary / do not overpromise
- evidence rows/source
- asset priority

HTML should not become the full evidence ledger. Put large intermediate tables at the end as links or in the Markdown/CSV outputs.

## Attachment Section Contract

All intermediate artifacts should be hidden in the final section of `final-voc-report.html` as links, not expanded in the main body.

The main report body should show only:

- judgment and evidence status
- key task chain
- selected task failure evidence
- selected visible image proof when images support main claims
- selected pain severity table or cards
- success baseline / blockers / experience divergence when needed
- VOC intuition cards
- operations visual expression when relevant
- product definition when VOC evidence supports it
- next-stage questions

Put these files in the final attachment section:

- `voc-evidence-ledger.md`
- `csv-cleaning-audit.csv`
- `normalized-review-pool.csv`
- `row-tags.csv`
- `tag-statistics.csv`
- `semantic-coding-audit.csv` when separate
- `tag-pollution-audit.md` when separate
- `task-failure-evidence.csv`
- `pain-severity-scoring.csv`
- `persona-evidence-audit.csv`
- `qna-image-listing-audit.md`
- `image-evidence/` gallery or image audit when applicable
- `operations-visual-expression.md`
- `product-definition.md`
- `README-run-index.md`

Each attachment row must be a clickable local link when the file exists. Plain text filenames are not acceptable for files that are present.

The main report header, body, and footer must not expose local absolute paths such as `/Users/...`. Use clean labels such as `internal review CSV`, while keeping clickable local artifact links in the attachment section.

Recommended attachment columns:

| Standard File | Linked File | Purpose | Status |
| --- | --- | --- | --- |

Use statuses:

- `exists`
- `alias`
- `not applicable`
- `missing - downgrades run`

The attachment section should make it clear which 2-3 files the user should inspect first, usually:

1. `csv-cleaning-audit.csv`
2. `task-failure-evidence.csv`
3. `row-tags.csv`

## Beta Report Quality Bar

A beta VOC report is acceptable only when it tells a visible judgment chain:

`evidence status -> buyer task -> failure or uncertainty -> consequence -> severity -> evidence boundary -> next-stage question`

Add one reading check before delivery:

`Could an operator or PM say back, in one sentence, what task the buyer is stuck in and why it matters?`

Add one tier check before delivery:

`Would the user know whether this is an internal discussion report, operations-direction report, formal VOC report, or product-definition-ready report?`

If not, revise the summary, task chain, VOC intuition, and operations visual expression before adding more tables.

Do not present a report as complete just because it has many tables. A report with row tags, tag statistics, and pain scores can still fail if it does not explain what buyers were trying to do and what broke in that task.

Do not present a report as formal when fixed tags came from keyword, regex, script, classifier, or exported label logic without semantic row QA.

### Good Report Rules

- Open with a plain-language total judgment and evidence boundary.
- Explain the user's real task, not only the product category.
- Treat tag statistics as evidence entry points, not final conclusions.
- Show why the top pains matter in task terms.
- Separate where the product succeeds from where it fails when the evidence is polarized.
- Explain why opposite experiences can coexist instead of averaging them into one vague conclusion.
- Include VOC intuition cards that a product manager or operator can understand without decoding methodology.
- Translate operations expression gaps into task scenes, close-ups, proof points, and claim boundaries when the report is meant to guide operators.
- Put full intermediate tables behind attachment links.

### Failure Report Rules

Mark the run as incomplete or rerun it when:

- the report reads like a summary of labels
- personas repeat scenarios without changing the judgment
- age/gender/persona percentages are invented without explicit demographic evidence
- quadrants decorate the page but do not change what the PM should see
- missing Q&A, image evidence, or ASIN coverage is not downgraded
- missing target ASIN or complete listing assets are not downgraded before page-specific operations claims
- quadrants used in analysis are absent from the main HTML
- quadrant percentages are written as buyer/user/market proportions without a true population denominator
- share-facing HTML leaks local absolute paths
- row-level tags are generated by regex/script and not semantically audited
- one row is used as evidence for pains it does not directly support
- severe failures and positive baselines are mixed without explaining the boundary
- listing expression becomes a full title, bullet, image, packaging, or pricing plan
- listing expression remains abstract and never tells operations which task scene, close-up, proof point, or boundary should be expressed
- the user cannot tell the main task failure after reading the first screen

## Evidence Ledger Structure

`voc-evidence-ledger.md` should include:

- input file audit
- CSV cleaning audit summary
- sample size and effective sample size
- field coverage
- cleaning rules
- tag codebook
- semantic coding QA
- tag pollution QA
- evidence labels
- downgrade reasons
- contradictions
- image/Q&A/listing evidence availability
- local file and link manifest
- final report verification

For beta runs, add a quality-audit note that names the run type:

- formal VOC report
- internal discussion report
- operations-direction report
- beta calibration run
- quick process test
- incomplete evidence review

This prevents a quick process run from being mistaken for a validated VOC report.

## Main Tables

### CSV Cleaning Audit

| Source File | Raw Rows | Normalized Rows | Row Count Match | Effective Rows | Low-Info Positive | Excluded/Downgraded | Missing Fields | Boundary |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

### Task Failure Evidence

| Failure ID | Task | Journey Stage | Evidence | Source | ASIN/Variant | Uncertainty/Failure | Consequence | Issue Type | Confidence | Upstream Hypothesis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

### Selected Image Proof

Use this table or an equivalent HTML card group when visual evidence supports any main report claim:

| Image | Row ID / ASIN | Source | Claim Supported | What Is Visible | Boundary |
| --- | --- | --- | --- | --- | --- |

This section belongs in the main HTML body, not only in the attachment section. The full image gallery can be linked at the end for audit.

### Semantic Coding Audit

| Row ID | Buyer Task | Outcome | Primary Code | Secondary Codes | Consequence | Excluded Nearby Tags | Confidence | QA Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Use this table for high-signal rows and any row used as a visible example in the final report. If it is not a separate file, include the same information in `voc-evidence-ledger.md`.

### Tag Pollution Audit

| Audit Sample | Check Type | Rows Checked | Problem Found | Action Taken | Remaining Boundary |
| --- | --- | ---: | --- | --- | --- |

Check types include:

- rows with 4+ tags
- top example rows for high-priority pains
- high-star rows with negative tags
- one row reused across multiple pains
- script/regex false-positive patterns

### Pain Severity

| Pain | Related Task | Frequency | Negative Intensity | Task Failure | Loss/Rework | Pre-Purchase Unknowability | Cross-ASIN | Solvability | Priority | Evidence Boundary |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

### Persona Evidence

| Persona | Evidence Level | Source Rows | Task | Failure/Uncertainty | Consequence | Confidence | Boundary |
| --- | --- | --- | --- | --- | --- | --- | --- |

If the user asks for gender, age, or demographic percentages, add a demographic evidence note in the persona audit. Only explicit demographic fields or explicit review wording can support a count. Username, avatar, product stereotype, writing style, or visible hands in images cannot be counted as gender or age evidence.

### Operations Visual Expression

| VOC Finding | Buyer Uncertainty | Current Expression Gap | Visual/Proof Direction For Operations | Evidence Boundary |
| --- | --- | --- | --- | --- |

When the report is intended for operations handoff, add this second table:

| Task Role / Scenario | Scene Or Background | Required Close-Up | Proof Point To Express | Claim Boundary / Do Not Overpromise | Evidence Rows / Source | Asset Priority |
| --- | --- | --- | --- | --- | --- | --- |

This is still not a full image plan. It is the VOC-to-visual-proof bridge: what scene and detail operations should express because reviews, Q&A, images, or listing gaps proved that buyer uncertainty exists.

If target ASIN or complete target listing assets are missing, title this section as an expression direction rather than a page audit, and avoid "your current page fails" language.

If a listing audit is included, separate observed and missing assets:

| Listing Asset | Status | Evidence Source | Judgment Impact |
| --- | --- | --- | --- |

Use `已观察` only for assets actually inspected. Use `未取得` or `待补资料` for A+, video, full image set, competitor page, page history, or Q&A evidence that was not available.

### Product Definition

| Validated Task Failure | Product Definition | Evidence Basis | Contradiction Or Boundary | Next-Stage Judgment |
| --- | --- | --- | --- | --- |

The section heading should be `产品定义`. Keep evidence boundaries in the table fields. Do not write SKU, packaging, image, supplier, or pricing execution.

### Next-Stage Questions

| Question | Goes To | Evidence Basis | What Would Confirm | What Would Weaken |
| --- | --- | --- | --- | --- |

`Goes To` can be:

- product definition
- operations visual expression
- evidence gap follow-up
- hold outside next stage until evidence is stronger

Avoid presenting this as the agent's final product decision.

## Final Verification

Before final delivery:

- verify local links and image paths
- verify all standard files exist, or legacy aliases are documented in `README-run-index.md`
- verify every existing attachment in the final section is a clickable link
- verify `csv-cleaning-audit.csv` exists for CSV-based formal runs, or is mapped to an equivalent alias
- verify semantic coding QA exists for high-signal rows before the run is called formal
- verify tag pollution QA exists before tag statistics are used for severity
- verify raw row count and normalized row count reconcile for every review CSV
- verify image evidence coverage is split into image entries, downloaded/local images, visually reviewed rows, and selected proof images
- verify selected image proof is rendered in the main HTML body when images support any main claim
- verify low-information rows were downgraded instead of used as pain/persona evidence
- verify existing operations labels were treated as hints, not ground truth
- verify HTML does not overstate weak evidence
- verify the first screen contains the total judgment, sample status, and key boundary
- verify persona claims are bounded
- verify quadrant percentages trace to row tags
- verify VOC intuition cards are concrete
- verify tag statistics have been translated into task-failure explanations
- verify top example rows actually prove their pains
- verify rows with many tags were sampled and false positives corrected or downgraded
- verify success baseline, blockers, and experience divergence are visible when ratings are polarized
- verify operations visual expression section does not become a full listing plan
- verify product definition section is evidence-derived and does not become SKU, packaging, image, supplier, or pricing execution
- verify the first screen shows the VOC question, evidence status, total judgment, and key boundary
- verify full intermediate files are hidden as final attachment links
- verify the HTML reads like a PM/operator evidence report, not a marketing page
- verify stage boundary is respected
