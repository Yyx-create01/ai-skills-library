# Amazon Listing Generator — Architecture Overview

```
listing-generator/
│
├── SKILL.md  ←────────────────────── THE BRAIN ──────────────────────┐
│   5-Phase Protocol: everything starts here.                        │
│   Defines WHAT to do, not HOW.                                     │
│   Phase 1→2→2.5→3→4: Market → Strategy → Review → Generate → Visual│
│                                                                    │
├── SPEC.md   ←──────────────────── THE CONSTITUTION ────────────────┤
│   Frozen v1.0 System Spec.                                         │
│   Process nodes, responsibility matrix, data structures,           │
│   evidence gates, exception degradation table, JSON schemas.       │
│                                                                    │
├── ARCHITECTURE.md  ←────────────── THIS FILE ──────────────────────┤
│                                                                    │
├── amazon-scraper-extension/  ←──── THE EYES ───────────────────────┤
│   Chrome Extension v1.1.1.                                         │
│   Collects raw Amazon data.                                        │
│   ┌─────────────────────────────────────────────────────────┐     │
│   │ popup.html/js  →  background.js  →  content.js           │     │
│   │   User config       Orchestrator      DOM extraction     │     │
│   │                                                          │     │
│   │ utils/dom-parser.js  ←  All Amazon CSS selectors         │     │
│   │   L1: extractSearchResults()  ×48-60                     │     │
│   │   L2: extractDetailPage()     ×15-30                     │     │
│   │   L2.5: extractReviewLite()   ×15-30                     │     │
│   │   scoreRelevance()  ←  Pre-filter false positives        │     │
│   │                                                          │     │
│   │ schema/  ←  JSON Schema (frozen)                         │     │
│   │   search_results.schema.json                             │     │
│   │   product_detail.schema.json                             │     │
│   └─────────────────────────────────────────────────────────┘     │
│   Output: data/<keyword>_<timestamp>.json                          │
│                                                                    │
├── contract-generator/  ←──────── THE COMPILER ─────────────────────┤
│   Phase 2 Analysis (9 JSONs) → Structured Stage 3 Contract        │
│   ┌─────────────────────────────────────────────────────────┐     │
│   │ schemas/stage3Contract.schema.json  ←  JSON Schema       │     │
│   │                                                          │     │
│   │ types.ts  ←  Full TypeScript type system                 │     │
│   │                                                          │     │
│   │ buildPools.ts                                            │     │
│   │   anchor_card + param_matrix + selling_points            │     │
│   │   → verified_pool (CAN enter frontend)                   │     │
│   │   → pending_pool  (buyers care, evidence insufficient)   │     │
│   │   → forbidden_pool (MUST NOT appear anywhere)            │     │
│   │                                                          │     │
│   │ buildRoutingTable.ts                                     │     │
│   │   verified_pool + info_router (17-tag system)            │     │
│   │   → each info_unit gets:                                 │     │
│   │     allowed_modules / required_module / forbidden_modules │     │
│   │     priority (0-10) / compression_rank                   │     │
│   │                                                          │     │
│   │ buildModuleContracts.ts                                  │     │
│   │   selling_points + differentiation + buyer_decision      │     │
│   │   → 7 module-level contracts:                            │     │
│   │     title / highlights / bullets×5 / images×7            │     │
│   │     / aplus×3 / description / backend_terms              │     │
│   │     Each: purpose / required / forbidden / evidence_min  │     │
│   │                                                          │     │
│   │ buildValidationRules.ts  →  10 cross-module checks       │     │
│   │ buildCompressionRules.ts →  trim priorities              │     │
│   │                                                          │     │
│   │ buildContract.ts  ←  Orchestrator                        │     │
│   │ index.ts          ←  CLI                                 │     │
│   └─────────────────────────────────────────────────────────┘     │
│   Output: output/stage3_contract.json                              │
│                                                                    │
├── listing-generator/  ←──────── THE FACTORY ──────────────────────┤
│   Stage 3 Contract → Complete Amazon Listing Pack                 │
│   ┌─────────────────────────────────────────────────────────┐     │
│   │  ⚖️ IRON LAW:                                            │     │
│   │  Stage 3 may NOT introduce any new claim, keyword,       │     │
│   │  use case, competitor comparison, or product attribute   │     │
│   │  NOT present in the Contract. Every sentence must         │     │
│   │  trace to a verified_info_unit or safe_connective_term.  │     │
│   │                                                          │     │
│   │ types.ts  ←  Shared types                                │     │
│   │                                                          │     │
│   │ generateListingPack.ts  ←  12-Step Orchestrator          │     │
│   │   Step 1:  parseContract()                               │     │
│   │   Step 2-8: generate each of 7 modules                   │     │
│   │   Step 9:  runValidator() first pass                     │     │
│   │   Step 10: compressIfNeeded()                            │     │
│   │   Step 11: runValidator() second pass                    │     │
│   │   Step 12: exportListingPack()                           │     │
│   │                                                          │     │
│   │ modules/  ←  7 Independent Generators                    │     │
│   │ ┌─────────────────────────────────────────────────┐     │     │
│   │ │ titleGenerator         Brand+Cat+Spec, ≤75 chars │     │     │
│   │ │ highlightsGenerator    Comma phrases, ≤125 chars │     │     │
│   │ │ bulletGenerator        [DL]: fact+explain, ×5    │     │     │
│   │ │ imageScriptGenerator   10-field brief, ×7        │     │     │
│   │ │ aplusGenerator         Strategy-driven modules   │     │     │
│   │ │ descriptionGenerator   HTML + Plain Text         │     │     │
│   │ │ backendTermsGenerator  6-filter, ≤250 bytes      │     │     │
│   │ └─────────────────────────────────────────────────┘     │     │
│   │                                                          │     │
│   │ utils/  ←  Shared Engine Components                      │     │
│   │ ┌─────────────────────────────────────────────────┐     │     │
│   │ │ slotFiller       getInfoUnitsForModule()         │     │     │
│   │ │                  getRequiredUnits()               │     │     │
│   │ │                  assembleHighlightsPhrases()       │     │     │
│   │ │                  isGloballyForbidden()             │     │     │
│   │ │                  containsAntiPositioning()        │     │     │
│   │ │                                                  │     │     │
│   │ │ semanticDeduper  checkTitleVsHighlights()         │     │     │
│   │ │                  checkHighlightsVsBullets()       │     │     │
│   │ │                  checkCrossBulletDuplication()    │     │     │
│   │ │                  scanForbiddenPool()              │     │     │
│   │ │                                                  │     │     │
│   │ │ byteCounter      byteCount() / fitToByteLimit()  │     │     │
│   │ │                  validateSearchTermsFormat()      │     │     │
│   │ │                                                  │     │     │
│   │ │ compression      compressTitle()                 │     │     │
│   │ │                  compressHighlights()             │     │     │
│   │ │                  compressBullet()                 │     │     │
│   │ │                                                  │     │     │
│   │ │ validators       runValidator() ← 10 checks      │     │     │
│   │ └─────────────────────────────────────────────────┘     │     │
│   │                                                          │     │
│   │ index.ts  ←  CLI                                         │     │
│   └─────────────────────────────────────────────────────────┘     │
│   Output: output/listing_pack.json                                 │
│   Also:   output/listing_pack_summary.txt (human-readable)         │
│                                                                    │
├── validator/  ←────────────── THE GATE ────────────────────────────┤
│   listing_pack.json + contract.json → PASS or FAIL                 │
│   ┌─────────────────────────────────────────────────────────┐     │
│   │ validateListing.ts  ←  Runs all 10 checks                │     │
│   │                                                          │     │
│   │ checks/  ←  Independent Check Modules                    │     │
│   │ ┌─────────────────────────────────────────────────┐     │     │
│   │ │ C001 characterCheck      Title≤75, HL≤125, etc   │     │     │
│   │ │ C002 forbiddenCheck      Forbidden pool scan      │     │     │
│   │ │ C003 complianceCheck     Promo/superlative bans   │     │     │
│   │ │ C004 evidenceCheck       Claim→verified_pool      │     │     │
│   │ │ C005 dedupCheck          ① Title↔HL dedup         │     │     │
│   │ │ C006 dedupCheck          ② HL↔Bullets + cross     │     │     │
│   │ │ C007 coverageCheck       ③ Required info present   │     │     │
│   │ │ C008 coverageCheck       ④ Buyer blocker answered  │     │     │
│   │ │ C009 unitSystemCheck     inch/mm consistency       │     │     │
│   │ │ C010 backendTermsCheck   lowercase, no brand, ≤250B│     │     │
│   │ └─────────────────────────────────────────────────┘     │     │
│   │                                                          │     │
│   │ report/buildValidationReport.ts                          │     │
│   │   → Console (text)                                       │     │
│   │   → JSON (structured)                                    │     │
│   │   → HTML (browser, color-coded)                          │     │
│   │                                                          │     │
│   │ index.ts  ←  CLI. Exit 0=PASS, 1=FAIL                    │     │
│   └─────────────────────────────────────────────────────────┘     │
│   Output: output/validation_report.json + .html                    │
│                                                                    │
├── data/  ←────────────────────────────────────────────────────────┤
│   Scraped JSON, Review CSV, competitor images                      │
│                                                                    │
├── output/  ←───────────────────────────────────────────────────────┤
│   listing_report.html        Full Phase 1-4 report                 │
│   image_scripts_final.md     Phase 3+4 merged scripts              │
│   stage3_contract.json       Contract Generator output             │
│   listing_pack.json          Listing Generator output              │
│   validation_report.json/.html Validator output                    │
│                                                                    │
└── .claude/  ←──────────────────────────────────────────────────────┤
    settings.json  (project-level permissions)                       │
```

