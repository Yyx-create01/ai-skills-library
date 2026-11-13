"use strict";
/**
 * slotFiller.ts — Info Unit → Module Slot Assembly
 *
 * CRITICAL RULE (Stage 3 Iron Law):
 *   May NOT introduce any new claim, keyword, use case, competitor comparison,
 *   or product attribute that is not present in the routing_table or contract.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.getInfoUnitsForModule = getInfoUnitsForModule;
exports.getRequiredUnits = getRequiredUnits;
exports.getVerifiedContent = getVerifiedContent;
exports.isGloballyForbidden = isGloballyForbidden;
exports.containsAntiPositioning = containsAntiPositioning;
exports.assembleHighlightsPhrases = assembleHighlightsPhrases;
exports.findByTypeTag = findByTypeTag;
/** Get all info_units allowed in a given module, sorted by priority desc */
function getInfoUnitsForModule(contract, moduleName) {
    return contract.routing_table
        .filter(r => r.allowed_modules.includes(moduleName) &&
        !r.forbidden_modules.includes(moduleName))
        .sort((a, b) => b.priority - a.priority);
}
/** Get info_units that MUST appear in a given module */
function getRequiredUnits(contract, moduleName) {
    return contract.routing_table
        .filter(r => r.required_module === moduleName);
}
/** Look up an info_unit's content — checks verified_pool first, falls back to routing_table */
function getVerifiedContent(contract, infoUnitId) {
    // Priority 1: verified_pool
    const unit = contract.verified_pool.find(u => u.info_unit_id === infoUnitId);
    if (unit)
        return unit.content;
    // Priority 2: routing_table (for delta-added units that aren't in verified_pool yet)
    const route = contract.routing_table.find(r => r.info_unit_id === infoUnitId);
    if (route)
        return route.content;
    throw new Error(`Info unit not found: ${infoUnitId}`);
}
/** Check if a term/claim is forbidden in ALL modules */
function isGloballyForbidden(contract, text) {
    const lower = text.toLowerCase();
    for (const entry of contract.forbidden_pool) {
        if (entry.scope === 'all_modules' && lower.includes(entry.term_or_claim.toLowerCase())) {
            return { forbidden: true, match: entry.term_or_claim, reason: entry.reason };
        }
    }
    return { forbidden: false, match: '', reason: '' };
}
/** Check if text contains any anti-positioning direction */
function containsAntiPositioning(contract, text) {
    const lower = text.toLowerCase();
    for (const ap of contract.global_constraints.anti_positioning) {
        if (lower.includes(ap.direction.toLowerCase())) {
            return { found: true, match: ap.direction };
        }
    }
    return { found: false, match: '' };
}
/**
 * Assemble a comma-separated phrase list from routing entries.
 * Used by highlightsGenerator.
 */
function assembleHighlightsPhrases(entries, contract, maxChars) {
    const eligibleTags = new Set([
        'certification', 'critical_spec', 'compatibility', 'variant_spec',
        'package_contents', 'material', 'structure', 'benefit_led_feature',
        'comparison_relevant_detail', 'performance_metric', 'usage_boundary',
        'short_scenario', 'core_differentiator', 'category_decision_critical',
    ]);
    const titleOwnedIds = new Set(contract.module_contracts.title.required_info_units || []);
    const bindingWeight = {
        purchase_trigger: 10,
        purchase_blocker: 10,
        trust_signal: 7,
        misuse_risk: 6,
    };
    const evidenceTierWeight = {
        review_sufficient: 10,
        review_limited: 4,
        q_and_a: 7,
        competitor_consensus: 5,
        product_fact: 3,
        listing_only: 1,
        unknown: 0,
    };
    const rankedEntries = [...entries].sort((a, b) => {
        const score = (entry) => {
            const differentiationBonus = entry.type_tags.includes('core_differentiator') ? 3
                : entry.type_tags.includes('comparison_relevant_detail') ? 2
                    : 0;
            const taskBonus = entry.type_tags.includes('short_scenario') ? 1 : 0;
            return entry.priority * 5
                + (entry.buyer_decision_binding ? bindingWeight[entry.buyer_decision_binding] || 0 : 0)
                + entry.evidence_score * 2
                + (entry.decision_evidence_tier ? evidenceTierWeight[entry.decision_evidence_tier] || 0 : 0)
                + Math.min(6, Math.log2((entry.review_support_count || 0) + 1) * 2)
                + differentiationBonus
                + taskBonus;
        };
        return score(b) - score(a);
    });
    // Buyer decision value establishes the order; competitive differentiation
    // only strengthens close decisions and never acts as a veto.
    const phrases = [];
    let totalChars = 0;
    for (const entry of rankedEntries) {
        if (entry.type_tags.includes('brand'))
            continue; // no brand in highlights
        if (titleOwnedIds.has(entry.info_unit_id))
            continue;
        if (entry.evidence_score < 6 || entry.priority < 6)
            continue;
        if (!entry.type_tags.some(tag => eligibleTags.has(tag)))
            continue;
        let phrase = entry.content;
        // Truncate long values to short form
        if (phrase.length > 50) {
            phrase = phrase.split(',')[0].trim();
        }
        const candidateLen = totalChars + phrase.length + (phrases.length > 0 ? 2 : 0); // ", " separator
        if (candidateLen <= maxChars) {
            phrases.push(phrase);
            totalChars = candidateLen;
        }
        else {
            break;
        }
    }
    return phrases.join(', ');
}
/**
 * Find all routing entries with a given type_tag across modules.
 */
function findByTypeTag(contract, tag) {
    return contract.routing_table.filter(r => r.type_tags.includes(tag));
}
//# sourceMappingURL=slotFiller.js.map
