"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.titleHighlightsDedupCheck = titleHighlightsDedupCheck;
exports.semanticDuplicateCheck = semanticDuplicateCheck;
const HIGHLIGHT_ELIGIBLE_TAGS = new Set([
    'certification', 'critical_spec', 'compatibility', 'variant_spec',
    'package_contents', 'material', 'structure', 'benefit_led_feature',
    'comparison_relevant_detail', 'performance_metric', 'usage_boundary',
    'short_scenario', 'core_differentiator', 'category_decision_critical',
]);
function normalize(value) {
    return value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/\s+/g, ' ');
}
function selectionFacts(value) {
    const facts = new Set();
    const matches = value.match(/\b\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?\s*(?:pcs|awg|mm|cm|in|inch|oz|lb|lbs|v|a|w)\b/gi) || [];
    matches.forEach(match => facts.add(normalize(match)));
    const normalized = normalize(value);
    if (/\bmale\b/.test(normalized))
        facts.add('male');
    if (/\bfemale\b/.test(normalized))
        facts.add('female');
    return facts;
}
function titleHighlightsDedupCheck(pack, contract) {
    const failures = [];
    const evidence = [];
    const titleNormalized = normalize(pack.title);
    const phrases = pack.item_highlights.split(/,\s*/).map(p => p.trim()).filter(Boolean);
    const duplicatePhrases = phrases.filter(phrase => {
        const normalized = normalize(phrase);
        return normalized.length > 0 && titleNormalized.includes(normalized);
    });
    if (duplicatePhrases.length > 0) {
        failures.push({
            check_id: 'C005', module: 'item_highlights',
            issue: 'Complete Title information repeated in Highlights',
            found: duplicatePhrases.join(', '),
            suggestion: 'Remove the repeated phrase. Highlights must add information beyond the final Title.',
        });
    }
    const repeatedFacts = [...selectionFacts(pack.title)].filter(fact => selectionFacts(pack.item_highlights).has(fact));
    if (repeatedFacts.length > 0) {
        failures.push({
            check_id: 'C005', module: 'item_highlights',
            issue: 'Title-owned selection facts repeated in Highlights',
            found: repeatedFacts.join(', '),
            suggestion: 'Do not repeat Title quantity, unit, range, gender, or core specification facts in Highlights.',
        });
    }
    const comparative = phrases.filter(phrase => /\b(?:better|more|less|stronger|thicker|faster)\b.*\bthan\b|\bbest\b/i.test(phrase));
    if (comparative.length > 0) {
        failures.push({
            check_id: 'C005', module: 'item_highlights',
            issue: 'Comparative or subjective Highlights wording',
            found: comparative.join(', '),
            suggestion: 'Rewrite as an objective, evidence-backed feature phrase.',
        });
    }
    const titleOwnedIds = new Set(contract.module_contracts.title.required_info_units || []);
    for (const phrase of phrases) {
        const phraseNormalized = normalize(phrase);
        const matches = contract.routing_table.filter(route => {
            const contentNormalized = normalize(route.content || '');
            return contentNormalized.length > 0 &&
                (contentNormalized === phraseNormalized || contentNormalized.includes(phraseNormalized) || phraseNormalized.includes(contentNormalized));
        });
        const eligible = matches.some(route => route.allowed_modules.includes('item_highlights') &&
            !titleOwnedIds.has(route.info_unit_id) &&
            route.evidence_score >= 6 &&
            route.priority >= 6 &&
            (route.type_tags || []).some(tag => HIGHLIGHT_ELIGIBLE_TAGS.has(tag)));
        if (!eligible) {
            failures.push({
                check_id: 'C005', module: 'item_highlights',
                issue: 'Highlights phrase is not an eligible routed feature',
                found: phrase,
                suggestion: 'Route this phrase as a verified feature, benefit-led feature, or comparison detail with decision value, or remove it.',
            });
        }
    }
    evidence.push(`Checked ${phrases.length} Highlights phrases for Title ownership, objective wording, routing, evidence, and decision value`);
    if (failures.length === 0)
        evidence.push('All Highlights phrases are non-Title, eligible, and evidence-backed ✓');
    return {
        result: { check_id: 'C005', name: 'Title ↔ Highlights Eligibility and Information Gain', description: 'Highlights contain only routed, evidence-backed, non-Title feature or comparison phrases', passed: failures.length === 0, severity: 'blocking', evidence },
        failures,
    };
}
function semanticDuplicateCheck(pack) {
    const failures = [];
    const evidence = [];
    const hlPhrases = pack.item_highlights.split(/,\s*/).map(p => p.toLowerCase().trim()).filter(p => p.length > 5);
    const bullets = pack.bullet_points.map(b => `${b.decision_label}: ${b.body}`);
    // Check Highlights vs Bullets for verbatim copy
    for (const b of bullets) {
        const bl = b.toLowerCase();
        for (const phrase of hlPhrases) {
            if (phrase.length > 8 && bl.includes(phrase)) {
                // Allow expansion: if bullet text is significantly longer than highlights phrase,
                // it's expanding/explaining, not copying verbatim
                const bulletMatch = bl.indexOf(phrase);
                const bulletContext = bl.substring(bulletMatch, bulletMatch + phrase.length + 30);
                // Expansion: bullet adds >=3 significant words after the highlights phrase
                const wordsAfter = bulletContext.substring(phrase.length).split(/\s+/).filter((w) => w.length > 2).length;
                if (wordsAfter >= 3) {
                    continue; // expansion detected — bullet is explaining, not copying
                }
                failures.push({
                    check_id: 'C006', module: 'bullets',
                    issue: 'Verbatim Highlights phrase found in Bullet',
                    found: `"${phrase}" → "${b.substring(0, 80)}..."`,
                    suggestion: 'Bullets should expand/explain, not repeat verbatim. Rephrase in buyer-relevant language.',
                });
            }
        }
    }
    // Check cross-bullet duplication
    const bulletTokens = bullets.map((b, i) => ({
        index: i + 1,
        tokens: new Set(b.toLowerCase().split(/\s+/).filter(w => w.length > 6)),
    }));
    for (let i = 0; i < bulletTokens.length; i++) {
        for (let j = i + 1; j < bulletTokens.length; j++) {
            const overlap = [...bulletTokens[i].tokens].filter(t => bulletTokens[j].tokens.has(t));
            if (overlap.length > 3) {
                failures.push({
                    check_id: 'C006', module: `bullet_${i + 1}`,
                    issue: `Cross-bullet semantic overlap with bullet_${j + 1}`,
                    found: `${overlap.length} shared significant words: ${overlap.slice(0, 5).join(', ')}`,
                    suggestion: 'Each bullet should cover a distinct topic. Remove or rephrase overlapping content.',
                });
            }
        }
    }
    evidence.push(`Scanned ${hlPhrases.length} Highlights phrases against ${bullets.length} bullets`);
    if (failures.length === 0)
        evidence.push('No verbatim or excessive cross-module duplication ✓');
    return {
        result: { check_id: 'C006', name: 'Cross-Module Semantic Duplicate Check', description: 'Bullets expand but do not verbatim copy Highlights; each bullet covers a distinct topic', passed: failures.length === 0, severity: 'blocking', evidence },
        failures,
    };
}
//# sourceMappingURL=dedupCheck.js.map
