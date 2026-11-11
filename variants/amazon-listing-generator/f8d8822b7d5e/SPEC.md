# Amazon Listing Generator — System Specification

**Status:** FROZEN v1.0  
**Last Modified:** 2026-06-15  
**Changelog:** See end of document.  
**Rule Baseline:** July 27, 2026  
**Target Marketplace:** amazon.com (configurable)  

## Changelog

| Version | Date | Changes |
|:-------:|------|---------|
| v1.0 | 2026-06-15 | Initial release. All 5 phases specified. Schema frozen. |

> **Policy:** Phase logic changes require a new changelog entry. Additions (new appendices, test cases, tool configs) may be appended without a version bump.

## MVP Scope

| Scope | Phases | Deliverable |
|-------|:------:|-------------|
| **MVP** | Phase 1 + Phase 2 + Phase 3 | Basic Listing Pack (7 modules + QA report + traceability) |
| Enhancement A | Phase 2.5 | Review Deep → Review Delta Contract → Enhanced Listing Pack |
| Enhancement B | Phase 4 | Visual Deep → Visual Delta Contract → Visual-Enhanced Brief |

> MVP does **not** require Review Deep CSV or P0 image/A+ assets. It runs on browser extension data alone (L1 Search Page + L2 Detail Page + L2.5 Review Lite). Contract is generated from Review Lite signals (high/medium/low/unknown, no frequency), and Phase 3 outputs a complete Basic Listing Pack.

## Phase Summary

| Phase | Name | Core Mission |
|:-----:|------|-------------|
| 1 | Market Structure & Product Anchoring | Determine what the product is, which cluster it belongs to, and the candidate competitor pool |
| 2 | Competitor Tiering & Launch Strategy | P0/P1/P2/Excluded tiering, parameter matrix, selling point ranking, differentiation, buyer decision path, keyword layering, info allocator, Stage 3 Contract |
| 2.5 | Review Deep Enhancement | Use full Review data to complete buyer mindset, generate Review Delta Contract, drive Phase 3 local re-generation |
| 3 | Contract-Driven Listing Generation | No more analysis. Generate Title, Item Highlights, Bullets, Image Scripts, A+, Description, Backend Search Terms, QA report — purely from Contract |
| 4 | Visual Differentiation Enhancement | Based on P0 competitor image/A+ visual output, generate Visual Delta Contract, enhance image scripts and A+ visual execution direction, complete Anchor Card ⑧ Opportunity Gaps |

---

## 1. System Overview

### 1.1 Architecture

```
User Input (keyword / keyword+attrs / ASIN)
    │
    ├─ Phase 1: Market Analysis & Product Anchoring
    │   Input: keyword / keyword+attrs / ASIN
    │   Output: Basic Anchor Card + Candidate Competitor Pool (6 deliverables)
    │
    ├─ Phase 2: Competitor Tiering & Launch Strategy Blueprint
    │   Input: Basic Anchor Card + Candidate Competitor Pool
    │   Output: Stage 3 Generation Contract (9 modules)
    │
    ├─ Phase 2.5: Review Deep (parallel, can precede or follow Phase 3)
    │   Input: Full Review CSV (P0 5-10)
    │   Output: Review Delta Contract + Anchor Card ⑦ Buyer Mindset
    │
    ├─ Phase 3: Seven-Module Generation Engine
    │   Input: Stage 3 Generation Contract (v1 or v1-Enhanced)
    │   Output: Basic/Enhanced Listing Pack (7 modules + QA report + traceability)
    │
    └─ Phase 4: Visual Deep Analysis
        Input: P0 Visual Assets + Stage 3 Image/A+ Scripts
        Output: Visual Delta Contract + Anchor Card ⑧ Opportunity Gaps
```

### 1.2 Data Flow

```
Phase 1 ──Basic Anchor Card + Competitor Pool──→ Phase 2
Phase 2 ──Stage 3 Contract v1─────────────────→ Phase 3 ──Basic Pack
             │                                                    │
             └── Phase 2.5 (parallel) ──Delta──→ Phase 3 (re-gen)─┴──Enhanced Pack
                                                    │
Phase 4 ←── P0 Visuals + Image/A+ Scripts ────────→ Visual-Enhanced Brief
```

### 1.3 Anchor Card Progressive Filling

| Module | Fill Timing | Data Source |
|--------|:----------:|-------------|
| ① Product Identity | Phase 1 anchoring | Detail pages + user confirm |
| ② Confirmed Hard Specs | Phase 1 anchoring | Product Details |
| ③ Pending Verification | Phase 1 anchoring | AI inference |
| ④ Differentiation | Phase 2 | Competitor comparison |
| ⑤ Target User & Scenario | Phase 1 post-anchor | Detail pages + Review Lite |
| ⑥ Competition Boundary | Phase 2 | Tiered competitor pool |
| ⑦ Buyer Mindset | Phase 2.5 | Review Deep |
| ⑧ Opportunity Gaps | Phase 4 | Visual analysis |
| ⑨ Brand Perspective | Any time | User input |

---

## 2. Process Node Tasking

### 2.1 Responsibility Matrix

| Symbol | Responsibility |
|:------:|---------------|
| 🤖 | AI / LLM |
| 🖥️ | Browser Extension / Local Script |
| 👤 | User (manual input / confirmation) |
| 🔧 | Third-party Tool → CSV |

### 2.2 Phase 1 Nodes

