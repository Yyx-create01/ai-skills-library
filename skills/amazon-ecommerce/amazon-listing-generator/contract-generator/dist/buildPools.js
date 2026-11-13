"use strict";
/**
 * buildPools.ts
 *
 * Generates the three information pools from Phase 2 analysis outputs:
 *   - verified_pool:  info that CAN safely enter frontend content
 *   - pending_pool:   info that buyers care about but lacks sufficient evidence
 *   - forbidden_pool: info/claims/terms that MUST NOT appear in any module
 *
 * Pool assignment rules:
 *   evidence_score >= 6 + source_count >= 2 → verified_pool
 *   evidence_score >= 4 OR buyer_importance == 'high' → pending_pool
 *   type == 'risk_claim' AND evidence < 6                 → forbidden_pool
 *   type == 'promo_or_subjective'                         → forbidden_pool
 *   ANY anti-positioning direction match                  → forbidden_pool
 *   AI inference (source contains '[AI推测]')              → pending_pool ONLY
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.getWarnings = getWarnings;
exports.clearWarnings = clearWarnings;
exports.buildVerifiedPool = buildVerifiedPool;
exports.buildPendingPool = buildPendingPool;
exports.buildForbiddenPool = buildForbiddenPool;
exports.buildKeywordPool = buildKeywordPool;
const warnings = [];
function getWarnings() { return warnings; }
function clearWarnings() { warnings.length = 0; }
function buildVerifiedPool(anchor, paramMatrix, sellingPoints, keywords, infoRouter) {
    const pool = [];
    let idCounter = 0;
    const seen = new Set();
    // Build lookup from info_router: info_unit_id → { type, type_tags }
    const routerTypeMap = new Map();
    if (infoRouter) {
        for (const unit of infoRouter.info_units) {
            if (unit.info_unit_id) {
                routerTypeMap.set(unit.info_unit_id, {
                    type: unit.type_tags?.[0] || 'hard_spec',
                    type_tags: unit.type_tags || [],
                });
            }
        }
    }
    /**
     * Get the type for an info unit. Priority:
     *   1. info_router declared type (AI-authored) — highest confidence
     *   2. explicitly passed type_tags — caller knows what this is
     *   3. classifySpecType() keyword fallback — LOW confidence, emits warning
     */
    const resolveType = (unitId, content, explicitTags) => {
        // Priority 1: info_router declared type
        if (unitId && routerTypeMap.has(unitId)) {
            return routerTypeMap.get(unitId);
        }
        // Priority 2: caller-provided tags
        if (explicitTags && explicitTags.length > 0) {
            return { type: explicitTags[0], type_tags: explicitTags };
        }
        // Priority 3: keyword fallback (LOW CONFIDENCE)
        const inferred = classifySpecType(content);
        warnings.push({
            warning_code: 'TYPE_INFERRED',
            info_unit_id: unitId || `auto_${sanitizeId(content)}`,
            content: content.substring(0, 60),
            inferred_type: inferred.type,
            message: `Type was inferred by keyword fallback. Confirm in Phase 2 Output info_router.`,
        });
        return { type: inferred.type, type_tags: [inferred.type] };
    };
    const add = (unit) => {
        if (seen.has(unit.content.toLowerCase()))
            return;
        const id = unit.info_unit_id || `info_${String(++idCounter).padStart(3, '0')}`;
        seen.add(unit.content.toLowerCase());
        const { type, type_tags } = resolveType(unit.info_unit_id, unit.content, unit.type_tags);
        pool.push({
            info_unit_id: id,
            content: unit.content,
            type,
            type_tags,
            evidence_score: unit.evidence_score,
            source: unit.source,
            buyer_importance: unit.buyer_importance || 'medium',
            can_enter_frontend: true,
        });
    };
    // ── 1. Brand & Identity (from anchor card) ──
    const identity = anchor.product_identity;
    add({ content: identity.product_name, type: 'category', evidence_score: 10, source: ['user'], buyer_importance: 'high', info_unit_id: 'brand_name' });
    add({ content: identity.cluster_id, type: 'category', evidence_score: 9, source: ['cluster_analysis'], buyer_importance: 'medium', info_unit_id: 'product_cluster' });
    // ── 2. Confirmed Hard Specs ──
    for (const spec of anchor.confirmed_hard_specs) {
        if (spec.confidence === 'high') {
            // Clean the value: strip "Yes -" prefixes, normalize to attribute-only form
            let cleanValue = spec.param_value;
            cleanValue = cleanValue.replace(/^Yes\s*[-–—]\s*/i, '').trim();
            add({
                info_unit_id: `spec_${sanitizeId(spec.param_name)}`,
                content: cleanValue,
                // type resolved automatically from info_router or fallback
                evidence_score: spec.confidence === 'high' ? 9 : (spec.confidence === 'medium' ? 7 : 5),
                source: spec.source,
                buyer_importance: spec.participate_in_competitor_matching ? 'high' : 'medium',
            });
        }
    }
    // ── 3. Parameter Matrix: advantage/parity items with high buyer importance ──
    for (const param of paramMatrix.main_matrix) {
        // Skip: comparison values (price-per-unit), analysis-only data, raw metrics
        if (param.result === 'disadvantage' || param.result === 'unconfirmed')
            continue;
        if (param.buyer_importance !== 'high' && param.buyer_importance !== 'medium')
            continue;
        // Skip price-per-unit and other analytical values
        if (/\/pc|per unit|\$\d+\.\d+\/pc/i.test(param.our_value))
            continue;
        // Skip review count comparisons
        if (/review|rating/i.test(param.param_name))
            continue;
        add({
            info_unit_id: `param_${sanitizeId(param.param_name)}`,
            content: param.our_value,
            // type resolved automatically from info_router or fallback
            evidence_score: param.result === 'advantage' ? 8 : 7,
            source: ['competitor_detail_pages', 'product_details_table'],
            buyer_importance: param.buyer_importance,
        });
    }
    // ── 4. Category Must-Answers (only if not already covered by hard specs) ──
    const hardSpecContents = new Set(pool.map(u => u.content.toLowerCase()));
    for (const cma of sellingPoints.category_must_answers) {
        if (hardSpecContents.has(cma.toLowerCase()))
            continue;
        // Skip if too long or descriptive (not listing-ready)
        if (cma.length > 50)
            continue;
        add({
            info_unit_id: `cma_${sanitizeId(cma)}`,
            content: cma,
            type: 'category',
            type_tags: ['category', 'category_must_answer'],
            evidence_score: 8,
            source: ['competitor_listings_consensus', 'buyer_expectation'],
            buyer_importance: 'high',
        });
    }
    // ── 5. High-scoring selling points (total_score >= 6.5) ──
    for (const sp of sellingPoints.ranked_points) {
        if (sp.total_score >= 6.5 && sp.evidence_strength >= 6) {
            // Normalize: use shortest form of the selling point name
            let spContent = sp.name;
            // Strip redundant suffixes like "Certification" when the core word already implies it
            spContent = spContent.replace(/\s*(Certification|Included|Feature|Advantage)\s*$/i, '').trim();
            // Skip if identical content already exists in pool
            if (seen.has(spContent.toLowerCase()))
                continue;
            add({
                info_unit_id: `sp_${sanitizeId(sp.name)}`,
                content: spContent,
                type: sp.evidence_strength >= 8 ? 'performance_metric' : 'benefit_claim',
                type_tags: ['selling_point', sp.evidence_strength >= 8 ? 'performance_metric' : 'benefit_claim'],
                evidence_score: sp.evidence_strength,
                source: ['parameter_matrix', 'competitor_comparison'],
                buyer_importance: sp.buyer_decision_weight >= 7 ? 'high' : 'medium',
            });
        }
    }
    // ── 6. Target user & scenario (from anchor) ──
    const scenario = anchor.target_user_scenario;
    if (scenario.user_profile) {
        add({ info_unit_id: 'user_profile', content: scenario.user_profile, type: 'audience', evidence_score: 7, source: ['user', 'review_lite'], buyer_importance: 'medium' });
    }
    if (scenario.primary_scenario) {
        add({ info_unit_id: 'primary_scenario', content: scenario.primary_scenario, type: 'scenario', evidence_score: 7, source: ['user', 'competitor_listings'], buyer_importance: 'high' });
    }
    for (const s of scenario.secondary_scenarios) {
        add({ info_unit_id: `scene_${sanitizeId(s)}`, content: s, type: 'scenario', evidence_score: 6, source: ['user'], buyer_importance: 'medium' });
    }
    // ── 7. Packaging / variant info (from anchor) ──
    if (identity.variation_structure) {
        for (const [theme, values] of Object.entries(identity.variation_structure)) {
            add({
                info_unit_id: `variant_${sanitizeId(theme)}`,
                content: values.join(', '),
                type: 'variant_spec',
                type_tags: ['variant_spec', 'package_contents'],
                evidence_score: 10,
                source: ['user'],
                buyer_importance: 'high',
            });
        }
    }
    return pool;
}
function buildPendingPool(anchor, paramMatrix, sellingPoints, infoRouter) {
    const pool = [];
    const seen = new Set();
    // Same info_router lookup as verified pool
    const routerTypeMap = new Map();
    if (infoRouter) {
        for (const unit of infoRouter.info_units) {
            if (unit.info_unit_id) {
                routerTypeMap.set(unit.info_unit_id, {
                    type: unit.type_tags?.[0] || 'hard_spec',
                    type_tags: unit.type_tags || [],
                });
            }
        }
    }
    const resolveType = (unitId, content) => {
        if (routerTypeMap.has(unitId))
            return routerTypeMap.get(unitId).type;
        const inferred = classifySpecType(content);
        warnings.push({
            warning_code: 'TYPE_INFERRED',
            info_unit_id: unitId,
            content: content.substring(0, 60),
            inferred_type: inferred.type,
            message: 'Type was inferred by keyword fallback. Confirm in Phase 2 Output info_router.',
        });
        return inferred.type;
    };
    const add = (unit) => {
        if (seen.has(unit.content))
            return;
        seen.add(unit.content);
        const resolvedType = unit.type || resolveType(unit.info_unit_id, unit.content);
        pool.push({
            info_unit_id: unit.info_unit_id,
            content: unit.content,
            type: resolvedType,
            status: unit.status || 'pending',
            evidence_gap: unit.evidence_gap || '',
            verification_suggestion: unit.verification_suggestion || '',
            affected_modules: unit.affected_modules || [],
            can_enter_frontend: unit.can_enter_frontend ?? false,
        });
    };
    // ── 1. Anchor card: pending verification params ──
    for (const spec of anchor.pending_verification) {
        add({
            info_unit_id: `pending_${sanitizeId(spec.param_name)}`,
            content: spec.ai_inferred_value,
            // type resolved automatically from info_router or fallback
            status: 'pending',
            evidence_gap: `AI-inferred from ${spec.inference_basis}. User confirmation required.`,
            verification_suggestion: spec.requires_user_confirmation ? 'Confirm with user or supplier documentation' : 'Validate against product sample',
            affected_modules: inferAffectedModules(spec.param_name),
            can_enter_frontend: false,
        });
    }
    // ── 2. Parameter matrix: unconfirmed or low-evidence params ──
    for (const param of [...paramMatrix.main_matrix, ...paramMatrix.reference_matrix]) {
        if (param.result === 'unconfirmed' && param.buyer_importance !== 'low') {
            add({
                info_unit_id: `unconfirm_${sanitizeId(param.param_name)}`,
                content: param.our_value,
                status: 'still_pending',
                evidence_gap: 'Value not confirmed across multiple competitor sources',
                verification_suggestion: 'Cross-reference with supplier spec sheet or manual measurement',
                affected_modules: inferAffectedModules(param.param_name),
                can_enter_frontend: false,
            });
        }
    }
    // ── 3. Selling points: high buyer importance but low evidence ──
    for (const sp of sellingPoints.ranked_points) {
        if (sp.buyer_decision_weight >= 7 && sp.evidence_strength < 6) {
            add({
                info_unit_id: `low_ev_${sanitizeId(sp.name)}`,
                content: sp.name,
                type: 'benefit_claim',
                status: 'pending',
                evidence_gap: `Buyer importance high (${sp.buyer_decision_weight}/10) but evidence only ${sp.evidence_strength}/10`,
                verification_suggestion: 'Seek additional evidence: test reports, certifications, or customer validation',
                affected_modules: sp.assigned_modules,
                can_enter_frontend: false,
            });
        }
    }
    return pool;
}
function buildForbiddenPool(diff, keywords, compliance, anchor) {
    const pool = [];
    // ── 1. Anti-positioning directions → NOT added to forbidden pool ──
    // Anti-positioning is enforced by the V007 validator scan, not by forbidden text matching.
    // Boundary statements like "Not for outdoor use" are LEGITIMATE and MUST appear in the listing.
    // Adding directions as forbidden entries would block their own boundary statements.
    // NOTE: Excluded scenarios are used by descriptionGenerator for boundary statements
    // ("Not for outdoor use"). They are NOT added to forbidden_pool — boundary statements
    // are legitimate listing content, not forbidden text.
    // ── 3. Keyword forbidden pool ──
    for (const kw of keywords.forbidden_pool_keywords) {
        pool.push({
            term_or_claim: kw,
            reason: 'Forbidden keyword — competitor brand, irrelevant category, or compliance risk',
            scope: 'search_terms_only',
        });
    }
    // ── 4. Compliance banned content ──
    for (const ban of compliance.banned_content) {
        pool.push({
            term_or_claim: ban,
            reason: `Compliance red line — prohibited by Amazon policy (baseline: ${compliance.rule_baseline_date})`,
            scope: 'all_modules',
        });
    }
    // ── 5. Category-specific banned words ──
    for (const ban of compliance.category_specific_bans) {
        pool.push({
            term_or_claim: ban,
            reason: `Category-specific ban for ${compliance.marketplace}`,
            scope: 'all_modules',
        });
    }
    // ── 6. Brand banned words ──
    if (anchor.brand_perspective?.banned_words) {
        for (const word of anchor.brand_perspective.banned_words) {
            pool.push({
                term_or_claim: word,
                reason: 'Brand-level banned word',
                scope: 'all_modules',
            });
        }
    }
    // NOTE: Generic banned terms (guaranteed, best, perfect, etc.) are in rules.json.
    // They are enforced by the Validator's C003 check against rules.banned_content.
    // Only project-specific forbidden terms go into the Contract's forbidden_pool.
    return pool;
}
// ─── Helpers ───────────────────────────────────────────────────────
// ─── Keyword Pool ──────────────────────────────────────────────────
function buildKeywordPool(keywords) {
    const pool = [];
    const seen = new Set();
    const add = (id, content, source, modules) => {
        if (seen.has(id))
            return;
        seen.add(id);
        pool.push({
            info_unit_id: id,
            content,
            type: 'search_synonym',
            source,
            allowed_modules: modules,
            evidence_score: null,
            claim_status: 'non_claim_keyword',
        });
    };
    // Backend keywords — these are legitimate search synonyms NOT in verified_pool
    for (const kw of keywords.backend_keywords) {
        add(`kw_backend_${sanitizeId(kw.keyword)}`, kw.keyword, 'keyword_layering.backend_terms', ['backend_search_terms']);
    }
    // Bullet scene keywords — scene terms that support but aren't verified claims
    for (const kw of keywords.bullet_keywords) {
        add(`kw_bullet_${sanitizeId(kw.keyword)}`, kw.keyword, 'keyword_layering.bullet_keywords', [kw.assigned_module || 'bullet_3']);
    }
    // NOTE: title_keywords and highlights_keywords are NOT added to keyword_pool.
    // They are already represented as verified_pool info_units. Adding them here
    // would create duplicate entries with claim_status='non_claim_keyword' when
    // they are in fact verified claims.
    return pool;
}
function sanitizeId(name) {
    return name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').substring(0, 50);
}
/**
 * Keyword-based type inference — FALLBACK ONLY.
 * Phase 2 Output info_router.info_units[] should declare types explicitly.
 * This function exists as a safety net when types are missing.
 */
