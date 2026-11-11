# Chapter 22: VOC → Listing Copy — Complete Amazon Listing文案

## Chapter Goal
Translate all VOC insights from Chapters 0-21 into a complete, Seller-Central-ready Amazon listing across all five modules: Title, Item Highlights, Bullet Points, Product Description, and Backend Search Terms. This is the final handoff from VOC analysis to publishable listing copy.

## Required Input
- All preceding chapters (especially Ch 0: Synthesis, Ch 3: Personas, Ch 4: Selling Points, Ch 5: Pain Points, Ch 7: Opportunities, Ch 14: Scenes, Ch 15: JTBD)
- Dimensional stats from Appendix
- Uncertainty signals from Phase 1.5
- Competitor data (if available)
- `references/listing_rules.md` — CDQ compliance rule engine

## Output Structure

### 22.1 VOC → Copy Strategy Overview
- Core thesis (from Ch 0) → positioning anchor
- Top 3 buyer language phrases (from review vocabulary) → copy expression bank
- Persona alignment: which modules speak to which buyer segment

### 22.2 Title (≤75 chars)
```
Final text + char count + structure breakdown (brand + category + critical_spec)
```
- Keyword allocation: which 2-3 core words the title claims
- Why these words and not others (VOC evidence)

### 22.3 Item Highlights (≤125 chars)
```
Final text + char count + phrase breakdown
```
- Phrase ledger: phrase | factual class (`feature` / `benefit_led_feature` / `comparison_relevant_detail`) | decision role | evidence
- Cross-check: no Title information-unit repeats, no full sentences, no direct competitor comparisons
- Old-title overflow is a candidate pool only; every migrated phrase must re-pass Highlights eligibility
- First-75 audit: identify the decision-relevant phrase(s) visible within the first 75 characters; traffic-only prefixes fail
- Traffic audit: phrase | SellerSprite source scope | valid ABA rank | `target_asin_exact` / `parent_shared_revalidated` / rejected status

### 22.4 Bullet Points (exactly 5 × ≤255 chars)
Per-bullet breakdown:
```
B1: [Label] — text (char count)
    VOC anchor: review_id_1, review_id_2
    Buyer question this answers: "..."
```
- Bullet order rationale (why B1 is first, etc.)
- B5 boundary statement (what the product is and is NOT for)

### 22.5 Product Description (≤2000 chars)
```
Full HTML text + char count + paragraph count
```
- Scene narrative: which VOC scenes are woven in
- Experiential flow: how the buyer is guided from interest → trust → purchase intent

### 22.6 Search Terms (≤250 bytes)
```
Final text + byte count + ordered complete phrase list
```
- Allocation breakdown: 40% scenario | 25% spec variants | 15% alternatives | 10% accessories | 10% synonyms
- Complete-phrase audit: source complete phrase | whole phrase covered by one frontend module? | whole-phrase admission/exclusion reason
- Normalize only case, punctuation, and extra spaces. Do not use roots, stemming, singular/plural families, or shared words for duplicate checks
- Preserve every candidate phrase whole; never strip words or recombine fragments. Exclude only exact duplicate candidates or phrases already completely covered by one front-end module

### 22.7 Keyword Layer Map
Table showing the 4-layer keyword allocation:
| Layer | Module | Keywords | VOC Source |
|-------|--------|----------|------------|
| 1 | Title | ... | Core selling point from Ch 4 |
| 2 | Highlights | ... | Attribute tags from Appendix |
| 3 | Bullets | ... | Scene words from Ch 14 |
| 4 | Search Terms | ... | Synonyms/variants not in front-end |

### 22.8 CDQ Compliance Self-Check
- All 10 quality gates (from listing_copy_system.md)
- Any violations, warnings, or recommendations

### 22.9 VOC Traceability Table
| Module | Claim | VOC Evidence | Evidence Type |
|--------|-------|-------------|---------------|
| Title | "..." | review_id_X or stat | quote / stat / pattern |

## Rules
1. Every claim must be traceable to an approved or conditional claim-ledger source. Objective product facts may come from product-owner confirmation, specifications/BOM, certification, tests, Feishu, consistent current Listing data, or product images; VOC is required for buyer relevance and prioritization, not for proving every product fact
2. No CDQ red-line terms (best, amazing, cheap, etc.) in any module
3. Title ≤ 75 chars, Highlights ≤ 125 chars, exactly five bullets each ≤ 255 chars, Description ≤ 2000 chars, Search Terms ≤ 250 bytes
4. Cross-module information gain: Highlights do not repeat Title-owned brand, category, quantity, unit, range, gender, or core-spec information and add at least two new decision units
5. Bullets use buyer language, not marketing-speak
6. B5 must contain usage boundaries, never warranty/guarantee claims
7. All stats labeled per anti-hallucination methodology: [全量] / [采样, N=X] / [低信度]
8. If a claim cannot be traced → mark [需要确认] and do not fabricate data
9. Do not fill Highlights to 125 characters for its own sake; each phrase must be useful for selection, comparison, or differentiation
10. Highlights order is buyer decision value first, competitor difference as a weight, selection/scenario clarity next, and qualified traffic fill last; competitor-common category-critical attributes remain eligible but cannot be labeled unique
11. The first 75 Highlight characters must contain at least one `selection_relevant`, `comparison_relevant`, or `differentiating` phrase and must not be traffic-only
12. A Highlight traffic term needs a valid ABA rank and SellerSprite provenance from the target ASIN or a same-parent source revalidated against the child attributes; advertising terms alone do not qualify