```
Node 1.1 — Data Collection L1 (Search Page)
  Input:  keyword / keyword+attrs / ASIN
  Process: Browser extension searches, traverses Top 48-60 results
  Output:  search_page_data[]
  Fallback: < 10 results → prompt user to broaden keyword; extension failed → manual CSV upload
  Owner:   🖥️

Node 1.2 — Data Collection L2 (Detail Pages)
  Input:  filtered competitors from L1 (15-30)
  Process: Browser extension opens detail pages, extracts structured data + image URLs
  Output:  detail_page_data[] (image spec tables extracted later by 🤖 OCR, not 🖥️)
  Fallback: > 50% blocked → degrade to L1-only weak analysis
  Owner:   🖥️ (HTML data) + 🤖 (image OCR in Visual Lite step)

Node 1.3 — Search Intent Judgment
  Input:  search_page_data[Top 48-60]
  Process: AI applies 9 rules + weighted score (0-100)
  Output:  intent_label + intent_score + routing_recommendation
  Fallback: intent mixed → suggest Mode B (add attributes)
  Owner:   🤖

Node 1.4 — Product Type + Cluster Identification
  Input:  detail_page_data[] + Review Lite + Visual Lite (including 🤖 image OCR from image_urls[])
  Process: AI extracts attributes, discovers diff axes (4 rule layers), forms 3-8 clusters
  Output:  product_cluster_table + candidate_competitor_pool + visible_specs[]
  Fallback: < 3 clusters → re-extract diff axes; no match → suggest new keyword
  Owner:   🤖

Node 1.5 — User Anchoring
  Input:  product_cluster_table
  Process: User selects cluster (A/B/C) + optional correction ("but thickness is 10mm")
  Output:  locked_cluster_id + user_corrections
  Fallback: user not confirmed → pause; cluster/param conflict → echo conflict, let user decide
  Owner:   👤

Node 1.6 — Basic Anchor Card Generation
  Input:  locked_cluster_id + user_corrections + detail_page_data[]
  Process: AI generates Anchor Card modules ①②③⑤
  Output:  basic_anchor_card
  Fallback: insufficient data → mark unconfirmed params as pending (③)
  Owner:   🤖
```

### 2.3 Phase 2 Nodes

```
Node 2.1 — Competitor Re-scoring
  Input:  basic_anchor_card + candidate_competitor_pool
  Process: AI computes Product Fit Score + Strategic Value Score per competitor
  Output:  scored_competitor_pool
  Fallback: P0 count < 3 → Borderline P0 from 75-79; still insufficient → flag keyword/anchor issue
  Owner:   🤖

Node 2.2 — Competitor Tiering (P0/P1/P2/Excluded)
  Input:  scored_competitor_pool
  Process: Two-dim cross → four-tier lattice; P0 AND 7 rules, P1 OR 7 rules
  Output:  tiered_competitor_table
  Owner:   🤖

Node 2.3 — Parameter Comparison Matrix
  Input:  tiered_competitor_table (P0 only) + basic_anchor_card
  Process: AI builds 3 matrices (main/reference/risk), applies direction_rule, rates buyer importance
  Output:  parameter_matrix + comprehensive_ratings
  Owner:   🤖

Node 2.4 — Selling Point Priority
  Input:  parameter_matrix
  Process: Pre-filter (category_must_answer split) → Evidence gate → 4-dim weighted scoring → slot assignment
  Output:  selling_point_priority_table
  Owner:   🤖

Node 2.5 — Differentiation Statement
  Input:  P0 positioning extraction + parameter_matrix + selling_point_priority
  Process: 4 strategies (entry gate → score → select highest) + anti-positioning + internal/external dual
  Output:  differentiation_statement_package (8 sub-modules)
  Owner:   🤖

Node 2.6 — Buyer Decision Path
  Input:  Review Lite + P0 Listing structure + Q&A signals
  Process: 4 signal types → 3 factor layers → downstream action binding
  Output:  buyer_decision_path (9 sub-modules)
  Owner:   🤖

Node 2.7 — Keyword Layering + Info Allocator + Validator
  Input:  basic_anchor_card + selling_point_priority + buyer_decision_path
  Process: 4-layer keyword assignment + 17-tag info unit allocation + 10-step Title↔Highlights validator
  Output:  keyword_layer_table + info_allocation_map + validation_pass
  Owner:   🤖

Node 2.8 — Stage 3 Contract Assembly
  Input:  all Phase 2 outputs
  Process: AI assembles environment + global_constraints + module_contracts ×7 + routing_table + validation_rules + compression_rules
  Output:  stage_3_contract_v1
  Owner:   🤖
```

### 2.4 Phase 2.5 Nodes (Enhancement A)

```
Node 2.5.1 — Review Deep Data Load
  Input:  Review CSV (P0 5-10, third-party export)
  Process: Data cleaning → language filter → time bucketing (12m/24m/24m+)
  Output:  cleaned_review_dataset + time_weighted_corpus
  Fallback: CSV empty → skip, output Review Lite only; format mismatch → prompt user for template
  Owner:   🔧→🤖

Node 2.5.2 — Buyer Language + Signal Extraction
  Input:  cleaned_review_dataset
  Process: Extract buyer native language (dual-layer raw→safe), positive drivers, negative root causes, decision factor validation
  Output:  buyer_language_corpus + signal_quality_scored[]
  Owner:   🤖

Node 2.5.3 — Review Delta Contract Generation
  Input:  signal_quality_scored[] + stage_3_contract_v1
  Process: Map signals to scope → generate JSON Patch operations → resolve pending pool → list affected modules
  Output:  review_delta_contract
  Owner:   🤖
```

### 2.5 Phase 3 Nodes (MVP core)

```
Node 3.1 — Contract Parse
  Input:  stage_3_contract (v1 or v1-Enhanced)
  Process: Extract environment + global_constraints + module_contracts ×7 + routing_table + validation_rules
  Output:  verified_pool + pending_pool + forbidden_pool + routing_table + module_contracts[]
  Owner:   🤖

Node 3.2-3.8 — Module Generation (7 modules)
  Input:  parsed_contract + routing_table
  Process: Per module: filter info_units from routing_table → fill required slots → apply forbidden → format → validate
  Output:  title, item_highlights, bullets[5], image_scripts[7], aplus_content, product_description{html,plain}, backend_search_terms
  Owner:   🤖

Node 3.9-3.11 — Cross-module Validation + Compression + Re-validation
  Input:  all_7_modules
  Process: 10-item cross check → auto-compress over-char → re-validate (must not lose required coverage)
  Output:  validated_listing_pack + compression_log
  Owner:   🤖

Node 3.12 — Final Output Assembly
  Input:  validated_listing_pack + compression_log
  Process: Assemble 11-section deliverable
  Output:  basic_listing_pack (or enhanced_listing_pack)
  Owner:   🤖
```

### 2.6 Phase 4 Nodes (Enhancement B)

