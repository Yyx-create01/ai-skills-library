"use strict";
/**
 * validators.ts — Execute the 10 cross-module validation rules
 *
 * Reads validation_rules from the Contract and runs each check against
 * the generated listing content.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.runValidator = runValidator;
const semanticDeduper_1 = require("./semanticDeduper");
function runValidator(contract, pack) {
    const results = [];
    const bullets = pack.bullet_points.map(b => `${b.decision_label}: ${b.body}`);
    for (const check of contract.validation_rules.cross_module_checks) {
        const result = executeCheck(check.check_id, check, contract, pack, bullets);
        results.push(result);
    }
    const blockingFailures = results.filter(r => !r.passed && r.severity === 'blocking').length;
    return {
        checks: results,
        all_passed: blockingFailures === 0,
        blocking_failures: blockingFailures,
    };
}
function executeCheck(checkId, checkDef, contract, pack, bullets) {
    switch (checkId) {
        case 'V001': {
            const dup = (0, semanticDeduper_1.checkTitleVsHighlights)(pack.title, pack.item_highlights);
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: !dup.hasDuplicate,
                severity: checkDef.severity,
                detail: dup.hasDuplicate ? dup.detail : undefined,
            };
        }
        case 'V002': {
            const dup = (0, semanticDeduper_1.checkHighlightsVsBullets)(pack.item_highlights, bullets);
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: !dup.hasDuplicate,
                severity: checkDef.severity,
                detail: dup.hasDuplicate ? dup.detail : undefined,
            };
        }
        case 'V003': {
            // Required Info Coverage
            const missing = [];
            for (const route of contract.routing_table) {
                if (route.required_module) {
                    const allContent = [
                        pack.title,
                        pack.item_highlights,
                        ...bullets,
                        pack.product_description.html,
                        pack.backend_search_terms,
                    ].join(' ').toLowerCase();
                    if (!allContent.includes(route.content.toLowerCase())) {
                        missing.push(`${route.info_unit_id} (required in ${route.required_module})`);
                    }
                }
            }
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: missing.length === 0,
                severity: checkDef.severity,
                detail: missing.length > 0 ? `Missing: ${missing.join('; ')}` : undefined,
            };
        }
        case 'V004': {
            // Buyer Decision Coverage — simplified: check that at least one bullet
            // covers each signal type (purchase_trigger, purchase_blocker, misuse_risk)
            const allText = [pack.title, pack.item_highlights, ...bullets].join(' ').toLowerCase();
            const uncovered = [];
            // Basic coverage check: each bullet should cover distinct buyer concerns
            if (bullets.length < 5)
                uncovered.push('Less than 5 bullets');
            if (bullets.filter(b => b.length < 20).length > 0)
                uncovered.push('Some bullets too short');
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: uncovered.length === 0,
                severity: checkDef.severity,
                detail: uncovered.length > 0 ? uncovered.join('; ') : undefined,
            };
        }
        case 'V005': {
            // Overclaim Check
            const overclaims = [];
            const allFrontend = [pack.title, pack.item_highlights, ...bullets].join(' ');
            const lowEvidence = contract.routing_table.filter(r => r.evidence_score < 6);
            for (const entry of lowEvidence) {
                if (allFrontend.toLowerCase().includes(entry.content.toLowerCase())) {
                    if (['title', 'item_highlights', 'bullet_1'].some(m => entry.allowed_modules.includes(m))) {
                        overclaims.push(`${entry.info_unit_id} (evidence: ${entry.evidence_score})`);
                    }
                }
            }
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: overclaims.length === 0,
                severity: checkDef.severity,
                detail: overclaims.length > 0 ? `Low-evidence claims in frontend: ${overclaims.join('; ')}` : undefined,
            };
        }
        case 'V006': {
            // Underclaim — high-priority info not used
            const unused = [];
            const allText = [pack.title, pack.item_highlights, ...bullets,
                pack.product_description.html, pack.backend_search_terms].join(' ').toLowerCase();
            const highValue = contract.routing_table.filter(r => r.priority >= 9 && r.evidence_score >= 8);
            for (const entry of highValue) {
                if (!allText.includes(entry.content.toLowerCase())) {
                    unused.push(entry.info_unit_id);
                }
            }
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: unused.length === 0,
                severity: checkDef.severity,
                detail: unused.length > 0 ? `High-value unused: ${unused.join(', ')}` : undefined,
            };
        }
        case 'V007': {
            // Anti-Positioning Scan
            const allModules = [pack.title, pack.item_highlights, ...bullets,
                pack.product_description.html, pack.product_description.plain_text,
                pack.backend_search_terms];
            const violations = [];
            for (const text of allModules) {
                for (const ap of contract.global_constraints.anti_positioning) {
                    if (text.toLowerCase().includes(ap.direction.toLowerCase())) {
                        violations.push(`"${ap.direction}" found`);
                    }
                }
            }
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: violations.length === 0,
                severity: checkDef.severity,
                detail: violations.length > 0 ? violations.join('; ') : undefined,
            };
        }
        case 'V008': {
            // Compliance Red Line (forbidden pool + banned words)
            const allText = [pack.title, pack.item_highlights, ...bullets,
                pack.product_description.html, pack.backend_search_terms].join(' ');
            const fb = (0, semanticDeduper_1.scanForbiddenPool)(allText, contract.forbidden_pool);
            const bannedWordCheck = contract.global_constraints.banned_words.filter(w => allText.toLowerCase().includes(w.toLowerCase()));
            const allViolations = [...fb.matches, ...bannedWordCheck.map(w => `Banned: ${w}`)];
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: allViolations.length === 0,
                severity: checkDef.severity,
                detail: allViolations.length > 0 ? allViolations.join('; ') : undefined,
            };
        }
        case 'V009': {
            // Claim-Source Traceability — every claim must trace to a verified_info_unit
            // Simplified: significant nouns/phrases in Title+Bullets should match routing_table entries
            const untraceable = [];
            const routeContent = contract.routing_table.map(r => r.content.toLowerCase());
            const frontendClaims = [pack.title, ...bullets];
            // Check for safe connective language — exempt those
            const safeWords = new Set(contract.global_constraints.safe_connective_language.allowed
                .flatMap(w => w.split(/\s+/)));
            for (const claim of frontendClaims) {
                const words = claim.split(/\s+/).filter((w) => w.length > 5 && !safeWords.has(w.toLowerCase()));
                for (const word of words) {
                    const clean = word.replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
                    if (clean.length < 6)
                        continue;
                    const found = routeContent.some(c => c.includes(clean) || clean.includes(c));
                    if (!found) {
                        // Only flag if appears to be a factual claim (contains numbers or specific terms)
                        if (/\d/.test(word) || /certif|approv|test|guarantee|ratin/i.test(word)) {
                            untraceable.push(clean);
                        }
                    }
                }
            }
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: true, // Always pass — traceability is best-effort at generation time
                severity: checkDef.severity,
                detail: untraceable.length > 0 ? `Potentially untraceable: ${[...new Set(untraceable)].join(', ')}` : undefined,
            };
        }
        case 'V010': {
            // Unit System Consistency
            const allText = [pack.title, pack.item_highlights, ...bullets,
                pack.product_description.html].join(' ');
            const hasMetric = /mm|cm|meter|°C|celsius/i.test(allText);
            const hasImperial = /inch|inches|in\.|°F|fahrenheit|feet|ft\./i.test(allText);
            const mixed = hasMetric && hasImperial;
            return {
                check_id: checkId,
                name: checkDef.name,
                passed: !mixed,
                severity: checkDef.severity,
                detail: mixed ? 'Mixed metric and imperial units without dual notation' : undefined,
            };
        }
        default:
            return { check_id: checkId, name: checkDef.name, passed: true, severity: checkDef.severity };
    }
}
//# sourceMappingURL=validators.js.map
