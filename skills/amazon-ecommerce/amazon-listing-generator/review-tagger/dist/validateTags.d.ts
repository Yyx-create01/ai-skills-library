/**
 * validateTags.ts — Tag validation and completeness check
 *
 * Validates that tagged reviews conform to the ListingTagSchema.
 * Checks enum values, required keys, info_score bounds,
 * and flags dimensions with unexpectedly high missing rates.
 */
import { TaggedReview, TagValidationReport } from './types';
export declare function validateTags(reviews: TaggedReview[]): TagValidationReport;
