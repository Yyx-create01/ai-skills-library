"use strict";
/**
 * buildModuleContracts.ts
 *
 * Generates module-level contracts for all 7 listing modules.
 * Each contract tells Phase 3 exactly:
 *   - purpose: what this module must achieve for the buyer
 *   - required_info_units: info that MUST appear here
 *   - forbidden_info_units: info that MUST NOT appear here
 *   - evidence_min: minimum evidence score for claims here
 *   - format / tone / char constraints
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.buildModuleContracts = buildModuleContracts;
function highlightsDecisionScore(entry) {
    const bindingWeight = {
        purchase_trigger: 10,
        purchase_blocker: 10,
        trust_signal: 7,
        misuse_risk: 6,
    };
    const differentiationBonus = entry.type_tags.includes('core_differentiator') ? 3
        : entry.type_tags.includes('comparison_relevant_detail') ? 2
            : 0;
    const taskBonus = entry.type_tags.includes('short_scenario') ? 1 : 0;
    const evidenceTierWeight = {
        review_sufficient: 10,
        review_limited: 4,
        q_and_a: 7,
        competitor_consensus: 5,
        product_fact: 3,
        listing_only: 1,
        unknown: 0,
    };
    const reviewScale = Math.min(6, Math.log2((entry.review_support_count || 0) + 1) * 2);
    return entry.priority * 5
        + (entry.buyer_decision_binding ? bindingWeight[entry.buyer_decision_binding] || 0 : 0)
        + entry.evidence_score * 2
        + (entry.decision_evidence_tier ? evidenceTierWeight[entry.decision_evidence_tier] || 0 : 0)
        + reviewScale
        + differentiationBonus
        + taskBonus;
}
function buildModuleContracts(sellingPoints, diff, buyerDecision, keywords, infoRouter, routingTable) {
    const spByModule = groupSellingPointsByModule(sellingPoints);
    const signalsByModule = groupSignalsByModule(buyerDecision);
    const highlightEligibleTags = new Set([
        'certification', 'critical_spec', 'compatibility', 'variant_spec',
        'package_contents', 'material', 'structure', 'benefit_led_feature',
        'comparison_relevant_detail', 'performance_metric', 'usage_boundary',
        'short_scenario', 'core_differentiator', 'category_decision_critical',
    ]);
    // ── Title ──
    const title = {
        module: 'title',
        purpose: 'product_identification + purchase_trigger_click',
        required_info_units: routingTable
            .filter(r => r.required_module === 'title')
            .sort((a, b) => {
            const identityOrder = ['brand', 'category', 'compound_category'];
            const aIdentity = identityOrder.indexOf(a.title_role || '');
            const bIdentity = identityOrder.indexOf(b.title_role || '');
            if (aIdentity >= 0 || bIdentity >= 0) {
                if (aIdentity < 0)
                    return 1;
                if (bIdentity < 0)
                    return -1;
                return aIdentity - bIdentity;
            }
            if (a.priority !== b.priority)
                return b.priority - a.priority;
            if (a.evidence_score !== b.evidence_score)
                return b.evidence_score - a.evidence_score;
            const tieBreak = ['critical_spec', 'variant_spec', 'core_differentiator'];
            return tieBreak.indexOf(a.title_role || '') - tieBreak.indexOf(b.title_role || '');
        })
            .map(r => r.info_unit_id),
        forbidden_info_units: routingTable
            .filter(r => r.forbidden_modules.includes('title'))
            .map(r => r.info_unit_id),
        evidence_min: 8,
        max_chars: 75,
        tone: 'factual, dense, search-optimized, no promotional language',
        format: 'Brand + Category/Compound Category + highest-value selection field(s): Critical Spec, Variant Spec, and/or short Core Differentiator',
        fallback_if_missing: 'Any Title overflow returns to the candidate pool only. Re-route it only after the target module evidence, decision-value, deduplication, and format gates pass.',
    };
    // ── Item Highlights ──
    const itemHighlights = {
        module: 'item_highlights',
        purpose: 'buyer_decision_summary + quick_scan; differentiation is a weighting factor, not the primary admission gate',
        required_info_units: routingTable
            .filter(r => r.allowed_modules.includes('item_highlights') &&
            r.required_module !== 'title' &&
            r.priority >= 6 &&
            r.evidence_score >= 6 &&
            r.type_tags.some(tag => highlightEligibleTags.has(tag)))
            .sort((a, b) => highlightsDecisionScore(b) - highlightsDecisionScore(a))
            .map(r => r.info_unit_id),
        forbidden_info_units: routingTable
            .filter(r => r.forbidden_modules.includes('item_highlights'))
            .map(r => r.info_unit_id),
        evidence_min: 6,
        max_chars: 125,
        tone: 'short objective feature phrases, comma-separated, not full sentences',
        format: 'non-Title feature, benefit-led feature, or comparison detail; no brand, promo, or direct comparison wording',
        fallback_if_missing: 'Leave concise; do not fill to 125 characters or auto-migrate old Title overflow',
    };
    // ── Bullets ×5 ──
    const bulletPurposes = buildBulletPurposes(buyerDecision, diff);
    const bullets = [];
    for (let i = 0; i < 5; i++) {
        const bNum = `bullet_${i + 1}`;
        const sps = spByModule.get(bNum) || [];
        const signals = signalsByModule.get(bNum) || [];
        const purposeConfig = bulletPurposes[i];
        bullets.push({
            module: bNum,
            purpose: purposeConfig?.purpose || 'feature_explanation',
            required_info_units: [
                ...routingTable.filter(r => r.required_module === bNum).map(r => r.info_unit_id),
            ],
            forbidden_info_units: routingTable
                .filter(r => r.forbidden_modules.includes(bNum))
                .map(r => r.info_unit_id),
            evidence_min: i === 0 ? 6 : 5,
            max_chars: 255,
            min_chars: 10,
            tone: 'clear, factual, non-promotional — buyer-relevant explanation after colon',
            format: '[Decision Label]: [verified fact] + [buyer-relevant explanation]',
            decision_label_hint: purposeConfig?.labelHint || undefined,
            label_source: purposeConfig?.labelSource || 'unknown',
            fallback_if_missing: 'Use category_must_answer only; shorten description',
            buyer_signal_binding: purposeConfig?.signalBinding || undefined,
        });
    }
    // ── Image Scripts ×7 ──
    const imageScripts = buildImageContracts();
    // ── A+ Content ──
    const aplus = {
        strategy: diff.strategy,
        recommended_modules: getAPlusModules(diff.strategy),
        modules: buildAPlusModuleContracts(diff, routingTable, buyerDecision),
    };
    // ── Product Description ──
    const productDescription = {
        module: 'product_description',
        purpose: 'deep_dive + objection_handling + seo_long_form',
        required_info_units: routingTable
            .filter(r => r.allowed_modules.includes('product_description') && r.priority >= 5)
            .map(r => r.info_unit_id),
        forbidden_info_units: routingTable
            .filter(r => r.forbidden_modules.includes('product_description'))
            .map(r => r.info_unit_id),
        evidence_min: 4,
        tone: 'informative, buyer-centric, expands on bullets without repeating',
        format: 'HTML with <p><h3><ul><li><b> tags (allowed per marketplace); Plain Text variant included',
        fallback_if_missing: 'Drop sections that duplicate bullet content; keep unique long-form material',
    };
    // ── Backend Search Terms ──
    const backendSearchTerms = {
        module: 'backend_search_terms',
        purpose: 'search_coverage_backfill',
        required_info_units: routingTable
            .filter(r => r.allowed_modules.includes('backend_search_terms'))
            .map(r => r.info_unit_id),
        forbidden_info_units: routingTable
            .filter(r => r.forbidden_modules.includes('backend_search_terms'))
            .map(r => r.info_unit_id),
        evidence_min: 4,
        max_bytes: 250,
        tone: 'lowercase, space-separated, no punctuation, no brand names, no ASINs',
        format: 'space-separated lowercase keywords, no commas, no duplicates',
        fallback_if_missing: 'Prioritize short-byte synonyms; remove long words if over byte limit',
    };
    return {
        title,
        item_highlights: itemHighlights,
        bullets,
        image_scripts: imageScripts,
        aplus,
        product_description: productDescription,
        backend_search_terms: backendSearchTerms,
    };
}
// ─── Bullet Purposes (from Buyer Decision Path) ────────────────────
/**
 * Generate bullet decision labels dynamically from buyer signals.
 * Priority: buyer_decision_path signal → info_unit.type fallback.
 */