```
Node 4.1 — P0 Visual Sampling
  Input:  P0 competitor image/A+ assets
  Process: Structured extraction → main image / secondary images / A+ layers
  Output:  visual_feature_cards[per P0]
  Owner:   👤→🤖 (manual screenshot → AI extraction)

Node 4.2-4.6 — Visual Pattern Analysis
  Input:  visual_feature_cards[]
  Process: Homogeneity identification (≥70% threshold) → Gap axis (5-gate) → Pitfall detection → Best practice extraction (reference_pattern)
  Output:  visual_analysis_findings
  Owner:   🤖

Node 4.7-4.8 — Visual Delta + Opportunity Gaps
  Input:  visual_analysis_findings + stage_3_image_scripts + stage_3_aplus
  Process: Generate Visual Delta Contract → Anchor Card ⑧ (verified → direct; pending → backlog)
  Output:  visual_delta_contract + anchor_card_⑧
  Owner:   🤖

Node 4.9-4.10 — Visual Enhancement Injection
  Input:  stage_3_image_scripts + stage_3_aplus + visual_delta_contract
  Process: Inject only visual fields (visual_composition / avoid_pattern / brand_style / designer_notes); content_feedback reported separately
  Output:  visual_enhanced_image_scripts + visual_enhanced_aplus
  Owner:   🤖
```

### 2.1 Phase 1: Market Analysis & Product Anchoring

**Input Modes:**

| Mode | Input | Example |
|------|-------|---------|
| A — Market Research | keyword | `yoga mat` |
| B — Precise Positioning | keyword + attributes | `yoga mat, natural rubber, 8mm` |
| C — Reverse Anchoring | ASIN | `B0XXXXX` |

**Data Collection (4 layers):**

| Layer | Scale | Tool | Speed |
|-------|-------|------|-------|
| L1 Search Page | 48-60 | Browser Extension | Seconds |
| L2 Detail Page | 15-30 | Browser Extension | Minutes |
| L2.5 Review Lite | 15-30 | Browser Extension (on-page) | Low-extra |
| L3 Review Deep | 5-10 | Third-party → CSV | Hours |

**Deliverables (6):**

| # | Deliverable | Purpose |
|---|-------------|---------|
| ① | Search Intent Judgment | Route decision (continue / change keyword) |
| ② | Product Type Distribution | Confirm Amazon's understanding of keyword |
| ③ | Product Cluster Table | User selects product cluster |
| ④ | Candidate Competitor Pool | Input to Phase 2 |
| ⑤ | Basic Anchor Card | Lock "what my product is" |
| ⑥ | Exception & Confidence Report | Which conclusions are reliable |

### 2.2 Phase 2: Competitor Tiering & Launch Strategy Blueprint

**Input:**
- Basic Anchor Card (modules ①②③⑤)
- Product Cluster Table
- Candidate Competitor Pool (15-30)
- Review Lite, Visual Lite
- Brand Constraints (module ⑨)
- Amazon Rules Module (rules.md)

**Deliverables (9 modules):**

| # | Module | Drives |
|---|--------|--------|
| ① | Competitor Tiering Table (P0/P1/P2/Excluded) | Comparison scope |
| ② | Parameter Comparison Matrix (3 matrices + direction_rule) | Selling point ranking |
| ③ | Selling Point Priority (evidence gate + 4-dim scoring) | Title/Highlights/Bullet fill |
| ④ | Differentiation Statement (4 strategies + anti-positioning) | A+ modules + main image direction |
| ⑤ | Buyer Decision Path (4 signal types + 3 factor layers) | Bullet order + Image sequence |
| ⑥ | Keyword Layering (4 layers + forbidden pool) | Search Terms + Highlights pool |
| ⑦ | Listing Info Allocator + Title↔Highlights Validator | Module slot fill + dedup |
| ⑧ | New Rules Compliance Audit | Global compliance red lines |
| ⑨ | Stage 3 Generation Contract | **Phase 3 sole input** |

### 2.3 Phase 2.5: Review Deep

**Input:** Full Review CSV (P0 5-10 competitors)

**Two paths:**

```
Path A (Review Deep before Phase 3):
  Contract v1 + Review Deep → Contract v1-Enhanced → Phase 3 Enhanced Pack

Path B (Review Deep after Phase 3):
  Phase 3 Basic Pack → Review Deep → Review Delta Contract → Phase 3 local re-gen
```

**Deliverables (4):**

| # | Deliverable | Purpose |
|---|-------------|---------|
| ① | Anchor Card ⑦ Buyer Mindset | Buyer language repository |
| ② | Review Delta Contract | Drive Phase 3 local re-generation |
| ③ | Re-gen Instructions (affected_modules + priority + change_type) | Phase 3 execution checklist |
| ④ | Signal Quality Log (low / product_specific signals) | Manual review |

### 2.4 Phase 3: Seven-Module Generation Engine

**Input:** Stage 3 Generation Contract (v1 or v1-Enhanced)

**12-step flow:**

```
Step 1  Contract Parse → 3 pools + routing_table
Steps 2-8 Module generation (7 modules)
Step 9  Cross-module Validation (10 checks)
Step 10 Auto-compression
Step 11 Re-validation
Step 12 Output package
```

**Rule:** Phase 3 must not introduce any new claim, keyword group, use case, competitor comparison, or product attribute not present in the Contract. Every sentence must trace back to a verified_info_unit or safe_connective_language.

**Deliverables:**

| # | Module | Constraints |
|---|--------|-------------|
| M1 | Title | ≤75 chars, Brand+Category/Compound Category+dynamic selection field(s) |
| M2 | Item Highlights | ≤125 chars, comma-separated phrases, no full sentences |
| M3 | Bullet Points ×5 | 10-255 chars each, [Decision Label]: format |
| M4 | Image Scripts ×7 | 10-field executable brief |
| M5 | A+ Content | No competitor reference; strategy-driven modules |
| M6 | Product Description | HTML + Plain Text dual versions |
| M7 | Backend Search Terms | ≤250 bytes, space-separated, lowercase |

Plus: QA Report + Compression Log + Traceability Table + Pending Verification List

### 2.5 Phase 4: Visual Deep Analysis

