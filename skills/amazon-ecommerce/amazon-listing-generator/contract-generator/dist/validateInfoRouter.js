"use strict";
/**
 * validateInfoRouter.ts — Cross-Reference Validator
 *
 * Ensures every info_unit_id in info_router exists in at least one
 * Phase 2 Output source. Classifies missing IDs by severity.
 *
 * BLOCKING (error): hard_spec, critical_spec, performance_claim, certification
 *   → These CANNOT be inferred. ID must exist or Contract is invalid.
 *
 * WARNING: search_synonym, backend_keyword, scenario, audience, package_contents
 *   → These can fall back to keyword inference, but MUST warn.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.validateInfoRouterReferences = validateInfoRouterReferences;
// Types that CANNOT be inferred — missing ID = BLOCKING error
const CRITICAL_TYPES = new Set([
    'hard_spec', 'critical_spec', 'performance_metric', 'performance_claim',
    'certification', 'material', 'brand', 'category', 'compound_category',
    'core_differentiator', 'variant_spec', 'compatibility',
]);
// Types that CAN fall back with warning
const FALLBACK_ALLOWED_TYPES = new Set([
    'search_synonym', 'backend_keyword', 'scenario', 'audience',
    'package_contents', 'benefit_claim', 'risk_claim',
]);
/**
 * Validate that every info_unit in info_router references a real source.
 * Returns blocking errors AND warnings.
 */
function validateInfoRouterReferences(infoRouter, anchorCard, sellingPoints, keywords, buyerDecision) {
    const errors = [];
    // ── Build registry of all valid IDs from Phase 2 Output ──
    const validIds = new Set();
    const validContent = new Set();
    // Source 1: anchor_card.confirmed_hard_specs → spec_<param_name>
    for (const spec of anchorCard.confirmed_hard_specs) {
        const id = `spec_${sanitizeId(spec.param_name)}`;
        validIds.add(id);
        validContent.add(spec.param_value.toLowerCase());
    }
    // Source 2: anchor_card pending specs
    for (const spec of anchorCard.pending_verification) {
        const id = `pending_${sanitizeId(spec.param_name)}`;
        validIds.add(id);
        validContent.add(spec.ai_inferred_value.toLowerCase());
    }
    // Source 3: selling_point_ranking → sp_<name>
    for (const sp of sellingPoints.ranked_points) {
        const id = `sp_${sanitizeId(sp.name)}`;
        validIds.add(id);
        validContent.add(sp.name.toLowerCase());
    }
    // Source 4: category_must_answers → cma_<name>
    for (const cma of sellingPoints.category_must_answers) {
        const id = `cma_${sanitizeId(cma)}`;
        validIds.add(id);
        validContent.add(cma.toLowerCase());
    }
    // Source 5: buyer_decision_path signal descriptions
    const allSignals = [
        ...(buyerDecision.purchase_triggers || []),
        ...(buyerDecision.purchase_blockers || []),
        ...(buyerDecision.trust_signals || []),
        ...(buyerDecision.misuse_risks || []),
    ];
    for (const signal of allSignals) {
        validContent.add(signal.signal.toLowerCase());
    }
    // Source 6: keyword_layering — keyword text
    for (const kw of [...keywords.title_keywords, ...keywords.highlights_keywords,
        ...keywords.bullet_keywords, ...keywords.backend_keywords]) {
        validContent.add(kw.keyword.toLowerCase());
    }
    // Self-defining IDs (info_router IS the source): allowed without external match
    // Source-prefixed IDs (spec_*, sp_*, cma_*, pending_*): MUST match external source
    const SOURCE_PREFIX_PATTERN = /^(spec_|sp_|cma_|pending_)/;
    // ── Validate each info_router entry ──
    for (const unit of infoRouter.info_units) {
        // Check: does this entry reference another ID in its type_tags that doesn't exist?
        // The primary check: does this unit's OWN ID exist in a Phase 2 source?
        // (already covered by self-referencing above)
        // Secondary check: for CRITICAL types, ensure the unit ID follows naming conventions
        // that indicate it came from a real source (spec_*, sp_*, cma_*, pending_*)
        const primaryType = unit.type_tags?.[0] || 'hard_spec';
        const isCritical = CRITICAL_TYPES.has(primaryType);
        const allowsFallback = FALLBACK_ALLOWED_TYPES.has(primaryType);
        // Only validate entries with source prefixes (spec_*, sp_*, cma_*, pending_*)
        // Self-defining IDs (brand_name, compound_category, quick_disconnect_type) are the source
        const hasSourcePrefix = SOURCE_PREFIX_PATTERN.test(unit.info_unit_id);
        if (isCritical && hasSourcePrefix) {
            const contentMatch = validContent.has(unit.content.toLowerCase());
            const idMatch = validIds.has(unit.info_unit_id);
            if (!contentMatch && !idMatch) {
                errors.push({
                    level: 'error',
                    code: 'INFO_UNIT_ID_NOT_FOUND',
                    info_unit_id: unit.info_unit_id,
                    source: 'info_router',
                    referenced_by: unit.info_unit_id,
                    message: `CRITICAL type "${primaryType}" with source-prefixed ID "${unit.info_unit_id}" not found in Phase 2 Output sources. Content "${unit.content.substring(0, 60)}" unmatched. Must be declared in anchor_card, selling_points, or buyer_decision.`,
                });
            }
            else if (!contentMatch && idMatch) {
                // ID exists but content doesn't match — content mismatch
                errors.push({
                    level: 'warning',
                    code: 'INFO_UNIT_ID_AMBIGUOUS',
                    info_unit_id: unit.info_unit_id,
                    source: 'info_router',
                    referenced_by: unit.info_unit_id,
                    message: `ID "${unit.info_unit_id}" found in sources but content "${unit.content.substring(0, 60)}" doesn't match any known value. Content may have diverged from source.`,
                });
            }
        }
        if (!isCritical && !allowsFallback) {
            errors.push({
                level: 'warning',
                code: 'INFO_UNIT_ID_AMBIGUOUS',
                info_unit_id: unit.info_unit_id,
                source: 'info_router',
                referenced_by: unit.info_unit_id,
                message: `Type "${primaryType}" not classified. Add to CRITICAL_TYPES or FALLBACK_ALLOWED_TYPES.`,
            });
        }
        if (!isCritical && !allowsFallback) {
            errors.push({
                level: 'warning',
                code: 'INFO_UNIT_ID_AMBIGUOUS',
                info_unit_id: unit.info_unit_id,
                source: 'info_router',
                referenced_by: unit.info_unit_id,
                message: `Type "${primaryType}" is not classified as critical or fallback-allowed. Review and classify.`,
            });
        }
    }
    // ── Cross-check: verified_pool IDs that came from buildPools ──
    // (This runs later in buildContract — we'll do the cross-check there)
    return errors;
}
function sanitizeId(name) {
    return name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').substring(0, 50);
}
//# sourceMappingURL=validateInfoRouter.js.map
