"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.evidenceTraceCheck = evidenceTraceCheck;
function evidenceTraceCheck(pack, contract) {
    const failures = [];
    const evidence = [];
    const verifiedContent = contract.verified_pool.map(u => u.content.toLowerCase());
    const safeConnectives = new Set(contract.global_constraints.safe_connective_language.allowed
        .flatMap(w => w.split(/\s+/).map(x => x.toLowerCase())));
    // Check Title for untraceable claims
    const titleWords = pack.title.split(/[\s,]+/).filter((w) => w.length > 4);
    for (const word of titleWords) {
        const clean = word.replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
        if (clean.length < 5 || safeConnectives.has(clean))
            continue;
        const found = verifiedContent.some(c => c.includes(clean));
        if (!found) {
            failures.push({
                check_id: 'C004', module: 'title',
                issue: 'Potentially untraceable claim in Title',
                found: `"${word}" not in verified_pool`,
                suggestion: 'Remove or verify. Title claims must have evidence ≥8.',
            });
        }
    }
    // Check Bullets for key claims
    for (const b of pack.bullet_points) {
        const bodyWords = b.body.split(/\s+/).filter((w) => w.length > 5);
        for (const word of bodyWords.slice(0, 8)) { // check first 8 significant words
            const clean = word.replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
            if (clean.length < 6 || safeConnectives.has(clean))
                continue;
            const found = verifiedContent.some(c => c.includes(clean) || clean.includes(c.replace(/\s+/g, '')));
            if (!found && /[A-Z]/.test(word)) { // proper nouns or specific terms
                failures.push({
                    check_id: 'C004', module: `bullet_${b.number}`,
                    issue: 'Potentially untraceable claim in Bullet',
                    found: `"${word}"`,
                    suggestion: 'Ensure this claim traces to a verified_info_unit with evidence ≥6.',
                });
            }
        }
    }
    evidence.push(`Verified pool: ${contract.verified_pool.length} units available for tracing`);
    if (failures.length === 0)
        evidence.push('All claims traceable to verified_info_unit ✓');
    return {
        result: { check_id: 'C004', name: 'Evidence Chain Traceability', description: 'Every claim in Title and Bullets traces to a verified_info_unit or safe connective language', passed: failures.length < 3, severity: 'warning', evidence },
        failures,
    };
}
//# sourceMappingURL=evidenceCheck.js.map