function classifySpecType(paramName) {
    const lower = paramName.toLowerCase();
    let type = 'hard_spec';
    if (/material/i.test(lower))
        type = 'material';
    else if (/size|dimension|length|width|thickness|height|diameter|gauge|awg/i.test(lower))
        type = 'hard_spec';
    else if (/weight/i.test(lower))
        type = 'hard_spec';
    else if (/color/i.test(lower))
        type = 'variant_spec';
    else if (/voltage|current|amp|watt|temperature|rating/i.test(lower))
        type = 'performance_metric';
    else if (/certif|ul|ce|rohs|iso|listed|complian/i.test(lower))
        type = 'certification';
    else if (/pack|quantity|count|piece|kit|set/i.test(lower))
        type = 'package_contents';
    else if (/scenario|use|application|install/i.test(lower))
        type = 'scenario';
    else if (/audience|user|profile/i.test(lower))
        type = 'audience';
    else if (/compatib/i.test(lower))
        type = 'compatibility';
    return { type, type_tags: [type] };
}
function inferAffectedModules(paramName) {
    const lower = paramName.toLowerCase();
    const modules = [];
    if (/material|copper|brass|tin|plating/i.test(lower))
        modules.push('bullet_2', 'image_5', 'aplus');
    if (/size|dimension|gauge|awg/i.test(lower))
        modules.push('title', 'bullet_1', 'image_4');
    if (/certif|ul|listed|complian/i.test(lower))
        modules.push('title', 'image_2', 'bullet_1', 'aplus');
    if (/pack|quantity|count|piece|kit/i.test(lower))
        modules.push('bullet_4', 'image_7');
    if (/scenario|use|applic/i.test(lower))
        modules.push('bullet_3', 'image_6', 'aplus');
    return modules.length > 0 ? modules : ['bullet_3', 'product_description'];
}
//# sourceMappingURL=buildPools.js.map