**Input:**
- P0 competitor image/A+ assets
- Stage 3 Image Scripts
- Stage 3 A+ Content
- Stage 3 Generation Contract
- Brand visual constraints

**10-step flow:**

```
Step 1  P0 Visual Sampling (main / secondary / A+ layers)
Step 2  Visual Feature Structuring (per-competitor card)
Step 3  Visual Homogeneity Axis Identification (≥70% high / 50-69% med / <50% low)
Step 4  Visual Gap Axis Identification (5-gate threshold)
Step 5  Visual Pitfall/Misalignment Detection
Step 6  Visual Best Practice Extraction (reference_pattern format)
Step 7  Anchor Card ⑧ Opportunity Gap Generation
Step 8  Visual Delta Contract Generation
Step 9  Inject into Stage 3 Image/A+ Scripts (visual fields only)
Step 10 Output Visual-Enhanced Brief (6 deliverables)
```

**Scope:** `visual_enhancement_only` — cannot modify Title, Highlights, Bullets, Description, Search Terms, info_units, selling point ranking, differentiation strategy.

---

## 3. Core Data Structures

### 3.1 Anchor Card

```
Anchor Card = {
  ① product_identity: {
    product_name, variant_form, category_path, cluster_id, variation_structure
  }
  ② confirmed_hard_specs: [{
    param_name, param_value, source, confidence, participate_in_competitor_matching
  }]
  ③ pending_verification: [{
    param_name, ai_inferred_value, inference_basis, requires_user_confirmation
  }]
  ④ differentiation: {
    core_selling_point,
    supporting_points[],
    diff_axis_position,
    vs_competitor_statement        // Phase 2 generates formal version
  }
  ⑤ target_user_scenario: {
    user_profile,
    primary_scenario,
    secondary_scenario,
    purchase_motivation,
    excluded_scenarios[]           // REQUIRED
  }
  ⑥ competition_boundary: {
    direct_competitor_rules,
    weak_competitor_rules,
    excluded_product_types,
    price_band,
    brand_tone
  }
  ⑦ buyer_mindset: {              // Phase 2.5
    buyer_native_language,
    positive_drivers,
    negative_root_causes,
    validated_decision_factors,
    satisfaction_signals
  }
  ⑧ opportunity_gaps: {           // Phase 4
    verified_opportunities[],
    pending_backlog[]
  }
  ⑨ brand_perspective: {         // User optional, any time
    brand_story_angle,
    tone_constraints,
    banned_words[],
    visual_content_style
  }
}
```

### 3.2 Stage 3 Generation Contract

```
Stage 3 Contract = {

  environment: {
    marketplace, language, category_type, unit_system, variation_scope
  }

  global_constraints: {
    brand, brand_tone, banned_words[],
    anti_positioning[],           // Phase 2 → Phase 3 generation no-fly zones
    compliance_red_lines[],
    char_limits: { title_max, highlights_max, bullet_max, search_terms_max_bytes },
    evidence_gates: { title: 8, highlights: 6, bullet_main: 6, image_aplus: 6, spec_area: 4 },
    verified_info_pool: [],
    forbidden_info_pool: [],
    pending_verification_pool: [],
    safe_connective_language: { allowed[], forbidden[] }
  }

  module_contracts: {
    title_contract,
    item_highlights_contract,
    bullet_contracts[5],
    image_script_contracts[7],
    aplus_contract,
    product_description_contract,
    backend_search_terms_contract
  }

  routing_table: [
    {
      info_unit_id, content, type, type_tags[],
      allowed_modules[], required_module, forbidden_modules[],
      priority (0-10), compression_order, title_role
    }
  ]

  validation_rules: {
    char_validation, evidence_validation, anti_positioning_validation,
    banned_words_validation, semantic_duplicate_check,
    title_highlights_relation_check, cross_module_keyword_check,
    claim_source_traceability_check, unit_system_check,
    required_info_coverage_check, buyer_decision_coverage_check,
    overclaim_check, underclaim_check
  }

  compression_rules: {
    title_compression_order, highlights_compression_order,
    bullet_compression_order, search_terms_byte_optimization,
    cannot_delete_list, delete_first_list
  }
}
```

### 3.3 Module Contract (per module)

```
Module Contract = {
  module,                          // "bullet_1" | "image_3" | ...
  purpose,                         // "purchase_trigger_1 + category_must_answer"
  required_info_units: [],         // info_unit_ids that MUST appear
  forbidden_info_units: [],        // info_unit_ids that MUST NOT appear
  evidence_min: (0-10),
  max_chars: (number),
  tone: "",                        // "clear, factual, non-promotional" | ...
  fallback_if_missing: ""          // fallback strategy if required info is absent
}
```

### 3.4 Review Delta Contract (Phase 2.5)

```
Review Delta Contract = {

  meta: {
    version, base_contract_id, delta_source, generated_at,
    review_scope: { p0_asin_count, total_reviews, english_reviews_used, recent_12m_reviews },
    confidence
  }

  signal_summary: {
    upgraded_decision_factors: [],
    downgraded_decision_factors: [],
    new_purchase_triggers: [],
    new_purchase_blockers: [],
    new_misuse_risks: [],
    buyer_language_terms: [],
    risk_flags: []
  }

  routing_table_updates: [
    {
      op: "add | modify | remove",
      info_unit_id, content, safe_expression,
      type: "buyer_language | purchase_blocker | search_synonym | misuse_risk",
      allowed_modules: [], forbidden_modules: [],
      priority: 0-10,
      source_summary: { review_count, asin_coverage, rating_distribution, recency },
      confidence
    }
  ]

  module_contract_patches: [
    { op: "replace | append | remove", path, value, old_value, reason, source_signal_id }
  ]

  pending_pool_updates: [
    {
      info_unit_id, claim_type, old_status,
      new_status: "buyer_validated | still_pending | risk_detected",
      reason, evidence_score_delta
    }
  ]

  forbidden_pool_updates: [
    { op: "add", term_or_claim, reason }
  ]

  affected_modules: [
    { module, priority: "high | medium | low", change_type, reason }
  ]

  validation_requirements: [
    "affected_module_self_check",
    "semantic_duplicate_check",
    "forbidden_pool_scan",
    "anti_positioning_scan",
    "claim_traceability_check",
    "required_info_coverage_check"
  ]
}
```

