"use strict";
/**
 * validateTags.ts — Tag validation and completeness check
 *
 * Validates that tagged reviews conform to the ListingTagSchema.
 * Checks enum values, required keys, info_score bounds,
 * and flags dimensions with unexpectedly high missing rates.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.validateTags = validateTags;
const types_1 = require("./types");
const REQUIRED_TAG_KEYS = types_1.TAG_DIMENSIONS.map(d => d.key);
const ENUM_VALID_VALUES = {};
for (const dim of types_1.TAG_DIMENSIONS) {
    if (dim.type === 'enum') {
        ENUM_VALID_VALUES[dim.key] = new Set(dim.values);
    }
}
function validateTags(reviews) {
    const errors = [];
    const warnings = [];
    if (!reviews || reviews.length === 0) {
        return {
            valid: false,
            total_reviews: 0,
            valid_reviews: 0,
            invalid_reviews: 0,
            errors: [{ review_index: -1, asin: 'N/A', field: 'root', issue: 'No reviews provided' }],
            warnings: [],
            dimension_completeness: {},
        };
    }
    let validCount = 0;
    let invalidCount = 0;
    for (let i = 0; i < reviews.length; i++) {
        const r = reviews[i];
        const reviewErrors = validateOneReview(r, i);
        if (reviewErrors.length > 0) {
            invalidCount++;
            errors.push(...reviewErrors);
        }
        else {
            validCount++;
        }
    }
    // Dimension completeness
    const dimCompleteness = computeDimensionCompleteness(reviews);
    // Warnings for very low fill rates
    for (const dim of Object.keys(dimCompleteness)) {
        const fill = dimCompleteness[dim].fill_rate;
        // Quality/function dimensions should have reasonable fill rates
        const highSignalDims = ['quality_material', 'quality_workmanship', 'quality_durability',
            'function_satisfaction', 'experience_ease', 'experience_price', 'sentiment_overall'];
        if (highSignalDims.includes(dim) && fill < 20) {
            warnings.push(`Dimension "${dim}" has very low fill rate (${fill}%) — ` +
                `this may indicate incomplete tagging. Expected >= 20% for high-signal dimensions.`);
        }
    }
    return {
        valid: invalidCount === 0,
        total_reviews: reviews.length,
        valid_reviews: validCount,
        invalid_reviews: invalidCount,
        errors,
        warnings,
        dimension_completeness: dimCompleteness,
    };
}
function validateOneReview(r, idx) {
    const errs = [];
    const asin = r.asin || 'unknown';
    // Must have tags
    if (!r.tags || typeof r.tags !== 'object') {
        errs.push({ review_index: idx, asin, field: 'tags', issue: 'Missing tags object' });
        return errs;
    }
    // All required keys present
    for (const key of REQUIRED_TAG_KEYS) {
        if (!(key in r.tags)) {
            errs.push({ review_index: idx, asin, field: `tags.${key}`, issue: `Missing required tag key: ${key}` });
        }
    }
    // Enum values valid
    for (const key of types_1.ENUM_DIMENSIONS) {
        const val = r.tags[key];
        if (val !== undefined && val !== null && val !== '') {
            const validSet = ENUM_VALID_VALUES[key];
            if (validSet && !validSet.has(val)) {
                errs.push({
                    review_index: idx, asin, field: `tags.${key}`,
                    issue: `Invalid enum value: "${val}"`, value: val,
                });
            }
        }
    }
    // info_value_score in 1-20
    const score = r.tags.info_value_score;
    if (score !== undefined && score !== null) {
        if (typeof score !== 'number' || score < 1 || score > 20) {
            errs.push({
                review_index: idx, asin, field: 'tags.info_value_score',
                issue: `info_value_score must be 1-20, got: ${score}`, value: String(score),
            });
        }
    }
    // sentiment_overall should be populated for tagged reviews
    if (!r.tags.sentiment_overall) {
        errs.push({
            review_index: idx, asin, field: 'tags.sentiment_overall',
            issue: 'sentiment_overall is required for tagged reviews',
        });
    }
    return errs;
}
function computeDimensionCompleteness(reviews) {
    const comp = {};
    const total = reviews.length;
    for (const dim of types_1.TAG_DIMENSIONS) {
        let missing = 0;
        for (const r of reviews) {
            if (!r.tags) {
                missing++;
                continue;
            }
            const raw = r.tags[dim.key];
            if (raw === undefined || raw === null || raw === '' || raw === '未提及' || raw === '不明') {
                missing++;
            }
        }
        comp[dim.key] = {
            total,
            missing,
            fill_rate: total > 0 ? Math.round(((total - missing) / total) * 10000) / 100 : 0,
        };
    }
    return comp;
}
//# sourceMappingURL=validateTags.js.map
