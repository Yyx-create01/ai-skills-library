"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.forbiddenCheck = forbiddenCheck;
function forbiddenCheck(pack, contract) {
    const failures = [];
    const evidence = [];
    const modules = [
        { name: 'title', text: pack.title },
        { name: 'item_highlights', text: pack.item_highlights },
        ...pack.bullet_points.map(b => ({ name: `bullet_${b.number}`, text: `${b.decision_label}: ${b.body}` })),
        { name: 'product_description', text: pack.product_description.html },
        { name: 'backend_search_terms', text: pack.backend_search_terms },
    ];
    const scannable = contract.forbidden_pool.filter(f => f.scope === 'all_modules' || f.scope === 'frontend_only');
    for (const mod of modules) {
        for (const fb of scannable) {
            if (mod.text.toLowerCase().includes(fb.term_or_claim.toLowerCase())) {
                failures.push({
                    check_id: 'C002', module: mod.name,
                    issue: `Forbidden term/claim detected`,
                    found: `"${fb.term_or_claim}" — ${fb.reason}`,
                    suggestion: 'Remove or replace with allowed alternative.',
                });
            }
        }
    }
    // Anti-positioning check — skip legitimate boundary/usage statements
    for (const mod of modules) {
        for (const ap of contract.global_constraints.anti_positioning) {
            const lowerText = mod.text.toLowerCase();
            const lowerDir = ap.direction.toLowerCase();
            if (!lowerText.includes(lowerDir))
                continue;
            // Exempt: boundary statements that EXPLICITLY NEGATE the anti-positioned direction
            // "Not for outdoor use" = boundary ✅   "Perfect for outdoor use" = violation ❌
            const isBoundaryStatement = /\bnot\b/i.test(ap.direction) &&
                /(not for|not designed for|not intended for|not suitable for|not rated for|do not use)/i.test(mod.text);
            if (!isBoundaryStatement) {
                failures.push({
                    check_id: 'C002', module: mod.name,
                    issue: 'Anti-positioning direction promoted (not a boundary statement)',
                    found: `"${ap.direction}" — ${ap.reason}`,
                    suggestion: 'Remove promotional use of this direction. Boundary statements ("Not for X") are allowed.',
                });
            }
        }
    }
    // Brand banned words
    for (const mod of modules) {
        for (const bw of contract.global_constraints.banned_words) {
            if (mod.text.toLowerCase().includes(bw.toLowerCase())) {
                failures.push({
                    check_id: 'C002', module: mod.name,
                    issue: 'Brand-level banned word detected',
                    found: `"${bw}"`,
                    suggestion: 'Remove per brand tone constraints.',
                });
            }
        }
    }
    if (scannable.length > 0)
        evidence.push(`Scanned ${scannable.length} forbidden terms across ${modules.length} modules`);
    if (failures.length === 0)
        evidence.push('No forbidden terms detected ✓');
    return {
        result: { check_id: 'C002', name: 'Forbidden Pool Scan', description: 'No banned words, forbidden claims, or anti-positioning terms in any module', passed: failures.length === 0, severity: 'blocking', evidence },
        failures,
    };
}
//# sourceMappingURL=forbiddenCheck.js.map