function buildBulletPurposes(buyerDecision, diff) {
    const triggers = buyerDecision.purchase_triggers || [];
    const blockers = buyerDecision.purchase_blockers || [];
    const trust = buyerDecision.trust_signals || [];
    const misuse = buyerDecision.misuse_risks || [];
    // Signal→Label mapping: extract key phrase from signal description
    const signalToLabel = function (signal, defaultLabel) {
        if (!signal || !signal.signal)
            return defaultLabel;
        const s = signal.signal;
        // Heuristic: use first 3-5 words, strip common prefixes
        var cleaned = s.replace(/^(the|a|an|our|this|these|those)\s+/i, '');
        var words = cleaned.split(/\s+/).slice(0, 4);
        // Capitalize each word
        return words.map(function (w) { return w.charAt(0).toUpperCase() + w.slice(1); }).join(' ');
    };
    const bulletSpecs = [
        {
            purpose: 'compatibility_certification + purchase_trigger_primary',
            signalType: 'purchase_trigger',
            signals: [triggers[0], trust[0]],
            defaultLabel: 'Fit & Compatibility',
            fallbackLabel: 'Key Specs',
        },
        {
            purpose: 'material_advantage + trust_signal',
            signalType: 'trust_signal',
            signals: [trust[0], ...trust.slice(1)],
            defaultLabel: 'Material & Quality',
            fallbackLabel: 'Material Details',
        },
        {
            purpose: 'scenario_coverage + blocker_response',
            signalType: 'purchase_blocker',
            signals: [blockers[0]],
            defaultLabel: 'Where To Use',
            fallbackLabel: 'Use Cases',
        },
        {
            purpose: 'variant_guide + package_structure',
            signalType: 'purchase_trigger',
            signals: [triggers[1] || triggers[0]],
            defaultLabel: 'What\'s Included',
            fallbackLabel: 'Package Contents',
        },
        {
            purpose: 'ease_of_use + misuse_boundary',
            signalType: 'misuse_risk',
            signals: [misuse[0]],
            defaultLabel: 'Before You Buy',
            fallbackLabel: 'Before You Buy',
        },
    ];
    return bulletSpecs.map(function (spec) {
        // Try buyer signal first
        var bestSignal = spec.signals.find(function (s) { return s && s.signal && s.signal.length > 3; });
        if (bestSignal) {
            return {
                purpose: spec.purpose,
                labelHint: signalToLabel(bestSignal, spec.defaultLabel),
                labelSource: 'buyer_decision_path.' + spec.signalType,
                signalBinding: {
                    signal_type: spec.signalType,
                    signal_description: bestSignal.signal,
                },
            };
        }
        // Fallback: use info_unit type based default
        return {
            purpose: spec.purpose,
            labelHint: spec.defaultLabel,
            labelSource: 'fallback_default',
        };
    });
}
// ─── Image Contracts ───────────────────────────────────────────────
function buildImageContracts() {
    const imageSpecs = [
        { id: 'image_1', purpose: 'product_identification — pure white background, no text', evidence: 10, tone: 'clean, no text, no props' },
        { id: 'image_2', purpose: 'certification_trust + material_cross_section', evidence: 8, tone: 'trust-building, technical detail' },
        { id: 'image_3', purpose: 'crimp_confidence — blocker_response_primary', evidence: 7, tone: 'instructional, reassuring' },
        { id: 'image_4', purpose: 'size_compatibility_reference_chart', evidence: 8, tone: 'technical reference, infographic' },
        { id: 'image_5', purpose: 'material_quality_visualization — differentiator', evidence: 7, tone: 'technical diagram, cross-section' },
        { id: 'image_6', purpose: 'scene_recognition — lifestyle_context', evidence: 6, tone: 'authentic, real environments' },
        { id: 'image_7', purpose: 'kit_contents + scale_comparison', evidence: 8, tone: 'informative, organized' },
    ];
    return imageSpecs.map(spec => ({
        module: spec.id,
        purpose: spec.purpose,
        required_info_units: [],
        forbidden_info_units: [],
        evidence_min: spec.evidence,
        tone: spec.tone,
        fallback_if_missing: 'Use product photography placeholder. Do not use competitor-style compositions.',
    }));
}
// ─── A+ Contracts ──────────────────────────────────────────────────
function getAPlusModules(strategy) {
    switch (strategy) {
        case 'frontal_surpass': return ['technical_spec_module', 'product_advantage_module'];
        case 'dimension_shift': return ['use_scenario_module', 'brand_story_module'];
        case 'scene_exclusivity': return ['use_scenario_module', 'use_scenario_module', 'product_advantage_module'];
        case 'trust_clarity': return ['technical_spec_module', 'product_advantage_module', 'compatibility_module'];
        default: return ['technical_spec_module', 'product_advantage_module'];
    }
}
function buildAPlusModuleContracts(diff, routingTable, buyerDecision) {
    return [
        {
            module: 'aplus_1',
            purpose: 'hero_trust + core_differentiator_visual',
            required_info_units: routingTable.filter(r => r.allowed_modules.includes('aplus') &&
                (r.type === 'certification' || r.type_tags.includes('core_differentiator'))).map(r => r.info_unit_id),
            forbidden_info_units: [],
            evidence_min: 8,
            tone: 'brand-forward, trust-building, clean visual hierarchy',
            format: 'full_width_hero (1464×600)',
            fallback_if_missing: 'Use product hero image with brand colors',
        },
        {
            module: 'aplus_2',
            purpose: 'material_advantage + kit_organization + ease_of_use',
            required_info_units: routingTable.filter(r => r.allowed_modules.includes('aplus') &&
                ['material', 'package_contents', 'performance_metric'].some(t => r.type_tags.includes(t))).map(r => r.info_unit_id),
            forbidden_info_units: [],
            evidence_min: 6,
            tone: 'informative, left-image-right-text, no competitor reference',
            format: '3-row left-image-right-text layout',
            fallback_if_missing: 'Condense to 2-row layout',
        },
        {
            module: 'aplus_3',
            purpose: 'scene_immersion + variant_guidance',
            required_info_units: routingTable.filter(r => r.allowed_modules.includes('aplus') &&
                ['scenario', 'audience', 'variant_spec'].some(t => r.type_tags.includes(t))).map(r => r.info_unit_id),
            forbidden_info_units: [],
            evidence_min: 6,
            tone: 'immersive, aspirational but grounded',
            format: 'full_width_hero (1464×600) with overlay text',
            fallback_if_missing: 'Use best-fit lifestyle image with simple overlay',
        },
    ];
}
// ─── Helpers ───────────────────────────────────────────────────────
function groupSellingPointsByModule(sp) {
    const map = new Map();
    for (const point of sp.ranked_points) {
        for (const mod of point.assigned_modules) {
            if (!map.has(mod))
                map.set(mod, []);
            map.get(mod).push(point.name);
        }
    }
    return map;
}
function groupSignalsByModule(bd) {
    const map = new Map();
    const allSignals = [
        ...(bd.purchase_triggers || []),
        ...(bd.purchase_blockers || []),
        ...(bd.trust_signals || []),
        ...(bd.misuse_risks || []),
    ];
    for (const signal of allSignals) {
        for (const mod of signal.bound_modules) {
            if (!map.has(mod))
                map.set(mod, []);
            map.get(mod).push(signal.signal);
        }
    }
    return map;
}
//# sourceMappingURL=buildModuleContracts.js.map
