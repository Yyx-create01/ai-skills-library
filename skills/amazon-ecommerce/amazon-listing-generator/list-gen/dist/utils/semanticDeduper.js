"use strict";
/**
 * semanticDeduper.ts — Duplicate Detection across Modules
 *
 * Rules (from SKILL.md):
 *   ① Title-owned information units do not repeat in Highlights
 *   ② Shared function words are harmless; repeated quantity/unit/range/gender facts are not
 *   ③ Highlights add verified feature or comparison information instead of paraphrasing Title
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.checkTitleVsHighlights = checkTitleVsHighlights;
exports.checkHighlightsVsBullets = checkHighlightsVsBullets;
exports.checkCrossBulletDuplication = checkCrossBulletDuplication;
exports.scanForbiddenPool = scanForbiddenPool;
/**
 * Check Title vs Item Highlights for inappropriate duplication.
 * Shared grammar words are exempt, but selection facts are not.
 */
function checkTitleVsHighlights(title, highlights) {
    const normalize = function (value) {
        return value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/\s+/g, ' ');
    };
    const facts = function (value) {
        const result = new Set();
        const matches = value.match(/\b\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?\s*(?:pcs|awg|mm|cm|in|inch|oz|lb|lbs|v|a|w)\b/gi) || [];
        matches.forEach(function (match) { result.add(normalize(match)); });
        const normalized = normalize(value);
        if (/\bmale\b/.test(normalized))
            result.add('male');
        if (/\bfemale\b/.test(normalized))
            result.add('female');
        return result;
    };
    const titleNormalized = normalize(title);
    const phrases = highlights.split(/,\s*/).map(function (p) { return p.trim(); }).filter(Boolean);
    const duplicatePhrases = phrases.filter(function (phrase) {
        const normalized = normalize(phrase);
        return normalized.length > 0 && titleNormalized.includes(normalized);
    });
    const titleFacts = facts(title);
    const highlightFacts = facts(highlights);
    const repeatedFacts = [...titleFacts].filter(function (fact) { return highlightFacts.has(fact); });
    if (duplicatePhrases.length > 0 || repeatedFacts.length > 0) {
        return {
            hasDuplicate: true,
            detail: `Repeated Title information: phrases=[${duplicatePhrases.join(', ')}], selection facts=[${repeatedFacts.join(', ')}]`,
            suggestion: 'Remove Title-owned information from Highlights and replace it with a verified non-Title feature or comparison detail.',
        };
    }
    return { hasDuplicate: false, detail: '', suggestion: '' };
}
/**
 * Check Highlights vs Bullets for verbatim copy.
 * Functional expansion is allowed (same topic, different words).
 */
function checkHighlightsVsBullets(highlights, bullets) {
    const hlPhrases = highlights.split(/,\s*/).map(p => p.toLowerCase().trim()).filter(p => p.length > 5);
    for (const bullet of bullets) {
        const bl = bullet.toLowerCase();
        for (const phrase of hlPhrases) {
            // Check for verbatim presence
            if (phrase.length > 8 && bl.includes(phrase)) {
                return {
                    hasDuplicate: true,
                    detail: `Highlights phrase "${phrase}" appears verbatim in: "${bullet.substring(0, 80)}..."`,
                    suggestion: 'Bullet should expand/explain, not repeat the Highlights phrase.',
                };
            }
        }
    }
    return { hasDuplicate: false, detail: '', suggestion: '' };
}
/**
 * Check cross-bullet duplication.
 */
function checkCrossBulletDuplication(bullets) {
    const seen = new Set();
    for (let i = 0; i < bullets.length; i++) {
        const tokens = bullets[i].toLowerCase().split(/\s+/).filter(w => w.length > 5);
        for (const token of tokens) {
            if (seen.has(token) && token.length > 7) {
                return {
                    hasDuplicate: true,
                    detail: `Word "${token}" repeated across bullets (Bullet ${i + 1} vs earlier)`,
                    suggestion: 'Each bullet should cover a distinct topic. Remove or rephrase.',
                };
            }
            seen.add(token);
        }
    }
    return { hasDuplicate: false, detail: '', suggestion: '' };
}
/**
 * Check if text contains any forbidden pool terms.
 */
function scanForbiddenPool(text, forbiddenTerms) {
    const lower = text.toLowerCase();
    const matches = [];
    for (const entry of forbiddenTerms) {
        if (entry.scope === 'all_modules' || entry.scope === 'frontend_only') {
            if (lower.includes(entry.term_or_claim.toLowerCase())) {
                matches.push(`${entry.term_or_claim} (${entry.reason})`);
            }
        }
    }
    return { found: matches.length > 0, matches };
}
//# sourceMappingURL=semanticDeduper.js.map
