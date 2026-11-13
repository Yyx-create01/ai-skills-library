"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.backendTermsCheck = backendTermsCheck;
function backendTermsCheck(pack, contract, rules) {
    const failures = [];
    const evidence = [];
    const terms = pack.backend_search_terms;
    // Must be lowercase
    if (terms !== terms.toLowerCase()) {
        failures.push({
            check_id: 'C010', module: 'backend_search_terms',
            issue: 'Not all lowercase',
            found: 'Mixed case detected',
            suggestion: 'Convert all search terms to lowercase.',
        });
    }
    else {
        evidence.push('Lowercase ✓');
    }
    // No commas
    if (terms.includes(',')) {
        failures.push({
            check_id: 'C010', module: 'backend_search_terms',
            issue: 'Contains commas',
            found: `"${terms.substring(0, 80)}..."`,
            suggestion: 'Use space separation only. Remove all commas.',
        });
    }
    else {
        evidence.push('No commas ✓');
    }
    // No brand names (own brand OR competitor brands)
    const brandPatterns = [
        new RegExp(`\\b${contract.global_constraints.brand}\\b`, 'i'),
        /\b(ticonn|twidec|airic|3m|sta.?kon|klein|nilight)\b/i,
    ];
    for (const pattern of brandPatterns) {
        const match = terms.match(pattern);
        if (match) {
            failures.push({
                check_id: 'C010', module: 'backend_search_terms',
                issue: 'Contains brand name',
                found: `"${match[0]}"`,
                suggestion: 'Amazon prohibits brand names in search terms. Remove.',
            });
        }
    }
    if (failures.filter(f => f.issue.includes('brand')).length === 0) {
        evidence.push('No brand names ✓');
    }
    // No ASINs
    if (/B0[A-Z0-9]{8}/i.test(terms)) {
        failures.push({
            check_id: 'C010', module: 'backend_search_terms',
            issue: 'Contains ASIN pattern',
            found: terms.match(/B0[A-Z0-9]{8}/i)[0],
            suggestion: 'Remove ASIN from search terms.',
        });
    }
    else {
        evidence.push('No ASINs ✓');
    }
    // No duplicate words
    const words = terms.split(/\s+/);
    const seen = new Set();
    const dups = [];
    for (const w of words) {
        if (seen.has(w))
            dups.push(w);
        seen.add(w);
    }
    if (dups.length > 0) {
        failures.push({
            check_id: 'C010', module: 'backend_search_terms',
            issue: 'Duplicate words detected',
            found: dups.join(', '),
            suggestion: 'Remove duplicate words to free bytes for additional keywords.',
        });
    }
    else {
        evidence.push('No duplicates ✓');
    }
    // No forbidden pool terms (search_terms_only scope)
    for (const fb of contract.forbidden_pool.filter(f => f.scope === 'search_terms_only' || f.scope === 'all_modules')) {
        if (terms.toLowerCase().includes(fb.term_or_claim.toLowerCase())) {
            failures.push({
                check_id: 'C010', module: 'backend_search_terms',
                issue: 'Forbidden term in search terms',
                found: `"${fb.term_or_claim}" — ${fb.reason}`,
                suggestion: 'Remove.',
            });
        }
    }
    // Byte count
    const bytes = Buffer.byteLength(terms, 'utf-8');
    const maxBytes = rules.char_limits.search_terms_bytes;
    evidence.push(`Bytes: ${bytes}/${maxBytes} ${bytes <= maxBytes ? '✓' : '✗'}`);
    if (bytes > maxBytes) {
        failures.push({
            check_id: 'C010', module: 'backend_search_terms',
            issue: `Exceeds ${maxBytes}-byte limit`,
            found: `${bytes} bytes`,
            suggestion: 'Drop longest-byte terms first; prefer multiple short words.',
        });
    }
    return {
        result: { check_id: 'C010', name: 'Backend Search Terms Format', description: `Lowercase, space-separated, ≤${maxBytes} bytes, no brand/ASIN/duplicates/forbidden`, passed: failures.length === 0, severity: 'blocking', evidence },
        failures,
    };
}
//# sourceMappingURL=backendTermsCheck.js.map