### 3.5 Visual Delta Contract (Phase 4)

```
Visual Delta Contract = {

  meta: {
    version: "visual_v1",
    base_listing_pack: "stage3_output_v1",
    scope: "image_aplus_visual_enhancement_only",
    source: "P0 visual sampling"
  }

  visual_competitor_map: [
    {
      asin, main_image_pattern, secondary_image_patterns: [],
      aplus_patterns: [], visual_strengths: [], visual_weaknesses: [],
      confidence
    }
  ]

  visual_homogeneity_axes: [
    { axis, p0_coverage, risk: "high sameness", recommendation }
  ]

  visual_gap_axes: [
    {
      gap, buyer_value, related_info_units: [],
      recommendation, evidence_status: "verified | pending"
    }
  ]

  visual_delta_patches: [
    { op: "modify | append", path, value, old_value, reason }
  ]

  anchor_card_opportunity_updates: [
    { opportunity_type, content, suggested_action, affected_modules: [] }
  ]

  content_feedback_to_contract: [
    {
      issue, affected_module, recommendation,
      severity: "high | medium",
      requires_stage2_review: boolean
    }
  ]
}
```

---

## 4. Key Field Schemas

### 4.1 Image Script (10-field executable brief)

```
image_script = {
  image_id:           "image_1".."image_7",
  content_goal:       "Phase 3 assigned info task",
  visual_goal:        "visual problem this image solves",
  visual_composition: "framing suggestion — angle, comparison, reference object, background",
  copy_density:       "none | minimal_label | infographic",
  copy_candidate:     "allowed text (must be none for main image)",
  brand_style:        "brand colors, typography vibe, icon style",
  avoid_pattern:      "specific competitor homogeneity to avoid",
  proof_needed:       "real photography / test / certification / structural diagram",
  designer_notes:     "additional execution guidance for designer"
}
```

### 4.2 Info Unit Routing Entry

```
routing_entry = {
  info_unit_id,                   // unique id
  content,                        // the info unit content
  type_tags: [],                  // multiple type tags allowed
  title_role: (single),           // only one role in title
  allowed_modules: [],            // which modules can use this
  required_module: (string|null), // mandatory placement
  forbidden_modules: [],          // which modules cannot use this
  priority: 0-10,                 // fill priority
  compression_order: "不可删 | 可删低 | 可删中 | 禁止 | condition:if_differentiator_overlaps_critical_spec"
}
```

### 4.3 Buyer Signal (6-field quality)

```
buyer_signal = {
  signal,                         // signal description
  raw_review_count,
  weighted_count,
  asin_coverage: "X/Y",
  recent_12m_count, recent_13_24m_count, older_count,
  recent_sample_sufficient: boolean,
  extended_window_used: boolean,
  rating_distribution,
  confidence: "high | medium | low | product_specific"
}
```

### 4.4 Buyer Native Language (dual-layer)

```
buyer_language_unit = {
  raw_buyer_phrase,               // original — internal reference only
  safe_expression,                // rewriten — can enter frontend
  compliance_status: "safe | needs_review | forbidden",
  compliance_issues: [],          // reasons if not safe
  allowed_modules: []
}
```

### 4.5 reference_pattern

```
reference_pattern = {
  reference_pattern_id,
  useful_principle,               // design principle worth learning
  avoid_copying,                  // specific elements NOT to copy
  originality_requirement         // must use brand colors, different composition, etc.
}
```

---

## 5. Evidence Gates & Exception Degradation

### 5.1 Evidence Gate Table

| Position | Minimum Evidence |
|----------|:---------------:|
| Title core_differentiator | ≥ 8 |
| Item Highlights | ≥ 6 |
| Bullet main selling point | ≥ 6 |
| Image / A+ strong expression | ≥ 6 |
| Spec area neutral expression | ≥ 4 |
| Pending verification list | < 6 but buyer importance high |

### 5.2 Claim Type Evidence Requirements

| Claim Type | Title | Highlights/Bullet |
|-----------|:-----:|:-----------------:|
| brand/category | Anchor confirmed | Anchor confirmed |
| hard_spec | ≥ 8 (core) | ≥ 6 |
| performance_claim | ≥ 8 | ≥ 8 or weakened |
| certification | Must have explicit certificate/source | Must have explicit certificate/source |
| scenario_claim | ≥ 6 + not violate anti-positioning | ≥ 6 |
| benefit_claim | ≥ 6, must not absolutize | ≥ 6 |
| AI inference | **FORBIDDEN** | **FORBIDDEN** |

### 5.3 Pending Pool State Flow

```
pending
  ├─ buyer_perception claim → buyer_validated (only buyer language)
  │     ✅ "buyers frequently mention grip"
  │     ❌ "slip-resistant certified"
  ├─ hard_spec/cert/performance → still_pending (cannot be upgraded by Review Deep)
  └─ contradiction detected → risk_detected (not frontend)
```

### 5.4 Exception Degradation Table (14 scenarios)

| Layer | Scenario | error_code | Trigger | Severity |
|-------|----------|-----------|---------|:--------:|
| Collection | < 10 results | LOW_SEARCH_RESULTS | < 10 results | L1 |
| Collection | Ad-dominated | AD_DOMINATED | Top20 ads ≥ 12 | L1/L2 |
| Collection | Detail page blocked | DETAIL_PAGE_BLOCKED | Success rate < 50% | L1/L2 |
| Collection | Extension failed | EXTENSION_FAILED | No data | L2/L3 |
| Analysis | < 3 competitors | INSUFFICIENT_COMPETITORS | Insufficient | L2 |
| Analysis | No cluster match | NO_CLUSTER_MATCH | Match < 50% | L2 |
| Analysis | No dominant cluster | NO_DOMINANT_CLUSTER | All < 10% | L2 |
| Analysis | No diff axes | NO_DIFF_AXES | Homogeneous | L1/L2 |
| Data | Review CSV empty | REVIEW_CSV_EMPTY | No content | L1 |
| Data | Review sample low | REVIEW_SAMPLE_LOW | < 100 | L1 |
| Data | CSV format error | CSV_FORMAT_ERROR | Missing fields | L1/L3 |
| Interaction | User not confirmed | USER_NOT_CONFIRMED | Anchor not locked | L2 |
| Interaction | Cluster/param conflict | CLUSTER_PARAM_CONFLICT | Field conflict | L2 |
| Interaction | ASIN unavailable | ASIN_UNAVAILABLE | Page 404 | L1/L3 |

