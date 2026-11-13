"use strict";
/**
 * compression.ts — Per-module compression with required-info preservation
 *
 * Title:      remove lowest-priority segments, shorten Variant Spec
 * Highlights: drop low-decision-value phrases first; preserve verified non-Title features
 * Bullet:     shorten explanation, keep Decision Label + core numbers
 * Description: drop lowest-priority paragraphs
 * Search Terms: drop longest-byte words first
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.compressTitle = compressTitle;
exports.compressHighlights = compressHighlights;
exports.compressBullet = compressBullet;
exports.compressDescription = compressDescription;
exports.compressSearchTerms = compressSearchTerms;
// ═══════════════════════════════════════════════════════════════
// Title
// ═══════════════════════════════════════════════════════════════
function compressTitle(title, maxChars, contract) {
    if (title.length <= maxChars)
        return { compressed: title, log: [], migrated: [] };
    const log = [];
    const migrated = [];
    const parts = title.split(/,\s*/);
    const cannotDelete = new Set((contract.compression_rules.cannot_delete || []).map(function (s) { return s.toLowerCase(); }));
    // Rank: 1=must keep, 9=drop first
    const ranked = parts.map(function (p, i) {
        const lp = p.toLowerCase();
        let rank = 5;
        if ([...cannotDelete].some(function (cd) { return lp.includes(cd); }))
            rank = 1;
        else if (i < 2)
            rank = 2;
        return { part: p, rank: rank, index: i };
    });
    ranked.sort(function (a, b) { return b.rank - a.rank; });
    let current = [...parts];
    for (var i = 0; i < ranked.length; i++) {
        const item = ranked[i];
        if (item.rank <= 1)
            continue;
        const candidate = current.filter(function (_, idx) { return idx !== item.index; }).join(', ');
        if (candidate.length <= maxChars) {
            log.push('Removed: "' + item.part + '"');
            if (item.rank <= 5)
                migrated.push(item.part);
            return { compressed: candidate, log, migrated };
        }
        // Try shorten
        const short = item.part.substring(0, Math.floor(item.part.length * 0.6)).trim();
        const shortCandidate = current.map(function (p, idx) { return idx === item.index ? short : p; }).join(', ');
        if (shortCandidate.length <= maxChars) {
            log.push('Shortened: "' + item.part + '" → "' + short + '"');
            return { compressed: shortCandidate, log, migrated };
        }
    }
    return { compressed: title.substring(0, maxChars - 3), log: ['WARNING: Hard truncation'], migrated: [] };
}
// ═══════════════════════════════════════════════════════════════
// Highlights
// ═══════════════════════════════════════════════════════════════
function compressHighlights(highlights, maxChars, requiredIds, contract) {
    if (highlights.length <= maxChars)
        return { compressed: highlights, log: [] };
    const phrases = highlights.split(/,\s*/);
    const log = [];
    // Priority: 1=keep high-value objective features, 9=drop generic context first.
    const keepPatterns = ['certif', 'compatib', 'listed', 'coded', 'insulated', 'storage', 'structure'];
    const dropPatterns = ['audience', 'perfect for', 'ideal for', 'professional', 'application'];
    const scored = phrases.map(function (p) {
        const lp = p.toLowerCase();
        let score = 5;
        for (var i = 0; i < keepPatterns.length; i++) {
            if (lp.includes(keepPatterns[i])) {
                score = 1;
                break;
            }
        }
        for (var j = 0; j < dropPatterns.length; j++) {
            if (lp.includes(dropPatterns[j])) {
                score = 9;
                break;
            }
        }
        return { phrase: p, score: score };
    });
    scored.sort(function (a, b) { return b.score - a.score; });
    const kept = [];
    for (var i = 0; i < scored.length; i++) {
        const item = scored[i];
        const candidate = kept.join(', ');
        const newLen = candidate.length + (kept.length > 0 ? 2 : 0) + item.phrase.length;
        if (newLen <= maxChars) {
            kept.push(item.phrase);
        }
        else {
            log.push('Dropped: "' + item.phrase + '"');
        }
    }
    if (kept.length === 0) {
        return { compressed: highlights.substring(0, maxChars), log: ['WARNING: Hard truncation'] };
    }
    return { compressed: kept.join(', '), log };
}
// ═══════════════════════════════════════════════════════════════
// Bullet
// ═══════════════════════════════════════════════════════════════
function compressBullet(bullet, maxChars) {
    const full = bullet.decision_label + ': ' + bullet.body;
    if (full.length <= maxChars)
        return { compressed: full, log: '' };
    let body = bullet.body;
    // 1. Remove parenthetical asides
    body = body.replace(/\s*\([^)]*\)/g, '');
    // 2. Remove filler clauses
    body = body.replace(/,\s*(whether you are|no need to|perfect for|learn more at)[^,.]*/gi, '');
    // 3. Remove trailing "designed for X" if redundant
    body = body.replace(/,\s*designed for\s+[^,.]*$/gi, '');
    // 4. Remove double spaces
    body = body.replace(/\s+/g, ' ').trim();
    let compressed = bullet.decision_label + ': ' + body;
    if (compressed.length <= maxChars) {
        return { compressed, log: 'Shortened: removed filler clauses' };
    }
    // Hard truncation — preserve Decision Label
    const labelLen = bullet.decision_label.length + 2;
    const bodyMax = maxChars - labelLen;
    if (bodyMax < 10) {
        return { compressed: full.substring(0, maxChars), log: 'WARNING: Label too long — hard truncation' };
    }
    body = body.substring(0, bodyMax);
    compressed = bullet.decision_label + ': ' + body;
    return { compressed, log: 'WARNING: Hard truncation — verify required info preserved' };
}
// ═══════════════════════════════════════════════════════════════
// Description
// ═══════════════════════════════════════════════════════════════
function compressDescription(html, maxChars) {
    if (html.length <= maxChars)
        return { compressed: html, log: [] };
    // Split into paragraphs
    const parts = html.split(/\n/);
    const log = [];
    // Priority: keep P1 (intro) and P5 (boundary), drop middle paragraphs first
    const ranked = parts.map(function (p, i) {
        let rank = 5;
        if (i === 0)
            rank = 1; // intro — keep
        if (i === parts.length - 1)
            rank = 2; // boundary — keep
        if (i >= 1 && i <= 3)
            rank = 9; // middle paragraphs — drop first
        return { part: p, rank: rank, index: i };
    });
    ranked.sort(function (a, b) { return b.rank - a.rank; });
    let current = parts.join('\n');
    for (var i = 0; i < ranked.length; i++) {
        const item = ranked[i];
        if (item.rank <= 2)
            continue;
        const candidate = parts.filter(function (_, idx) { return idx !== item.index; }).join('\n');
        if (candidate.length <= maxChars) {
            log.push('Removed paragraph ' + (item.index + 1));
            return { compressed: candidate, log };
        }
    }
    return { compressed: html.substring(0, maxChars), log: ['WARNING: Hard truncation'] };
}
// ═══════════════════════════════════════════════════════════════
// Search Terms — byte-level
// ═══════════════════════════════════════════════════════════════
function compressSearchTerms(terms, maxBytes) {
    const currentBytes = Buffer.byteLength(terms, 'utf-8');
    if (currentBytes <= maxBytes)
        return { compressed: terms, log: [] };
    const words = terms.split(/\s+/);
    const log = [];
    // Sort by byte length desc — drop longest first
    const scored = words.map(function (w) { return { word: w, bytes: Buffer.byteLength(w, 'utf-8') }; });
    scored.sort(function (a, b) { return b.bytes - a.bytes; });
    const kept = [...words];
    for (var i = 0; i < scored.length; i++) {
        const item = scored[i];
        if (item.bytes < 5)
            continue; // don't drop short words
        const candidate = kept.filter(function (w) { return w !== item.word; });
        const candidateBytes = Buffer.byteLength(candidate.join(' '), 'utf-8');
        if (candidateBytes <= maxBytes) {
            log.push('Dropped: "' + item.word + '" (' + item.bytes + ' bytes)');
            return { compressed: candidate.join(' '), log };
        }
    }
    // Last resort
    const truncated = terms.substring(0, maxBytes);
    return { compressed: truncated, log: ['WARNING: Hard byte truncation'] };
}
//# sourceMappingURL=compression.js.map