---

## Data Pipeline (end-to-end)

```
┌─────────┐    ┌──────────┐    ┌───────────┐    ┌──────────┐    ┌──────────┐
│ Browser │───▶│ Contract │───▶│  Listing  │───▶│Validator │───▶│  Amazon  │
│Extension│    │Generator │    │ Generator │    │          │    │  Upload  │
└────┬─────┘    └────┬──────┘    └─────┬─────┘    └────┬─────┘    └──────────┘
     │               │                │               │
     ▼               ▼                ▼               ▼
scrape.json    9 Phase 2      stage3_contract    validation_report
(48 search,    analysis JSONs  .json (3 pools,   .json (10 checks,
 15 detail,    (AI-generated   routing table,     pass/fail +
 15 review)    per SKILL.md)   7 module contracts) fix suggestions)
```

---

## Text Track vs Code Track

```
TEXT TRACK (AI)                    CODE TRACK (Deterministic)
─────────────────                  ─────────────────────────
SKILL.md                           amazon-scraper-extension/
  Phase 1: Market Analysis           dom-parser.js (selectors)
  Phase 2: Competitor Tiering        background.js (orchestration)
  Phase 2.5: Review Deep             relevance filter (score≥30)
  Phase 4: Visual Deep
                                  contract-generator/
ANALYSIS OUTPUTS                     buildPools.ts
  9 JSON files                       buildRoutingTable.ts
  (human-quality,                    buildModuleContracts.ts
   context-rich)                     buildValidationRules.ts
                                     buildCompressionRules.ts
                                     buildContract.ts

                                  listing-generator/
                                     modules/ (7 generators)
                                     utils/ (slotFiller, dedup,
                                       compression, validators)
                                     generateListingPack.ts

                                  validator/
                                     checks/ (10 independent checks)
                                     validateListing.ts
                                     buildValidationReport.ts
```