### 5.5 Exception Field Structure (10 fields)

```
exception = {
  error_code, layer, severity: "L0 | L1 | L2 | L3",
  trigger_condition, user_message, fallback_action,
  required_user_action: boolean, confidence_impact: "%",
  resume_point
}
```

### 5.6 Eight Iron Rules

1. On collection failure → degrade scope, never fabricate data
2. Insufficient search intent → no forced conclusions
3. < 3 valid competitors → no formal competitor conclusions
4. Insufficient Review data → no frequency conclusions, qualitative only
5. AI inference → never enters confirmed hard specs
6. Anchor/data conflict → must echo conflict, never auto-override user choice
7. ASIN unavailable → must mark status, never supplement with prior knowledge
8. Every degradation → must report confidence impact

### 5.7 Exception Interaction Template

```
Current status: what happened
  ↓
Found/Confirmed: what we do have
  ↓
Judgment: likely cause
  ↓
Actionable options: A/B/C/D (user can choose without understanding internals)
```

---

## 6. Contract JSON Patch Specification

### 6.1 Operations

| op | Scope | Use Case |
|----|-------|---------|
| `replace` | module_contract field | Correct tone, image_goal, purpose |
| `append` | required_info_units / forbidden_info_units | Add new buyer language or blocker response |
| `remove` | routing_table entry or module_contract binding | Risk correction or degradation |
| `add` | routing_table new info_unit | Buyer language injection |
| `modify` | visual_composition, visual_layout | Visual enhancement (Phase 4 only) |

### 6.2 Two-Layer Remove Semantics

```
routing_table remove:
  → Info unit is globally removed, all modules can no longer reference it
  → Use for: risk correction (claim disproven by Reviews) or evidence degradation

module_contract_patches remove:
  → Removed from specific module only
  → Info unit remains available in other modules
  → Use for: claim unsuitable for a specific module's expression context
```

### 6.3 Three Paths for Info Unit Changes

```
Info unit itself is unsafe:
  → routing_table: restrict or remove
  → pool: verified → risk_detected or still_pending
  → module_contract_patches: remove from ALL bound modules

Info unit is safe but unsuitable for a module:
  → module_contract_patches: remove from that module only
  → routing_table: unchanged, pool: unchanged

Info unit priority downgraded:
  → routing_table: modify priority or mark deprecated
  → no remove
```

### 6.4 Delta-aware Validation (Phase 2.5 → Phase 3 re-gen)

Not full re-validation, but 5 targeted checks:

1. Affected module self-check (char / evidence / tone / safe_connective_language)
2. Affected ↔ adjacent module interface check (new duplicates)
3. Global lightweight scan (forbidden / anti-positioning / traceability)
4. Required info coverage must NOT decrease
5. Buyer Decision Coverage must NOT decrease

---

## 7. Final Deliverable Templates

### 7.1 Phase 3 Full Output

```
# Listing: [Product Name]

## 1. Title
[≤75 chars]

## 2. Item Highlights
[≤125 chars, comma-separated phrases]

## 3. Bullet Points
### Bullet 1: [Decision Label]: ...
### Bullet 2: ...
### Bullet 3: ...
### Bullet 4: ...
### Bullet 5: ...

## 4. Image Scripts
### Image 1 (Main)
### Image 2-7 (each with 10-field card)

## 5. A+ Content
[Module combo + content description]

## 6. Product Description
### HTML Version
### Plain Text Version

## 7. Backend Search Terms
[≤250 bytes, space-separated, lowercase]

## 8. QA Report
[Passed / Failed items + Fix records]

## 9. Compression Log
[What compressed / Why / Re-validation result]

## 10. Traceability Table
[Each info_unit → which module → Contract source → evidence level]

## 11. Suggested Verification List
[Pending pool items / Verification suggestions / Affected modules]
```

### 7.2 Phase 4 Enhanced Output

Additional deliverables appended to Phase 3 output:

```
## 12. Visual-Enhanced Image Scripts
[Phase 3 scripts × Visual Delta — 10 fields per image]

## 13. Visual-Enhanced A+ Content
[Phase 3 A+ × Visual Delta]

## 14. Visual Competitor Map
[P0 visual feature comparison table]

## 15. Opportunity Gaps (Anchor Card ⑧)
[Verified → direct; Pending → backlog]

## 16. Content Feedback to Contract
[Text module issues found but not modified by Phase 4]
```

---

## Appendices

### A. 17 Info Unit Type Tags

| Tag | Default Placement | | Tag | Default Placement |
|-----|-------------------|---|-----|-------------------|
| `brand` | Title (required) | | `compatibility` | Highlights / Bullet |
| `category` | Title (required) | | `scenario` | Highlights / Bullet |
| `compound_category` | Title (allowed) | | `audience` | Bullet / A+ |
| `core_differentiator` | Title (priority) | | `package_contents` | Highlights / Image / Bullet |
| `critical_spec` | Title (priority) | | `benefit_claim` | Bullet / Image |
| `variant_spec` | Title / Highlights | | `search_synonym` | Backend / Bullet |
| `material` | Highlights | | `risk_claim` | Pending / Forbidden |
| `certification` | Highlights / Bullet | | `promo_or_subjective` | **DELETE** |
| `performance_metric` | Title / Highlights | | | |

Rule: `type_tags` can be multiple; `title_role` must be single.

### A.1 Title and Item Highlights Joint Gate

