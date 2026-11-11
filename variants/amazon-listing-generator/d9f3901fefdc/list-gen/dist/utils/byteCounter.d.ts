/**
 * byteCounter.ts — Byte-precise counting for Backend Search Terms
 *
 * Amazon counts bytes, not characters. ASCII = 1 byte, multi-byte UTF-8 chars vary.
 */
export declare function byteCount(str: string): number;
/**
 * Optimize a space-separated keyword list to fit within maxBytes.
 * Priority: remove longest-byte terms first, keep short high-frequency terms.
 */
export declare function fitToByteLimit(keywords: string[], maxBytes: number, highPriority?: Set<string>): {
    terms: string[];
    bytes: number;
    dropped: string[];
};
/**
 * Validate search terms: lowercase, no commas, no brand names, no ASINs.
 */
export declare function validateSearchTermsFormat(termsStr: string): {
    valid: boolean;
    issues: string[];
};
