# Listing Generator Rules: Title, Item Highlights, Bullet Points

## 0. Core Principle

The Listing Generator must be Contract-driven.

It must not invent new claims, new specs, new use cases, new certifications, new keywords, or new product attributes.

It may only use info units that are already present in the Stage 3 Contract and allowed for the target module.

The three front-end text modules have separate roles:

* Title: identifies what the product is
* Item Highlights: summarizes what the product has
* Bullet Points: explains why those facts matter to the buyer

Title is not a keyword warehouse. Item Highlights are not short Bullet Points. Bullet Points are not parameter lists.

---

# 1. Title Rules

## 1.1 Purpose

The Title must answer: "What is this product?"

It should identify the product clearly, fit within the 75-character limit, and prioritize the highest-value searchable product identity terms.

## 1.2 Character Limit

Maximum length: 75 characters including spaces.

If the generated Title exceeds 75 characters, the Generator must compress it before output.

## 1.3 Required Structure

The Title should first preserve product identity, then select the remaining fields dynamically:

1. brand
2. category or compound_category
3. highest-value selection field: critical_spec, variant_spec, or core_differentiator
4. optional additional selection field if it adds decision value and fits naturally

Recommended pattern: `[Brand] + [Category / Compound Category] + [Highest-Value Selection Field(s)]`

Do not impose one global order on `critical_spec`, `variant_spec`, and `core_differentiator`. Rank them by buyer selection importance, evidence, short-character clarity, and click value for the product type.

## 1.4 First 50 Characters

The first 50 characters of the Title must contain both `brand` and `category` (or `compound_category`).

## 1.5 Forbidden in Title

- audience persona
- long scenario description
- raw buyer language
- benefit_claim without strong evidence
- price or unit price
- promotional or subjective wording
- competitor comparison
- warranty or refund language
- backend-only search synonyms
- full sentences (ending with `.`, `!`, or `?`)
- info units longer than 60 characters
- bare material words (Nylon, PVC, Brass, etc.) shorter than 8 characters

## 1.6 Compression Order

If Title exceeds 75 characters, compress in this order:

1. Preserve brand + category / compound_category
2. Rank the remaining selection fields dynamically
3. Shorten or remove the lowest-value optional selection field
4. Shorten category phrasing without losing product identity
5. Return removed content to the candidate pool; never auto-route it to Highlights

---

# 2. Item Highlights Rules

## 2.1 Purpose

Item Highlights must answer: "Beyond the Title, what key features make this product worth comparing or opening?"

Short, comma-separated attribute phrases. No full sentences. No period at end.

## 2.2 Character Limit

Maximum length: 125 characters including spaces.

## 2.3 Eligible Information

Every phrase needs two labels:

* factual class: `feature`, `benefit_led_feature`, or `comparison_relevant_detail`
* decision role: `selection_relevant`, `comparison_relevant`, or `differentiating`

Eligible source facts include verified material, structure, specification, certification, compatibility, package contents, performance, usage boundary, and short supported scenes. Specifications and variant facts are eligible only when absent from the final Title and useful for selection or comparison.

Ranking is buyer-decision-first. Purchase triggers and blockers establish the primary order; objective differentiation strengthens close candidates but never vetoes a category-critical feature that buyers need to evaluate. Selection/install-error prevention follows, then supported task scenes, with natural non-Title traffic language only as final fill.

## 2.4 Forbidden in Item Highlights

- brand name
- price, unit price, discount
- audience persona (long text containing enthusiast/installer/technician/professional/electrician/DIY)
- full sentences
- raw buyer language or review phrases
- unverified benefit_claim
- promotional or subjective claims
- competitor comparison
- warranty, refund language
- backend-only keywords
- duplicate of Title's category phrase
- quantity, unit, range, gender, or core specification already expressed in Title
- direct comparison such as `Better Than Competitors`; use an evidence-backed objective attribute instead
- content longer than 60 characters

## 2.5 Compression Order

1. Remove lowest-priority scenario phrase
2. Remove weaker material detail
3. Remove Title-overlapping specifications or package details
4. Merge similar attributes
5. Shorten phrases
6. Preserve the highest-value verified feature or comparison phrase

Content removed from an old long Title enters a candidate pool only. It must re-pass Highlights type, evidence, decision-value, deduplication, and phrase-format checks. Do not fill 125 characters for its own sake.

Aim for at least two new buyer-decision information units by default. If only one high-value, strongly evidenced phrase deserves the space and needs complete expression, a single-phrase Highlight is valid when the exception reason is recorded.

---

# 3. Bullet Points Rules

## 3.1 Purpose and Format

Bullet Points must answer: "Why should the buyer choose this product?"

Format: `Decision Label: Natural sentence.`

Amazon may accept fewer bullets in some contexts, but this Generator outputs exactly 5. Each must be 10-255 characters.

## 3.2 Bullet Order

1. Bullet 1: Core differentiator / main purchase trigger
2. Bullet 2: Material / structure / trust signal
3. Bullet 3: Size / compatibility / technical spec
4. Bullet 4: Use case / usage boundary
5. Bullet 5: Package contents / before-you-buy confirmation

## 3.3 NLG Flow

1. Read Bullet purpose from module_contract
2. Select primary info_unit
3. Select secondary supporting info_unit
4. Select optional boundary or context info_unit
5. Compose a natural sentence using safe connective language
6. Deduplicate against Title and Item Highlights (replace verbatim phrases with synonyms)
7. Validate evidence traceability
8. Compress if over 255 characters

## 3.4 Bullet Roles

- primary: the main claim or fact
- secondary: supporting spec, material, structure, or compatibility detail
- boundary: usage boundary, fit limitation, or before-you-buy note
- context: safe scenario or buyer-relevant explanation

Audience or long scenario units must not become primary.

## 3.5 Bullet Enrichment

If a Bullet has fewer than 3 assigned info units, the Generator may pull additional units from the shared `bullet_generic` pool — only from verified_pool, matching the bullet's purpose, with sufficient evidence score, not already used in Title or Item Highlights.

## 3.6 Copy Rules

Do not output phrase stacks: `22-10 AWG. UL Listed. Tinned Copper.`

Compose natural sentences: `Supports 22-10 AWG wire ranges with tinned copper contacts and nylon insulation for crimped electrical connections.`

## 3.7 Forbidden in Bullet Points

- unverified performance or safety claims
- promotional or subjective wording
- competitor comparison
- warranty, refund language
- price or unit price
- raw buyer review quotes
- phrase-stack output format

## 3.8 Compression Order

1. Keep label
2. Keep primary info_unit
3. Keep critical number or spec
4. Shorten secondary explanation
5. Remove low-priority context
6. Preserve usage boundary

---

# 4. Cross-Module Rules

## 4.1 Module Separation

- Title: product identity, category, core spec
- Item Highlights: short attribute summary
- Bullet Points: explanation, buyer benefit, use boundary

## 4.2 Evidence Rules

All front-end claims must come from verified_pool or buyer_language_pool (perception only, not product fact).

- keyword_pool cannot support front-end claims
- pending_pool cannot support front-end claims
- forbidden_pool must never appear in any output

## 4.3 Price Rules

Price and unit price must not appear in Title, Item Highlights, Bullet Points, Product Description, or Backend Search Terms.

## 4.4 Duplication Rules

Priority of ownership: Title > Item Highlights > Bullet Points.

Bullets should explain WHY, not repeat WHAT.