- Item Highlights are not a differentiation-only field. Rank eligible phrases by buyer decision value first, use competitor scarcity or superiority only as a weighting factor, then add selection/scenario clarity, and use traffic terms only as the final optional layer.
- Product sources decide whether an objective fact may be written; Review/Q&A decide buyer relevance and order; competitor evidence decides whether the fact may be called differentiating. A fact does not require VOC repetition, but it must be traceable, scope-safe, and conflict-free.
- Product fact status: `confirmed`, `source_consistent`, `conditional_scope`, or `conflicted`. `conflicted` facts are forbidden; `conditional_scope` facts must stay within the verified child/version boundary.
- Title ≤75 chars and Highlights ≤125 chars. The first 75 Highlight characters must contain at least one `selection_relevant`, `comparison_relevant`, or `differentiating` phrase and must not consist only of traffic terms.
- Shared grammar words are allowed. Reject repeated Title-owned information units: brand, category identity, quantity, unit, range, gender, and core specification. A shared category root is allowed only when the Highlight phrase adds a new objective decision unit.
- A traffic term requires a valid ABA rank and SellerSprite provenance from either the target ASIN (`target_asin_exact`) or the same parent after child-attribute revalidation (`parent_shared_revalidated`). Advertising terms and unranked search phrases are language references, not traffic terms.
- Do not fill the 125-character allowance with low-value content. A short, decision-complete Highlight is valid.

### A.2 Backend Search-Term Complete-Phrase Gate

- Deduplicate qualified candidates as complete phrases, not by roots, stems, singular/plural families, or shared individual words. Normalize only case, punctuation, and extra spaces.
- Exclude a candidate only when the whole normalized phrase appears contiguously in Title, Highlights, one Bullet, or Description. Frontend `wire connectors` does not exclude `marine wire connectors`, and it does not make `wiring connectors` a duplicate.
- Preserve every source candidate whole. Never strip frontend-covered words from a phrase, publish a remainder, or recombine fragments from separate source phrases.
- Remove only exact duplicate normalized candidate phrases. Product type, specification, color, gender, brand, ASIN, and fact-conflict gates still apply.
- Fit complete phrases into the ≤250-byte field by candidate priority. If a phrase does not fit, skip the entire phrase. Preserve an audit chain: source complete phrase -> full frontend coverage result -> whole-phrase admission or exclusion reason.

### B. Search Intent Judgment Rules (9 rules)

**Step 1 — Intent Purity:**
- Top10 mainstream ≥ 70% AND Top20 ≥ 60% → **Intent clear**
- Top10 50-69% OR Top20 45-59% → **Intent semi-clear**
- Top10 < 50% AND Top20 no single type > 45% → **Intent mixed**
- Top20 ≥ 4 non-substitutable types → **Keyword too broad**

**Step 2 — Ad Signals:**
- Sponsored ≥ 30% of Top20 → **High commercial competition**
- Sponsored/Organic alignment ≥ 70% → **Ad intent consistent**
- Organic concentrated but Sponsored scattered → **Natural intent clear, ads distracting**

**Step 3 — Market Structure:**
- Mainstream ≥ 70% + differences in 1-3 params → **High homogeneity**
- Mainstream ≥ 60% + ≥ 3 stable sub-clusters → **Intent clear but clusters diverse**

**Weighted Score (0-100):** Mainstream ratio 35% + Organic consistency 25% + Cluster clarity 20% + Sponsored consistency 10% + Param homogeneity 10%

### C. Differentiation Strategy Selection

| Strategy | Entry Gate |
|----------|-----------|
| Frontal Surpass | Lead ≥ 7, Buyer care ≥ 7, Evidence ≥ 6 |
| Dimension Shift | Gap axis care ≥ 6, Our advantage ≥ 6, Competitor absence ≥ 6 |
| Scene Exclusivity | Scene precision ≥ 7, Search value ≥ 5, Not excluded scene |
| Trust/Clarity | Buyer misbuy signals clear + Competitor specs messy + Our params clear |

Score formulas → Select highest. Tiebreaker: Frontal > Trust/Clarity > Dimension Shift > Scene Exclusivity.

### D. Review Time Decay Weights

| Bucket | Weight | Usage |
|--------|:------:|-------|
| 0-12 months | 1.0 | Primary analysis |
| 13-24 months | 0.6 | Supplementary signals |
| 24+ months | 0.3 | Historical reference only, not in Delta Contract |

### E. Phase 3 Safe Connective Language

**Allowed** (no new facts introduced): `designed for`, `built for`, `made for`, `helps`, `helps organize`, `makes it easy to`, `intended for`, `ideal for` (scene verified), `suitable for` (scene verified), `includes`, `comes with`, `features`, `fits`, `works with` (compatibility verified), `measures`, `weighs`, `dimensions`, `designed to`, `engineered to`, `crafted with`

**Forbidden** (implied new claim): `guaranteed`, `100%`, `absolutely`, `best`, `perfect`, `ultimate`, `superior`, `professional grade` (uncertified), `medical grade` (uncertified), `odor-free`, `chemical-free`, `waterproof` (uncertified), `eco-friendly`, `sustainable` (uncertified), `lifetime`, `forever`, `never`

---

## Appendix F. Test Cases

### F.1 Electrical Category: Heat Shrink Ring Terminals

**Input:** `heat shrink ring terminals, 22-10 AWG, tinned copper, 3:1 ratio`

**Phase 1 Expected Output:**
- Search intent: Intent clear (terminals/connectors are dominant type)
- Product clusters: likely 3-5 (by AWG range + quantity + material)
- Main competitor types: ring terminals kits with heat shrink, crimp connector assortments
- Diff axes: AWG range, piece count, heat shrink ratio, copper vs tinned copper, UL listing
- User anchors on a cluster (e.g., "220 pcs, 22-10 AWG, tinned copper, 3:1 heat shrink, UL listed")

**Phase 2 Critical Decisions:**
- P0 selection: products matching AWG range + material + UL certification
- Category must-answer: AWG range, quantity per kit, heat shrink ratio
- Selling points: UL listing (if verified) → trust/quality; 3:1 ratio → performance; tinned copper → anti-corrosion
- Differentiation strategy: most likely trust/clarity — competitors often have messy spec tables; our clarity wins
- Info allocator: Title = Brand + "Heat Shrink Ring Terminal Kit" + "AWG 22-10" + pcs count

