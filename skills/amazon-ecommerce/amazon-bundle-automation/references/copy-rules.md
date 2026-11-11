# Bundle title and five-bullet rules

Generate copy only from the Feishu row and the captured Amazon product-page evidence. The bundle image is not a source for specifications. These rules adapt the project's `amazon-listing-writer` semantic-question method and the `amazon-listing-generator` Title/Item Highlights/Bullet allocation rules to a multi-product Bundle. Five bullets use an evidence-constrained FABE-lite structure: verified Feature, supported Advantage or mechanism, buyer-relevant Benefit, and an explicit Evidence token drawn from the source facts.

## Evidence preparation

For each ASIN, capture the title, structured product overview facts, and `About this item` bullets. Split them into atomic facts such as product category, exact count, range, material, terminal type, tool mechanism, handle material, and supported use cases. Record the source ASIN and source text for every fact.

Exclude or downgrade:

- price, coupon, ranking, ratings, review count, sales velocity, and promotional language
- guarantees, warranties, money-back language, and seller service promises
- absolute words such as `indestructible`, `perfect`, `best`, `100%`, or `all standards`
- source-page claims that conflict across title, overview, variation state, or bullets

Use ordinary connective language such as `includes`, `with`, `and`, `for one workflow`, or `in one set`. Do not claim factory packaging, tested combined performance, universal compatibility, or a new certification unless separately verified for the combined offer.

## Selection-critical specification coverage

Before drafting, identify at least one selection-critical specification for each included product. A specification is selection-critical when a buyer needs it to choose the correct item rather than merely understand a benefit.

- For terminals and connectors, prioritize the exact AWG range, connector type, gender, and count.
- For tools, prioritize the exact supported AWG range and die/type compatibility ahead of the model number. A verified model is useful secondary identification, but it must not displace a verified fit range from the Title.
- Every included product's selection-critical specification must appear in either the Title or Item Highlights. A specification mentioned only in the five bullets does not satisfy this requirement.
- When the Title cannot naturally hold both products' specifications within 75 characters, put one product's specification in the Title and the other product's specification in Item Highlights.
- Keep distinct ranges distinct. Never compress two product ranges into an envelope or continuous range that no source product actually has. For example, `12-10 AWG` plus `16-14 AWG` must not become `16-10 AWG`.
- Add `spec_validation.required_groups` and, when needed, `spec_validation.forbidden_phrases` to `listing.json` so `build_result_fields.py` can enforce the chosen coverage before any write-back.

## Count allocation for different products

When the two ASINs are different product identities or categories, do not replace their individual counts with one aggregate count in the Title. An aggregate such as `590PCS Ring Terminals & Butt Connectors` is ambiguous because it does not tell the buyer how many pieces belong to each product.

- Prefer identity-bound counts when they fit: `260PCS Ring Terminals & 330PCS Butt Connectors`.
- If both identity-bound counts do not fit naturally within 75 characters, omit the aggregate count from the Title and place each product's exact count in Item Highlights.
- A combined count is acceptable only when the products share the same buyer-facing identity and the combined quantity is itself a meaningful, non-misleading variation fact; still preserve the component breakdown in Item Highlights or `WHAT'S INCLUDED`.
- For different-product bundles, add each component count as a required validation group. Use `scope: title` when the counts are intentionally title-owned, otherwise use the default Title-or-Item-Highlights scope. Add the ambiguous aggregate to `forbidden_title_phrases`.

## Repeated identical ASINs

When the same ASIN appears in two or more Bundle fields, treat every occurrence as one included sellable unit. Do not deduplicate the manifest, image, contents statement, or copy.

- Show the source product once for every ASIN occurrence in the Bundle main image.
- State the unit multiplier clearly, such as `2 Packs` or `2 x 100PCS`, so the buyer understands that two identical product units are included.
- A combined quantity may be used only when it is exact arithmetic from the verified per-unit quantity; retain the unit breakdown in Item Highlights or `WHAT'S INCLUDED`.
- Do not invent a factory multipack, special packaging, or combined certification. The repeated entries define quantity only.

## Title

