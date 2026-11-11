/**
 * compression.ts — Per-module compression with required-info preservation
 *
 * Title:      remove lowest-priority segments, shorten Variant Spec
 * Highlights: drop low-decision-value phrases first; preserve verified non-Title features
 * Bullet:     shorten explanation, keep Decision Label + core numbers
 * Description: drop lowest-priority paragraphs
 * Search Terms: drop longest-byte words first
 */
import { Stage3Contract, BulletPoint } from '../types';
export declare function compressTitle(title: string, maxChars: number, contract: Stage3Contract): {
    compressed: string;
    log: string[];
    migrated: string[];
};
export declare function compressHighlights(highlights: string, maxChars: number, requiredIds: string[], contract: Stage3Contract): {
    compressed: string;
    log: string[];
};
export declare function compressBullet(bullet: BulletPoint, maxChars: number): {
    compressed: string;
    log: string;
};
export declare function compressDescription(html: string, maxChars: number): {
    compressed: string;
    log: string[];
};
export declare function compressSearchTerms(terms: string, maxBytes: number): {
    compressed: string;
    log: string[];
};
