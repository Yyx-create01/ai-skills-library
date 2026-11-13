"use strict";
/**
 * buildCompressionRules.ts
 *
 * Generates compression/trimming rules for when module content exceeds char limits.
 * Phase 3 applies these BEFORE re-validation to ensure required info isn't lost.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.buildCompressionRules = buildCompressionRules;
function buildCompressionRules() {
    return {
        // ── Title: compression priority order (first = must survive) ──
        title_compression_order: [
            '#1 Brand (cannot_delete)',
            '#2 Category / Compound Category (cannot_delete)',
            '#3 Highest-value selection field(s): Critical Spec / Variant Spec / Core Differentiator (rank dynamically)',
            '#4 Shorten or remove the lowest-value optional selection field',
            '#5 Everything removed returns to the candidate pool; no automatic module migration',
        ],
        // ── Title exception ──
        title_exception: 'Brand and Category / Compound Category are the only universal identity fields. ' +
            'Rank Critical Spec, Variant Spec, and Core Differentiator by selection importance, evidence, short-character clarity, and click value. ' +
            'If core_differentiator == critical_spec, render it once. Removed fields return to the candidate pool and must independently pass the target module gates.',
        // ── Highlights: deletion priority (last = first to delete) ──
        highlights_compression_order: 'Priority for removal when over 125 chars: ' +
            'Remove the lowest decision-value phrase first, regardless of information type. ' +
            'Preserve the strongest verified differentiating, selection-relevant, or comparison-relevant phrase. ' +
            'Never repeat quantity, range, gender, unit, or core specification already owned by Title.',
        // ── Bullets: compression approach ──
        bullet_compression_order: 'Shorten the buyer-relevant explanation portion. ' +
            'Preserve Decision Label and core numeric facts. ' +
            'If still over 255 chars, move explanatory content to product_description.',
        // ── Search Terms: byte optimization ──
        search_terms_optimization: 'Prefer multiple short-byte words over one long-byte word where relevance is equal. ' +
            'If a long word has significantly higher search volume, keep it and drop lower-priority short words. ' +
            'Remove exact duplicates, phrase duplicates, and semantic duplicates. ' +
            'Keep 1-2 high-frequency misspellings or spacing variants if within byte budget.',
        // ── Immutable units ──
        cannot_delete: [
            'brand_name',
            'product_category',
            'critical_spec_variant', // AWG range, piece count
        ],
        // ── First-to-delete units ──
        delete_first: [
            'benefit_claim_scenario', // migrate to product_description
            'secondary_scenario', // migrate to aplus or description
            'tertiary_benefit', // drop if all else fails
        ],
    };
}
//# sourceMappingURL=buildCompressionRules.js.map