---

## The 10 Validation Checks

| # | Check | Severity | What it catches |
|:--:|------|:--:|------|
| C001 | Char Limits | blocking | Title >75, HL >125, Bullet out of range, ST >250B |
| C002 | Forbidden Pool | blocking | Banned words, anti-positioning terms, brand banned words |
| C003 | Compliance Red Lines | blocking | Superlatives, guarantees, promo language, category bans |
| C004 | Evidence Traceability | warning | Claims without verified_pool source |
| C005 | Title↔HL Dedup | blocking | Non-identity words duplicated between Title and Highlights |
| C006 | Cross-Module Semantic | blocking | Verbatim HL→Bullet copy, cross-bullet topic overlap |
| C007 | Required Info Coverage | blocking | Contract must_include items missing from output |
| C008 | Buyer Blocker Coverage | warning | Key purchase concerns not addressed anywhere |
| C009 | Unit Consistency | warning | Mixed inch/mm without dual notation |
| C010 | Backend Terms Format | blocking | Mixed case, commas, brand names, ASINs, duplicates, forbidden |

---

## File Count Summary

```
Extension:       8 source files  (js/html/json)
Contract Gen:    9 source files  (ts/json)
Listing Gen:    13 source files  (ts)
Validator:      12 source files  (ts)
Specs:           3 files         (md)
Data/Output:     variable

Total:          ~45 source files
Languages:      TypeScript, JavaScript, JSON, HTML, Markdown
Runtimes:       Chrome MV3 (extension), Node.js (all 3 tools)
```
