# HTML Report Design

Use this reference before writing or polishing `final-voc-report.html`.

## Principle

Report design serves judgment. It should make the evidence chain easier to read, not decorate the method.

A good VOC HTML report lets the user understand in the first screen:

`VOC question -> evidence status -> total judgment -> strongest boundary`

If the first screen only shows methodology, a title, or generic summary cards, the report has failed its job.

## Product Design Bridge

Product Design can help when the user asks for:

- a more polished HTML report
- visual hierarchy improvements
- design QA for a local HTML report
- a reusable report layout direction
- responsive readability checks

Use it only after the VOC content is stable enough to preserve. Product Design should help the report become clearer; it should not change the VOC method or decide the conclusions.

Allowed Product Design help:

- visual hierarchy
- table/card readability
- responsive layout
- spacing and typography
- navigation and attachment placement
- screenshot-based design QA

Not allowed:

- deciding evidence strength
- changing task-failure coding
- changing pain severity
- inventing personas
- rewriting VOC intuition into slogans
- turning listing gaps into complete image/title/bullet plans
- converting the report into a marketing landing page

If there is no external design target, use the existing report itself as the source target and set this design brief:

`A static PM/operator evidence report. It should be dense but readable, judgment-first, Chinese-content friendly, with backstage files hidden as final attachment links. It should not look like a landing page.`

Product Design is optional. If it is unavailable or would slow a small run, follow the rules in this reference directly.

## Main HTML Structure

Use this visible structure:

1. Header: VOC question, run type, sample/evidence status.
2. Total judgment: plain-language conclusion and strongest downgrade boundary.
3. Main task chain: what buyer tries to judge or complete.
4. Persona/task role evidence: only evidence-bounded roles that change the reading.
5. Success baseline, blockers, and experience divergence when the evidence is polarized.
6. Task clusters or quadrants: only when they change the PM reading.
7. Task failure evidence: selected rows, not the full ledger.
8. Pain severity: why top pains matter beyond frequency.
9. VOC intuition cards: plain PM judgment.
10. Review/Q&A/image/listing evidence status, including selected visible image proof when images support claims.
11. Operations visual expression when relevant, including visual landing table for scene/background/close-up/proof/boundary.
12. Product definition when evidence supports it.
13. Next-stage questions.
14. Final attachment links.

Do not put full normalized reviews, row tags, tag statistics, or the full evidence ledger in the main body.

## First-Screen Standard

The first visible viewport should include:

- product/topic name
- report tier: internal discussion, operations direction, formal VOC, or product-definition-ready
- VOC question
- evidence status: sample size, effective rows, Q&A/image/listing availability
- total judgment in plain Chinese
- one key boundary or downgrade warning

Avoid a huge hero, abstract background, slogan, or decorative product story. This is an operating report, not a sales page.

## Visual Hierarchy

Make the report scannable:

- use clear section anchors or a compact table of contents
- keep one main idea per section
- make evidence labels visually distinct
- keep numbers tied to their denominator
- show confidence and boundaries near the claim, not only in the ledger
- avoid nested cards and decorative card stacks
- use tables for auditability and cards for short judgments

Recommended evidence badges:

- `已观察`
- `原文支持`
- `工具字段返回`
- `推断`
- `假设`
- `待验证`

Each badge should be visually readable but less loud than the conclusion itself.

## Tables

Visible tables should be short and decision-relevant.

For large tables:

- show selected evidence in the report body
- link the complete CSV in the final attachment section
- preserve row IDs so the user can trace back
- label denominators for every percentage
- keep columns from wrapping into unreadable walls when possible

If a table is mainly for audit, move it to an attachment link.

For operations handoff, the visual landing table is decision-relevant and belongs in the main body. Keep it concise. It should tell operators which task scene, background, close-up, proof point, and claim boundary to express, while linking the full audit table at the end.

## Image Proof In The Main Report

For ecommerce VOC, images are evidence, not decoration.

When review images, listing images, packaging images, or Q&A images exist and support any main judgment, the final HTML must include a compact visible proof strip or card group in the main report body.

Minimum image proof card fields:

| Field | Meaning |
| --- | --- |
| Image | Local image rendered with a relative path that works from the HTML file. |
| Row ID / ASIN | Where the image came from. |
| Claim Supported | The exact VOC claim the image helps prove. |
| What Is Visible | What the agent actually observed in the image. |
| Boundary | What the image does not prove. |

Rules:

- Show 3-8 decision-critical images when they exist.
- Link the full gallery in attachments, but do not make the gallery the only image access.
- Do not label an image claim `已观察` unless the image was actually viewed.
- Do not use images as generic decoration; every image must tie to a task failure, success baseline, listing proof gap, or product-definition boundary.
- If images exist but none are embedded in the report, the report must explain why and downgrade image-supported claims.

## Polarized Review Structure

For products with many high ratings and serious low-star failures, include a compact section before pain severity:

| Block | What It Shows |
| --- | --- |
| Highlights | Where the product works and why buyers praise it. |
| Blockers | Where the task fails and what loss follows. |
| Experience Divergence | The boundary that explains opposite experiences. |

Do not make this a generic positive/negative summary. It must name the task condition that separates success from failure: material, thickness, size, frequency, force, setup, included parts, proof, or buyer expectation.

If the report only lists pains while ignoring strong success contexts, operators and PMs cannot tell whether to change the product, clarify the boundary, or strengthen listing proof.

## Quadrants And Charts

Use quadrants only when they change the reading.

Every quadrant must show:

- denominator
- source file or table
- what the quadrant changes in PM judgment
- evidence boundary

If the report used a quadrant in analysis, the quadrant must appear in the main HTML. A missing quadrant is a report-structure failure, not a cosmetic omission.

When using review CSVs, label quadrant percentages as review-risk concentration, tag coverage, or coded evidence share unless a true user/market denominator exists.

Do not include decorative charts that repeat the same summary in another form.

## Attachment Section

The final attachment section should be quiet and compact.

Show:

- standard file name
- linked actual file
- what it is for
- whether it exists
- which 2-3 files the user should inspect first

If the file exists, the actual file name must be a clickable link. If it does not exist, show `missing - downgrades run` or `not applicable`; do not leave the user guessing.

Do not expose all intermediate tables in the main body. The attachments exist for audit and backtracking.

## Readability Checks

Before delivery:

- open the HTML and inspect the first screen
- confirm the main judgment is visible without scrolling far
- confirm report tier and downgrade status are visible in the first screen
- confirm attachments are at the end
- confirm local links work
- confirm the main HTML text, header, and footer do not leak local absolute paths such as `/Users/...`
- confirm selected image proof appears in the main body when image evidence supports a claim
- confirm attachment file names are clickable when files exist
- confirm long Chinese and English text wraps cleanly
- confirm table overflow does not break the page
- confirm missing evidence is not styled like confirmed proof
- confirm regex/script-first runs are not labeled formal unless semantic QA passed
- confirm success baseline and blocker boundary are visible when ratings are polarized
- confirm quadrants used in analysis are visible in the main HTML and not written as buyer/user/market proportions without support
- confirm operations visual expression includes scene/background, required close-up, proof point, evidence rows/source, and claim boundary when it is meant for operators
- confirm target-ASIN or complete-listing gaps downgrade page-specific claims
- confirm mobile or narrow width remains readable if feasible

For Product Design QA, use screenshots of the rendered HTML as the implementation evidence.