**Phase 3 Key Constraints:**
- Title ≤75: must fit AWG range + piece count + core identifier
- Bullet 1: compatibility (what wire sizes, what stud sizes)
- Bullet 2: heat shrink specs + ratio explanation
- Bullet 5: usage boundary — "Not for welding or high-amperage applications"
- Image 4: AWG compatibility reference chart
- A+: trust/clarity → spec comparison module + compatibility visual

**Risk Points:**
- UL listing must be verified (certification claim type → evidence ≥ 8 for Title)
- AWG expression must be consistent (AWG 22-10 vs 22-10 AWG)
- P0 may include terminals WITHOUT heat shrink → must filter at competitor screening stage

### F.2 Tool Category: Wire Crimping Tool

**Input:** `wire crimping tool, ratchet, AWG 22-10, ergonomic`

**Phase 1 Expected Output:**
- Search intent: Intent semi-clear (may mix with hydraulic crimpers, plier-type, auto-adjust)
- Product clusters: ratchet vs non-ratchet; auto-adjust vs manual die; AWG range segments
- Sub-market scope narrower than broad "yoga mat" case — likely 3-4 clusters

**Phase 2 Critical Decisions:**
- P0: ratchet crimpers in AWG 22-10 range
- Category must-answer: AWG range, die type/interchangeability, ratchet mechanism
- Key buyer decision factor: "does it crimp cleanly and consistently" ← hard to quantify
- Trust/clarity strategy very likely applicable: competitor listings often vague about crimp quality
- Bullet 1: compatibility (AWG range + terminal types it works with)
- Bullet 5: usage boundary — "For insulated terminals only; not for non-insulated or heat-shrink without die change"

**Phase 3 Key Constraints:**
- Title must include "Ratchet" and AWG range
- Item Highlights: "Interchangeable Dies, Quick-Release Lever, Ergonomic Grip, Crimp Adjustment"
- Decision Labels: "Precision Crimp" / "Fit & Compatibility" / "What's Included" / "Ease of Use" / "Before You Buy"
- Image 2: close-up of crimp result vs bad crimp (without competitor brand)
- Image 5: die interchange mechanism
- Forbidden: "never a bad crimp" / "perfect crimp every time" / "guaranteed"

**Risk Points:**
- "Ergonomic" is a benefit_claim — verify or weaken to "non-slip grip"
- Die compatibility varies by manufacturer — must specify which die types are included
- Competitor Q&A frequently has "does it fit X brand dies" ← buyer blocker signal

### F.3 Consumer Category: Yoga Mat

**Input:** `yoga mat, natural rubber, extra thick, 8mm`

**Phase 1 Expected Output:**
- Search intent: Intent clear but clusters diverse
- Product clusters: likely 4-6 (extra thick, natural rubber, TPE budget, travel/foldable, hot yoga, gym floor mat)
- User anchors on "extra thick natural rubber" cluster

**Phase 2 Critical Decisions:**
- P0: natural rubber + 6mm+ mats
- Category must-answer: thickness, material, size (length × width)
- Differentiation strategy: depends on competitor analysis — could be frontal surpass (if 8mm is rare), dimension shift (if competitors all ignore odor), or trust/clarity
- Anti-positioning: ✗ not budget PVC / ✗ not travel portable / ✗ not medical rehab / ✗ not hot yoga specific
- Bullet 1 likely: thickness + knee/floor comfort (if buyer decision shows this is #1 trigger)
- Bullet 2: expected purchase blocker response (odor? grip? durability?)

**Phase 3 Key Constraints:**
- Title ≤75: Brand + "Natural Rubber Yoga Mat" + "8mm Extra Thick" + (if space) variant
- Item Highlights: "Non-Slip Texture, Closed-Cell Surface, Zero Chemical Odor, 72" × 24", Includes Carrying Strap"
- Decision Labels: "Extra Cushioning" / "Natural Grip" / "Size & Setup" / "Material Details" / "Before You Buy"
- Image 2: side thickness comparison (but NOT flat competitor-style — Phase 4 will flag if overused)
- Image 3: dry/wet grip on hardwood (if purchase blocker = slipping)
- Image 6: home use scene (must not look like studio/gym — anti-positioning excludes hot yoga/travel)
- Forbidden: "medical grade" / "eco-friendly" without certification / "best yoga mat"

**Risk Points:**
- "Zero Chemical Odor" requires evidence (odor-free is in forbidden safe_connective_language thesaurus — but "no off-gassing reported in buyer reviews" is buyer_validated expression)
- Natural rubber may have latex allergy risk — decide whether to address in use boundary
- 8mm is both critical_spec AND core_differentiator → compression protects it and it won't be deleted

---

## Appendix G. MVP Execution Checklist

```
☐ Phase 1 MVP:
  ☐ Node 1.1: Browser extension captures search page Top 48-60
  ☐ Node 1.2: Browser extension opens 15-30 detail pages
  ☐ Node 1.3: AI executes search intent judgment (9 rules + score)
  ☐ Node 1.4: AI identifies product clusters (3-8) + candidate competitor pool
  ☐ Node 1.5: User selects cluster
  ☐ Node 1.6: AI generates Basic Anchor Card (①②③⑤)

☐ Phase 2 MVP:
  ☐ Node 2.1-2.2: Competitor re-scoring + P0/P1/P2 tiering
  ☐ Node 2.3: Parameter comparison matrix (3 matrices + direction_rule)
  ☐ Node 2.4: Selling point priority (evidence gate + 4-dim scoring)
  ☐ Node 2.5: Differentiation statement (4 strategies + anti-positioning)
  ☐ Node 2.6: Buyer decision path (from Review Lite only)
  ☐ Node 2.7: Keyword layering + Info allocator + Title↔Highlights validator
  ☐ Node 2.8: Stage 3 Contract assembly

☐ Phase 3 MVP:
  ☐ Node 3.1-3.8: 7 modules generated from Contract
  ☐ Node 3.9-3.11: Cross-module validation + compression + re-validation
  ☐ Node 3.12: Basic Listing Pack output (11 sections)

☐ MVP Gating Criteria:
  ☐ Title ≤ 75 chars, Highlights ≤ 125 chars
  ☐ All forbidden pools empty in output
  ☐ Required info coverage = 100%
  ☐ Cross-module keyword dedup passed
  ☐ Evidence traceability chains complete
```
