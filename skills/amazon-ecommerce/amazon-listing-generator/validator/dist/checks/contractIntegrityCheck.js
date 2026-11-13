"use strict";
/**
 * C000: Contract Integrity Check
 *
 * Runs BEFORE all other checks. Validates that the Contract is internally
 * consistent — required_info_unit IDs exist, are allowed in their modules,
 * meet evidence thresholds, and are not in forbidden_pool.
 *
 * If C000 fails → CONTRACT_INVALID — downstream checks are unreliable.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.contractIntegrityCheck = contractIntegrityCheck;
function contractIntegrityCheck(contract) {
    const failures = [];
    const evidence = [];
    // ── Build unified registry from ALL pools ──
    const registry = new Map();
    for (const u of contract.verified_pool) {
        registry.set(u.info_unit_id, { content: u.content, allowed_modules: [], forbidden_modules: [], evidence_score: u.evidence_score, pool_source: 'verified_pool' });
    }
    for (const u of contract.pending_pool) {
        registry.set(u.info_unit_id, { content: u.content, allowed_modules: u.affected_modules || [], forbidden_modules: [], evidence_score: 0, status: u.status, pool_source: 'pending_pool' });
    }
    for (const u of contract.keyword_pool || []) {
        registry.set(u.info_unit_id, { content: u.content, allowed_modules: u.allowed_modules || [], forbidden_modules: [], evidence_score: 0, pool_source: 'keyword_pool' });
    }
    for (const u of contract.buyer_language_pool || []) {
        registry.set(u.info_unit_id, { content: u.content, allowed_modules: u.allowed_modules || [], forbidden_modules: [], evidence_score: u.evidence_score || 5, pool_source: 'buyer_language_pool' });
    }
    for (const r of contract.routing_table) {
        const existing = registry.get(r.info_unit_id);
        if (existing) {
            // Update module routing info from routing_table into pool-backed entry
            existing.allowed_modules = r.allowed_modules || existing.allowed_modules;
            existing.forbidden_modules = r.forbidden_modules || existing.forbidden_modules;
            if (r.evidence_score && r.evidence_score > existing.evidence_score)
                existing.evidence_score = r.evidence_score;
        }
        else {
            // Entry exists ONLY in routing_table — mark as self-sourced for orphan detection
            registry.set(r.info_unit_id, {
                content: r.content,
                allowed_modules: r.allowed_modules || [],
                forbidden_modules: r.forbidden_modules || [],
                evidence_score: r.evidence_score || 5,
                pool_source: 'routing_table_self',
            });
        }
    }
    evidence.push('Registry: ' + registry.size + ' info_units');
    // ── Collect all required_info_units from module_contracts ──
    const allRequired = [];
    const mc = contract.module_contracts;
    if (mc) {
        const collect = (mod, contract) => {
            if (!contract || !contract.required_info_units)
                return;
            for (const id of contract.required_info_units) {
                allRequired.push({ module: mod, info_unit_id: id, evidence_min: contract.evidence_min || 4 });
            }
        };
        collect('title', mc.title);
        collect('item_highlights', mc.item_highlights);
        if (mc.bullets)
            mc.bullets.forEach(function (b, i) { collect('bullet_' + (i + 1), b); });
        if (mc.image_scripts)
            mc.image_scripts.forEach(function (s, i) { collect('image_' + (i + 1), s); });
        if (mc.aplus && mc.aplus.modules)
            mc.aplus.modules.forEach(function (m, i) { collect('aplus_' + (i + 1), m); });
        collect('product_description', mc.product_description);
        collect('backend_search_terms', mc.backend_search_terms);
    }
    let checkedUnits = 0;
    let passedUnits = 0;
    for (const req of allRequired) {
        checkedUnits++;
        const entry = registry.get(req.info_unit_id);
        // ── Check 1: ID must exist ──
        if (!entry) {
            failures.push({
                check_id: 'C000',
                module: req.module,
                issue: 'REQUIRED_INFO_UNIT_NOT_FOUND',
                found: 'ID "' + req.info_unit_id + '" not in verified_pool, pending_pool, keyword_pool, or routing_table',
                suggestion: 'Remove from required_info_units or add the info_unit to Contract.',
            });
            continue;
        }
        // ── Check 2: Not in forbidden_pool ──
        const content = entry.content.toLowerCase();
        const forbidden = contract.forbidden_pool.find(function (f) {
            return f.scope === 'all_modules' && content.includes(f.term_or_claim.toLowerCase());
        });
        if (forbidden) {
            failures.push({
                check_id: 'C000',
                module: req.module,
                issue: 'REQUIRED_INFO_UNIT_IS_FORBIDDEN',
                found: '"' + entry.content + '" matches forbidden term "' + forbidden.term_or_claim + '"',
                suggestion: 'Remove from required_info_units or remove from forbidden_pool.',
            });
            continue;
        }
        // ── Check 3: Allowed in this module ──
        if (entry.allowed_modules.length > 0 && !entry.allowed_modules.includes(req.module)) {
            failures.push({
                check_id: 'C000',
                module: req.module,
                issue: 'REQUIRED_INFO_UNIT_NOT_ALLOWED_IN_MODULE',
                found: 'ID "' + req.info_unit_id + '" allowed in [' + entry.allowed_modules.join(',') + '] but required in ' + req.module,
                suggestion: 'Update routing_table to allow this module, or remove from required_info_units.',
            });
            continue;
        }
        // ── Check 4: Evidence meets module threshold ──
        if (entry.evidence_score < req.evidence_min) {
            failures.push({
                check_id: 'C000',
                module: req.module,
                issue: 'REQUIRED_INFO_UNIT_EVIDENCE_BELOW_THRESHOLD',
                found: 'ID "' + req.info_unit_id + '" has evidence ' + entry.evidence_score + ' but module requires ' + req.evidence_min,
                suggestion: 'Increase evidence or lower module threshold.',
            });
            continue;
        }
        // ── Check 5: Status not pending/risk_detected ──
        if (entry.status === 'pending' || entry.status === 'risk_detected') {
            failures.push({
                check_id: 'C000',
                module: req.module,
                issue: 'REQUIRED_INFO_UNIT_STATUS_UNRELIABLE',
                found: 'ID "' + req.info_unit_id + '" has status "' + entry.status + '" — cannot be required in frontend',
                suggestion: 'Move to pending_verification list or resolve status.',
            });
            continue;
        }
        passedUnits++;
    }
    // ── Reverse scan: every routing_table entry must exist in a pool ──
    let routingChecked = 0;
    let routingOrphaned = 0;
    for (const route of contract.routing_table) {
        routingChecked++;
        const poolEntry = registry.get(route.info_unit_id);
        if (!poolEntry || poolEntry.pool_source === 'routing_table_self') {
            // Entry exists only in routing_table — not backed by any pool
            routingOrphaned++;
            failures.push({
                check_id: 'C000',
                module: 'routing_table',
                issue: 'ROUTING_INFO_UNIT_NOT_FOUND_IN_POOLS',
                found: 'ID "' + route.info_unit_id + '" exists in routing_table but NOT in verified_pool, pending_pool, keyword_pool, or buyer_language_pool',
                suggestion: 'Add this info_unit to a pool (verified_pool, keyword_pool, or buyer_language_pool) before referencing it in routing_table.',
            });
        }
    }
    evidence.push(checkedUnits + ' required_info_units checked, ' + passedUnits + ' passed, ' + failures.length + ' failed');
    evidence.push(routingChecked + ' routing_table entries scanned, ' + routingOrphaned + ' orphaned (no pool backing)');
    const contractValid = failures.length === 0;
    return {
        result: {
            check_id: 'C000',
            name: 'Contract Integrity Check',
            description: 'All required_info_units exist in registry, are not forbidden, are allowed in their modules, meet evidence thresholds',
            passed: contractValid,
            severity: 'blocking',
            evidence: evidence,
            detail: contractValid ? undefined : 'CONTRACT_INVALID: ' + failures.length + ' integrity violations. Downstream checks may be unreliable.',
        },
        failures,
        contractValid,
    };
}
//# sourceMappingURL=contractIntegrityCheck.js.map
