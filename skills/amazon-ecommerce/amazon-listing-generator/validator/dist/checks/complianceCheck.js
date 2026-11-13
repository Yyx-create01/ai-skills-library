"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.complianceCheck = complianceCheck;
const PROMO_PATTERNS = [
    { pattern: /\b(best|perfect|ultimate|superior|#1|top.rated|best.selling)\b/i, label: 'superlative claim' },
    { pattern: /\b(guaranteed|100%|absolutely|never fail|lifetime warranty)\b/i, label: 'guarantee language' },
    { pattern: /\b(professional.grade|medical.grade|military.grade|industrial.grade)\b/i, label: 'unverified grade claim' },
    { pattern: /[!]{2,}|★{2,}|[※◆▶▶]/, label: 'special characters or symbols' },
    { pattern: /\b(click|buy now|limited time|hurry|don't miss|act now)\b/i, label: 'promotional urgency language' },
];
function complianceCheck(pack, rules) {
    const failures = [];
    const evidence = [];
    const modules = [
        { name: 'title', text: pack.title },
        { name: 'item_highlights', text: pack.item_highlights },
        ...pack.bullet_points.map(b => ({ name: `bullet_${b.number}`, text: `${b.decision_label}: ${b.body}` })),
        { name: 'product_description', text: pack.product_description.html },
        { name: 'backend_search_terms', text: pack.backend_search_terms },
    ];
    // Check promo patterns
    for (const mod of modules) {
        for (const { pattern, label } of PROMO_PATTERNS) {
            const match = mod.text.match(pattern);
            if (match) {
                failures.push({
                    check_id: 'C003', module: mod.name,
                    issue: `Prohibited ${label}`,
                    found: `"${match[0]}"`,
                    suggestion: 'Remove promotional language. Use factual, non-promotional wording.',
                });
            }
        }
    }
    // Check rules.json banned_content
    for (const mod of modules) {
        for (const ban of rules.banned_content) {
            if (mod.text.toLowerCase().includes(ban.toLowerCase())) {
                failures.push({
                    check_id: 'C003', module: mod.name,
                    issue: 'Amazon-prohibited content',
                    found: `"${ban}"`,
                    suggestion: `Remove — prohibited per ${rules.marketplace} policy (baseline: ${rules.rule_baseline_date}).`,
                });
            }
        }
    }
    // Check category-specific bans
    for (const mod of modules) {
        for (const ban of rules.category_specific_bans) {
            if (mod.text.toLowerCase().includes(ban.toLowerCase())) {
                failures.push({
                    check_id: 'C003', module: mod.name,
                    issue: 'Category-prohibited term',
                    found: `"${ban}"`,
                    suggestion: `Remove — banned in this category on ${rules.marketplace}.`,
                });
            }
        }
    }
    evidence.push(`Scanned ${PROMO_PATTERNS.length} promo patterns + ${rules.banned_content.length} banned terms + ${rules.category_specific_bans.length} category bans`);
    if (failures.length === 0)
        evidence.push('No compliance violations ✓');
    return {
        result: { check_id: 'C003', name: 'Compliance Red Line Check', description: 'No promo words, superlatives, guarantees, special characters, or category-prohibited terms', passed: failures.length === 0, severity: 'blocking', evidence },
        failures,
    };
}
//# sourceMappingURL=complianceCheck.js.map
