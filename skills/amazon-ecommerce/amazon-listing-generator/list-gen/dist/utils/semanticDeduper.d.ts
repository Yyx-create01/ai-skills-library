/**
 * semanticDeduper.ts — Duplicate Detection across Modules
 *
 * Rules (from SKILL.md):
 *   ① Title-owned information units do not repeat in Highlights
 *   ② Shared function words are harmless; repeated quantity/unit/range/gender facts are not
 *   ③ Highlights add verified feature or comparison information instead of paraphrasing Title
 */
export interface DuplicateCheckResult {
    hasDuplicate: boolean;
    detail: string;
    suggestion: string;
}
/**
 * Check Title vs Item Highlights for inappropriate duplication.
 * Shared grammar words are exempt, but selection facts are not.
 */
export declare function checkTitleVsHighlights(title: string, highlights: string): DuplicateCheckResult;
/**
 * Check Highlights vs Bullets for verbatim copy.
 * Functional expansion is allowed (same topic, different words).
 */
export declare function checkHighlightsVsBullets(highlights: string, bullets: string[]): DuplicateCheckResult;
/**
 * Check cross-bullet duplication.
 */
export declare function checkCrossBulletDuplication(bullets: string[]): DuplicateCheckResult;
/**
 * Check if text contains any forbidden pool terms.
 */
export declare function scanForbiddenPool(text: string, forbiddenTerms: {
    term_or_claim: string;
    reason: string;
    scope: string;
}[]): {
    found: boolean;
    matches: string[];
};