- Use the requested output language; default to English.
- Always spell the brand exactly as lowercase `haisstronica` in every Bundle title, regardless of how the source page capitalizes it. Never output `Haisstronica`, `HAISSTRONICA`, or another capitalization.
- Clearly identify all included products. Express the relationship through natural product-name coordination such as commas, `&`, `and`, or `with`.
- Preserve verified brand, model, count, size, material, color, and compatibility facts when useful.
- Hard limit: 75 characters.
- Required: brand plus both product identities. Add a selection-critical count, range, model, or differentiator only when it fits naturally.
- When a crimping tool has a verified AWG range, put that range in the Title before its model number. Keep the model in Item Highlights or a bullet when both do not fit naturally; include both only when the Title remains clear and within 75 characters.
- Any count in a different-product Bundle title must be bound to the product it describes; do not lead with an unexplained aggregate count.
- Across the Title and Item Highlights together, cover at least one selection-critical specification for each included product.
- The first 50 characters should still make the Bundle identity understandable.
- Do not add price, discount, shipping, ratings, ranking, scarcity, guarantees, competitor names, or promotional language.
- Never use the words `Bundle` or `Pairing` in the Title, including for virtual bundles. Do not imply that products are factory-packed together unless `Bundle Facts` explicitly establishes that fact. Use direct product-name coordination; use `Kit` or `Set` only when it is natural, accurate, and adds buyer value.

## Item Highlights

- Hard limit: 125 characters.
- Format: concise comma-separated phrases, not a sentence.
- Title-owned identity facts must not be repeated without new decision information.
- Default to at least two new decision information units, such as connector range, terminal mix, adhesive-lined tubing, ratchet action, quick release, or handle construction.
- Do not use ambiguous unit grammar such as `3 AWG Ranges`; say `3 Wire Size Ranges` or list the verified range.

## Five bullets

Write exactly five distinct bullets in `DECISION LABEL: body` format. Each must be 10-255 characters and must not end with punctuation. A useful Bundle order is:

1. `WHAT'S INCLUDED` — exact Bundle contents and counts.
2. `FIT & RANGE` — connector range and tool range without implying unsupported universal compatibility.
3. `SEALED CONNECTIONS` — verified terminal/tubing construction and buyer-relevant outcome.
4. `CONTROLLED CRIMPING` — verified tool mechanism and handling facts.
5. `PROJECT USE` or `BEFORE YOU BUY` — supported tasks plus an important boundary when applicable.

### Evidence-constrained FABE-lite

Every bullet must answer one buyer question and compactly cover the following four functions. Do not print the letters `F`, `A`, `B`, or `E` in the customer-facing copy and do not force the bullet into four repetitive clauses.

- **Feature** — state at least one verified product or Bundle fact, such as exact contents, count, AWG range, connector type, material, construction, or tool mechanism.
- **Advantage** — explain what that feature or mechanism enables compared with not having that feature. The advantage must follow directly from the verified fact; do not introduce an unsupported competitor comparison, universal fit, combined-performance claim, or superlative.
- **Benefit** — connect the fact and advantage to a concrete buyer decision, workflow, handling, organization, installation, or selection outcome. Prefer specific utility over vague language such as `better results`, `more convenient`, or `professional quality`.
- **Evidence** — include at least one explicit source-backed evidence token in the bullet itself. Valid evidence tokens include an exact count, exact range, named material, connector identity, included component, or verified mechanism. Evidence means a traceable product fact, not promotional proof words such as `tested`, `proven`, `trusted`, or `guaranteed` unless separately supported.

The preferred writing pattern is:

`DECISION LABEL: [verified feature/evidence] + [supported mechanism or advantage] + [buyer-relevant benefit]`

Examples of acceptable logic:

- `WHAT'S INCLUDED: 260 ring terminals pair with 330 butt connectors to keep two connection formats together for mixed wiring tasks`
- `CONTROLLED CRIMPING: Ratcheting action maintains pressure through the crimp cycle, helping the user apply each verified die position with steadier control`

When a source supports a Feature and Evidence but does not support a distinct Advantage, use an accurate selection or use boundary as the middle link instead of inventing one. For example, state the separate supported AWG ranges and explain that buyers can confirm fit before purchase. A transparent boundary is preferable to a fabricated benefit.

Avoid copying an Item Highlights phrase as a full sentence. Do not repeat the same benefit across multiple bullets. If an expected fact is missing, omit it rather than generalizing.

## Evidence and claim safety

- Compatibility requires explicit source support or a user-supplied bundle fact.
- Do not create medical, safety, performance, environmental, certification, origin, or durability claims that are absent from the sources.
- Do not turn subjective source wording into an objective superlative.
- Do not claim accessories shown in an image are included unless the page text or `Bundle Facts` says so.
- Resolve conflicts in favor of the Feishu row's explicit bundle definition, while preserving source product facts. Flag irreconcilable conflicts instead of guessing.
- Keep the source snapshot so each material claim can be traced to a row fact or product page.
