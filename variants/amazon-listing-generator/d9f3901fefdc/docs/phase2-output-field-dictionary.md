# Phase 2 Output — Field Dictionary

> Quick lookup for every field in `phase2_output.json`.  
> What it means. What to put in it. What NOT to put.

---

## `_meta`

| Field | Type | Required | Description |
|------|------|:--:|------|
| `version` | `"1.0.0"` | ✅ | Schema version. Always `"1.0.0"` |
| `generated_at` | ISO timestamp | ✅ | When this analysis was produced |
| `keyword` | string | ✅ | The search keyword used for Phase 1 |
| `marketplace` | string | ✅ | e.g. `"amazon.com"` |
| `brand` | string | ✅ | Brand name |
| `phase1_build_id` | string | | Reference to Phase 1 scrape data |
| `analysis_engine` | `"claude"` | | Which AI produced this |
| `data_sources` | object | | Paths to scrape JSON and review CSV |

---

## `anchor_card`

### `product_identity`

| Field | Type | Example |
|------|------|------|
| `product_name` | string | `"haisstronica Nylon Spade Connectors Kit"` |
| `variant_form` | string | `"Compartmented plastic storage case"` |
| `category_path` | string[] | `["Industrial", "Electrical", "Spade Terminals"]` |
| `cluster_id` | string | `"A+E"` |
| `variation_structure` | object | `{ "piece_count": ["120", "220", "420"] }` |

### `confirmed_hard_specs[]`

| Field | Type | Example |
|------|------|------|
| `param_name` | string | `"Contact Material"` |
| `param_value` | string | `"Tinned Copper"` ← ATOMIC only |
| `source` | string[] | `["user"]` or `["competitor_product_details"]` |
| `confidence` | `"high" \| "medium" \| "low"` | `"high"` |
| `participate_in_competitor_matching` | boolean | `true` if used for competitor comparison |

### `pending_verification[]`

| Field | Type |
|------|------|
| `param_name` | string |
| `param_value` | string |
| `ai_inferred_value` | string |
| `inference_basis` | string |
| `requires_user_confirmation` | boolean |

### `target_user_scenario`

| Field | Type | Note |
|------|------|------|
| `user_profile` | string | One sentence |
| `primary_scenario` | string | Main use case |
| `secondary_scenarios` | string[] | |
| `purchase_motivation` | string | |
| `excluded_scenarios` | string[] | **REQUIRED** — what this product is NOT for |

---

## `competitor_grading`

### `p0_competitors[]`

| Field | Type |
|------|------|
| `asin` | string |
| `brand` | string |
| `product_fit_score` | 0-100 |
| `strategic_value_score` | 0-100 |
| `tier` | `"P0" \| "P1" \| "P2"` |
| `key_differences` | string[] |
| `learning_value` | string |

### `excluded[]`

| Field | Type |
|------|------|
| `asin` | string |
| `title` | string |
| `exclusion_reason` | string |

### `grading_rules_applied`

String array describing the tiering rules used.

---

## `parameter_matrix`

### `main_matrix[]`

| Field | Type | Example |
|------|------|------|
| `param_name` | string | `"Contact Material"` |
| `our_value` | string | `"Tinned Copper"` |
| `p0_values` | object | `{ "B08xxx": "Brass" }` |
| `direction_rule` | enum | `higher_better \| lower_better \| range_better \| match_better \| positional` |
| `result` | enum | `advantage \| parity \| disadvantage \| differentiated \| unconfirmed` |
| `buyer_importance` | enum | `high \| medium \| low` |
| `comprehensive_rating` | enum | `core_selling_point \| supporting_point \| category_must_answer \| differentiation_path \| strategic_weakness \| pending_verification \| ignorable` |

---

## `selling_point_ranking`

### `ranked_points[]`

| Field | Type | Range |
|------|------|:--:|
| `name` | string | |
| `buyer_decision_weight` | number | 0-10 |
| `lead_magnitude` | number | 0-10 |
| `replication_difficulty` | number | 0-10 |
| `short_char_clarity` | number | 0-10 |
| `buyer_understanding` | number | 0-10 |
| `search_expression_value` | number | 0-10 |
| `evidence_strength` | number | 0-10 |
| `total_score` | number | weighted 0-10 |
| `assigned_modules` | string[] | e.g. `["item_highlights", "bullet_2"]` |

### `category_must_answers`

String array of category-level must-have specs. **Content must be listing-ready atomic text**, not descriptive phrases.

---

## `differentiation_statement`

| Field | Type |
|------|------|
| `strategy` | `"frontal_surpass" \| "dimension_shift" \| "scene_exclusivity" \| "trust_clarity"` |
| `internal_statement` | string — for Contract only, NOT listing copy |
| `external_safe_statement` | string — safe expression direction for Listing Generator |
| `anti_positioning[]` | `{ direction: string, reason: string }` |
| `statement_evidence` | string[] |

---

## `buyer_decision_path`

### Signal objects (`purchase_triggers[]`, `purchase_blockers[]`, `trust_signals[]`, `misuse_risks[]`)

| Field | Type |
|------|------|
| `signal` | string — the buyer's actual concern, in buyer language |
| `importance` | `"high" \| "medium" \| "low"` |
| `downstream_action` | string — what the listing should do about it |
| `bound_modules` | string[] — which modules should address this |
| `evidence_source` | string |
| `evidence_confidence` | `"high" \| "medium" \| "low"` |

---

## `keyword_layering`

Four keyword arrays: `title_keywords`, `highlights_keywords`, `bullet_keywords`, `backend_keywords`.

| Field | Type |
|------|------|
| `keyword` | string — search keyword, NOT listing copy |
| `intent_level` | `"highest" \| "attribute_long_tail" \| "scene_detail" \| "synonym_backfill"` |
| `search_volume` | `"high" \| "medium" \| "low"` (optional) |
| `assigned_module` | string |

### `forbidden_pool_keywords`

String array of keywords that must NOT appear in any module (competitor brands, irrelevant categories).

---

## `info_router`

### `info_units[]`

| Field | Type | Example |
|------|------|------|
| `info_unit_id` | string | `"spec_contact_material"` |
| `content` | string | `"Tinned Copper"` ← **ATOMIC FACT ONLY** |
| `type_tags` | string[] | `["material"]` |
| `title_role` | string \| null | `"core_differentiator"` or null |
| `default_allowed_modules` | string[] | `["item_highlights", "bullet_2", "image_5"]` |
| `default_forbidden_modules` | string[] | `["title"]` |
| `default_priority` | 0-10 | |
| `evidence_score` | 0-10 | **Required for verified units** |
| `buyer_importance` | enum | `"high" \| "medium" \| "low"` |

### `title_structure`

| Field | Type |
|------|------|
| `required` | string[] — e.g. `["brand", "compound_category", "critical_spec"]` |
| `optional` | string[] |
| `priority_order` | string[] |

---

## `compliance_rules`

| Field | Type |
|------|------|
| `marketplace` | string |
| `rule_baseline_date` | string — `"2026-07-27"` |
| `char_limits` | object — title/highlights/bullet/search_terms |
| `banned_content` | string[] |
| `category_specific_bans` | string[] |
