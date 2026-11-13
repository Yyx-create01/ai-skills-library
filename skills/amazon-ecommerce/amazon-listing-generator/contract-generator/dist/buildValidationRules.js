"use strict";
/**
 * buildValidationRules.ts
 *
 * Generates the 10-item cross-module validation rule set + claim evidence rules.
 * These are executed by Phase 3 after all modules are generated.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.buildValidationRules = buildValidationRules;
function buildValidationRules() {
    const crossModuleChecks = [
        {
            check_id: 'V001',
            name: 'Title ↔ Highlights Semantic Dedup',
            rule: 'No semantic duplicate content between Title and Item Highlights. Brand name and category words excluded from dedup check. Allow necessary slight repetition (e.g., AWG identity in Title + AWG range clarification in Highlights).',
            severity: 'blocking',
            modules_involved: ['title', 'item_highlights'],
            auto_fix: 'If duplicate detected, remove from highlights (title takes priority).',
        },
        {
            check_id: 'V002',
            name: 'Highlights ↔ Bullets No Verbatim Copy',
            rule: 'No verbatim phrase repetition between Highlights and any Bullet. Functional expansion is allowed (e.g., "Tinned Copper" in Highlights → "Each terminal features a solid tinned copper core" in Bullet 2).',
            severity: 'blocking',
            modules_involved: ['item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5'],
            auto_fix: 'Flag for manual rewrite; suggest expansion wording.',
        },
        {
            check_id: 'V003',
            name: 'Required Info Coverage',
            rule: 'Every info_unit in routing_table with required_module set MUST appear in that module\'s output.',
            severity: 'blocking',
            modules_involved: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5', 'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6', 'image_7', 'aplus', 'product_description', 'backend_search_terms'],
            auto_fix: 'Insert missing required info_unit into designated module.',
        },
        {
            check_id: 'V004',
            name: 'Buyer Decision Coverage',
            rule: 'All purchase_triggers, purchase_blockers, trust_signals, and misuse_risks from Buyer Decision Path must be answered in at least one module.',
            severity: 'blocking',
            modules_involved: ['all'],
            auto_fix: 'Assign unanswered signal to nearest available module by priority.',
        },
        {
            check_id: 'V005',
            name: 'Overclaim Check',
            rule: 'No performance_claim, benefit_claim, or certification claim with evidence_score below its module\'s evidence_min threshold.',
            severity: 'blocking',
            modules_involved: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5'],
            auto_fix: 'Remove low-evidence claim from offending module; downgrade to pending_pool.',
        },
        {
            check_id: 'V006',
            name: 'Underclaim Check',
            rule: 'High-priority (9-10) + high-evidence (8+) info_units must appear in at least one frontend module.',
            severity: 'warning',
            modules_involved: ['all'],
            auto_fix: 'Prompt: high-value info is unused. Suggest insertion points.',
        },
        {
            check_id: 'V007',
            name: 'Anti-Positioning Scan',
            rule: 'No anti_positioning direction term or semantic equivalent appears in any of the 7 modules.',
            severity: 'blocking',
            modules_involved: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5', 'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6', 'image_7', 'aplus', 'product_description', 'backend_search_terms'],
            auto_fix: 'Replace with allowed alternative or remove.',
        },
        {
            check_id: 'V008',
            name: 'Compliance Red Line Check',
            rule: 'No banned word, promo word, subjective superlative, special character, or category-prohibited term appears in any module.',
            severity: 'blocking',
            modules_involved: ['all'],
            auto_fix: 'Remove offending term; suggest compliant alternative from safe_connective_language.allowed.',
        },
        {
            check_id: 'V009',
            name: 'Claim-Source Traceability',
            rule: 'Every factual claim in Title, Highlights, and Bullets must trace back to a verified_info_unit with evidence_score ≥ 4, or a safe_connective_language term.',
            severity: 'blocking',
            modules_involved: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5'],
            auto_fix: 'Annotate untraceable claims as [pending_verification]; flag for removal if no source found.',
        },
        {
            check_id: 'V010',
            name: 'Unit System Consistency',
            rule: 'All measurements use the same unit system throughout (imperial or metric). No mixing of inch and mm without dual notation.',
            severity: 'warning',
            modules_involved: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5', 'image_4', 'image_7', 'aplus', 'product_description'],
            auto_fix: 'Convert to dominant unit system; add parenthetical dual notation.',
        },
    ];
    const claimEvidenceRules = [
        { claim_type: 'brand', title_min_evidence: 10, highlights_min_evidence: 10 },
        { claim_type: 'category', title_min_evidence: 10, highlights_min_evidence: 10 },
        { claim_type: 'hard_spec', title_min_evidence: 8, highlights_min_evidence: 6 },
        { claim_type: 'performance_claim', title_min_evidence: 8, highlights_min_evidence: 8 },
        { claim_type: 'certification', title_min_evidence: 9, highlights_min_evidence: 8 },
        { claim_type: 'scenario_claim', title_min_evidence: 6, highlights_min_evidence: 6 },
        { claim_type: 'benefit_claim', title_min_evidence: 6, highlights_min_evidence: 6 },
        { claim_type: 'ai_inference', title_min_evidence: 999, highlights_min_evidence: 999 }, // effectively forbidden
    ];
    return { cross_module_checks: crossModuleChecks, claim_evidence_rules: claimEvidenceRules };
}
//# sourceMappingURL=buildValidationRules.js.map
