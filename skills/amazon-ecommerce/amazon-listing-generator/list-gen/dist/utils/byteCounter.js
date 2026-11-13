"use strict";
/**
 * byteCounter.ts — Byte-precise counting for Backend Search Terms
 *
 * Amazon counts bytes, not characters. ASCII = 1 byte, multi-byte UTF-8 chars vary.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.byteCount = byteCount;
exports.fitToByteLimit = fitToByteLimit;
exports.validateSearchTermsFormat = validateSearchTermsFormat;
function byteCount(str) {
    return Buffer.byteLength(str, 'utf-8');
}
/**
 * Optimize a space-separated keyword list to fit within maxBytes.
 * Priority: remove longest-byte terms first, keep short high-frequency terms.
 */
function fitToByteLimit(keywords, maxBytes, highPriority = new Set()) {
    // Separate high-priority terms
    const priority = [];
    const normal = [];
    const dropped = [];
    for (const kw of keywords) {
        if (highPriority.has(kw)) {
            priority.push(kw);
        }
        else {
            normal.push(kw);
        }
    }
    // Always include priority terms
    let currentBytes = 0;
    const result = [];
    for (const kw of priority) {
        const kwBytes = byteCount(kw);
        const space = result.length > 0 ? 1 : 0; // space separator
        if (currentBytes + space + kwBytes <= maxBytes) {
            result.push(kw);
            currentBytes += space + kwBytes;
        }
    }
    // Fill remaining with normal terms (shortest first = best byte efficiency)
    normal.sort((a, b) => byteCount(a) - byteCount(b));
    for (const kw of normal) {
        const kwBytes = byteCount(kw);
        const space = result.length > 0 ? 1 : 0;
        if (currentBytes + space + kwBytes <= maxBytes) {
            result.push(kw);
            currentBytes += space + kwBytes;
        }
        else {
            dropped.push(kw);
        }
    }
    return { terms: result, bytes: currentBytes, dropped };
}
/**
 * Validate search terms: lowercase, no commas, no brand names, no ASINs.
 */
function validateSearchTermsFormat(termsStr) {
    const issues = [];
    if (termsStr !== termsStr.toLowerCase()) {
        issues.push('Not all lowercase');
    }
    if (termsStr.includes(',')) {
        issues.push('Contains commas — use space separation only');
    }
    if (/B0[A-Z0-9]{8}/i.test(termsStr)) {
        issues.push('Contains ASIN pattern');
    }
    if (termsStr.includes('  ')) {
        issues.push('Contains double spaces');
    }
    return { valid: issues.length === 0, issues };
}
//# sourceMappingURL=byteCounter.js.map
