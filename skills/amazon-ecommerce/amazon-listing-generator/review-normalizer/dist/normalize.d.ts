/**
 * normalize.ts — Review Normalizer
 *
 * Reads raw review data (xlsx/csv from third-party scraper),
 * validates, classifies, weights, and outputs standardized reviews.
 *
 * Fields NOT for buyer mindset (dedup/tracking only):
 *   source.customer_id, source.reviewer_name
 */
import { NormalizedReview, ImportReport, NormalizerConfig } from './types';
export declare function normalizeReviews(config: NormalizerConfig): {
    reviews: NormalizedReview[];
    report: ImportReport;
};
/** Remove source tracking fields (customer_id, reviewer_name) for buyer mindset consumption */
/** Deep-clean: remove PII and raw source fields, preserve analysis metadata */
export declare function stripRawSourceFields(obj: any): any;
/** Output-ready: strip only source tracking fields, keep _meta + weights */
export declare function sanitizeBuyerMindsetForOutput(reviews: NormalizedReview[]): Omit<NormalizedReview, 'source'>[];
/** @deprecated — use sanitizeBuyerMindsetForOutput */
export declare function stripSourceForBuyerMindset(reviews: NormalizedReview[]): Omit<NormalizedReview, 'source'>[];
