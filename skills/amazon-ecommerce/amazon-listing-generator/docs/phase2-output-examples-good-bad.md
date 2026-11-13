# Phase 2 Output — Good vs Bad Examples

---

## Example 1: info_units[].content

### ❌ BAD
```json
{
  "info_unit_id": "spec_001",
  "content": "Fits 22-10 AWG wires for secure, reliable crimping in automotive and marine applications."
}
```
**Why:** This is a listing sentence. Claims "secure", "reliable", "automotive and marine" are merged. Untraceable at module level.

### ✅ GOOD
```json
{
  "info_unit_id": "spec_awg_range",
  "content": "22-10 AWG",
  "type_tags": ["critical_spec", "compatibility"],
  "evidence_score": 10,
  "source": "user + competitor_product_details"
}
```
**Why:** Atomic fact. Can be routed to Title, Bullet, or Image independently.

---

## Example 2: Merge vs Split

### ❌ BAD (merged)
```json
{
  "info_unit_id": "spec_combo",
  "content": "Tinned copper, heat shrink, UL listed, 22-10 AWG, 200 pcs",
  "type_tags": ["hard_spec"]
}
```
**Why:** Five facts in one unit. Cannot route to specific modules.

### ✅ GOOD (split)
```json
{ "info_unit_id": "mat_tinned_copper", "content": "Tinned Copper", "type_tags": ["material"] },
{ "info_unit_id": "struct_heat_shrink", "content": "Heat Shrink Sleeves", "type_tags": ["material", "structure"] },
{ "info_unit_id": "cert_ul_listed", "content": "UL Listed", "type_tags": ["certification"] },
{ "info_unit_id": "spec_awg", "content": "22-10 AWG", "type_tags": ["critical_spec", "compatibility"] },
{ "info_unit_id": "pkg_200_pcs", "content": "200 Pieces", "type_tags": ["package_contents", "variant_spec"] }
```

---

## Example 3: Buyer Language vs Product Fact

### ❌ BAD
```json
{
  "info_unit_id": "buyer_001",
  "content": "These connectors are super easy to crimp and never come loose",
  "type_tags": ["hard_spec"],
  "evidence_score": 3
}
```
**Why:** Buyer language entered as a hard spec. "never come loose" is unverifiable.

### ✅ GOOD
```json
// In buyer_decision_path.purchase_triggers:
{
  "signal": "easy to crimp — no special tools needed",
  "importance": "high",
  "downstream_action": "Bullet 5 should mention standard crimper compatibility",
  "bound_modules": ["bullet_5", "image_3"],
  "evidence_source": "competitor positive reviews",
  "evidence_confidence": "medium"
}

// In verified_pool:
{
  "info_unit_id": "spec_crimp_type",
  "content": "Crimp-style terminals",
  "type_tags": ["hard_spec"],
  "evidence_score": 10,
  "source": "product_details"
}
```

---

## Example 4: Keyword vs Claim

### ❌ BAD
```json
{
  "info_unit_id": "kw_mixed",
  "content": "best spade terminal kit",
  "type_tags": ["search_synonym"],
  "evidence_score": 1
}
```
**Why:** "best" is a forbidden superlative. Claims and keywords mixed.

### ✅ GOOD
```json
// In keyword_layering.backend_keywords:
{ "keyword": "spade terminal", "intent_level": "synonym_backfill", "assigned_module": "backend_search_terms" }
{ "keyword": "crimp connector", "intent_level": "synonym_backfill", "assigned_module": "backend_search_terms" }

// These have NO evidence_score — they are not claims.
```

---

## Example 5: Pending vs Verified

### ❌ BAD
```json
{
  "info_unit_id": "claim_water_resistant",
  "content": "Water Resistant",
  "type_tags": ["performance_claim"],
  "evidence_score": 3,
  "source": "AI_inference"
}
```
**Why:** Low evidence + AI-inferred = cannot be verified. Marking as verified is misleading.

### ✅ GOOD
```json
// In pending_pool (via anchor_card.pending_verification):
{
  "info_unit_id": "pending_water_resistance",
  "content": "Water Resistant",
  "status": "pending",
  "evidence_gap": "No IP rating or test data available. Competitor listings claim 'water resistant' without certification.",
  "verification_suggestion": "Confirm IP rating with supplier or remove claim"
}
```

---

## Example 6: module_contracts required_info_units

### ❌ BAD
```json
{
  "module": "bullet_1",
  "required_info_units": ["spec_999_missing", "spec_awg"]
}
```
**Why:** `spec_999_missing` does not exist in info_router → C000 validation fail.

### ✅ GOOD
```json
{
  "module": "bullet_1",
  "required_info_units": ["spec_awg_range", "cert_ul_listed"]
}
```
**Why:** Both IDs exist in `info_router.info_units[]` and are verified.

---

## Example 7: content Atomicity

### ❌ BAD
```json
{ "content": "Available in 120, 220, 420, 650, and 1000 piece kits for any project size" }
```
**Why:** Fragment + marketing. "for any project size" is promotional.

### ✅ GOOD
```json
{ "content": "120, 220, 420, 650, 1000 Pcs", "type_tags": ["variant_spec", "package_contents"] }
```
**Why:** Atomic quantity list. Listing Generator adds the connective language.
