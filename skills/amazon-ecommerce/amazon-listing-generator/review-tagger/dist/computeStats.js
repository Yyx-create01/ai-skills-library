"use strict";
/**
 * computeStats.ts — Deterministic stats computation from tagged reviews
 *
 * Takes TaggedReview[] → produces ReviewStats ready for Phase 2.5 Step B.
 * All 9 computation steps are deterministic — no AI, no randomness.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.computeStats = computeStats;
const types_1 = require("./types");
// ═══════════════════════════════════════════════════════════════
// Main entry
// ═══════════════════════════════════════════════════════════════
function computeStats(reviews) {
    const tagged = reviews.filter(r => r.tags && Object.keys(r.tags).length > 0);
    const untagged = reviews.length - tagged.length;
    const meta = buildMeta(reviews, tagged);
    const ratingDist = buildRatingDistribution(reviews);
    const sentimentCounts = buildSentimentCounts(tagged);
    const dimensionalStats = buildDimensionalStats(tagged);
    const topTags = buildTopTags(dimensionalStats);
    const weightedStats = buildWeightedStats(tagged, dimensionalStats);
    const buyerLang = buildBuyerLanguageCandidates(tagged, dimensionalStats);
    const risks = buildRiskSignals(tagged, dimensionalStats);
    const completeness = buildTagCompleteness(reviews, tagged);
    return {
        meta,
        rating_distribution: ratingDist,
        sentiment_counts: sentimentCounts,
        dimensional_stats: dimensionalStats,
        top_tags: topTags,
        weighted_stats: weightedStats,
        buyer_language_candidates: buyerLang,
        risk_signals: risks,
        tag_completeness: completeness,
    };
}
// ═══════════════════════════════════════════════════════════════
// Step 1: Meta
// ═══════════════════════════════════════════════════════════════
function buildMeta(allReviews, tagged) {
    const asins = new Set(allReviews.map(r => r.asin));
    const dates = allReviews
        .map(r => r.review_date)
        .filter(Boolean)
        .sort();
    return {
        total_reviews: allReviews.length,
        tagged_reviews: tagged.length,
        untagged_reviews: allReviews.length - tagged.length,
        asin_count: asins.size,
        asin_list: [...asins],
        date_range: {
            earliest: dates[0] || '',
            latest: dates[dates.length - 1] || '',
        },
        generated_at: new Date().toISOString(),
    };
}
// ═══════════════════════════════════════════════════════════════
// Step 2: Rating distribution (1-5 star counts)
// ═══════════════════════════════════════════════════════════════
function buildRatingDistribution(reviews) {
    const dist = { '1': 0, '2': 0, '3': 0, '4': 0, '5': 0 };
    for (const r of reviews) {
        const key = String(Math.round(r.rating));
        if (dist[key] !== undefined)
            dist[key]++;
    }
    return dist;
}
// ═══════════════════════════════════════════════════════════════
// Step 3: Sentiment counts
// ═══════════════════════════════════════════════════════════════
function buildSentimentCounts(tagged) {
    const counts = {};
    for (const r of tagged) {
        const s = r.tags.sentiment_overall || '未提及';
        counts[s] = (counts[s] || 0) + 1;
    }
    return counts;
}
// ═══════════════════════════════════════════════════════════════
// Step 4: Dimensional stats
// ═══════════════════════════════════════════════════════════════
function buildDimensionalStats(tagged) {
    const stats = {};
    for (const dim of types_1.TAG_DIMENSIONS) {
        const dimStats = {};
        for (const r of tagged) {
            const raw = r.tags[dim.key];
            const val = dim.type === 'number' ? String(raw) : (raw || '未提及');
            dimStats[val] = (dimStats[val] || 0) + 1;
        }
        stats[dim.key] = dimStats;
    }
    return stats;
}
// ═══════════════════════════════════════════════════════════════
// Step 5: Top tags (flattened dimension:value, top 30)
// ═══════════════════════════════════════════════════════════════
function buildTopTags(dimensionalStats) {
    const flat = [];
    for (const dim of Object.keys(dimensionalStats)) {
        for (const val of Object.keys(dimensionalStats[dim])) {
            const count = dimensionalStats[dim][val];
            flat.push({ key: `${dim}:${val}`, count });
        }
    }
    flat.sort((a, b) => b.count - a.count);
    const top30 = {};
    for (const item of flat.slice(0, 30)) {
        top30[item.key] = item.count;
    }
    return top30;
}
// ═══════════════════════════════════════════════════════════════
// Step 6: Weighted stats (time-weighted, ASIN coverage, confidence)
// ═══════════════════════════════════════════════════════════════
function buildWeightedStats(tagged, dimensionalStats) {
    const results = [];
    const asinSet = new Set(tagged.map(r => r.asin));
    const totalAsins = asinSet.size;
    for (const dim of Object.keys(dimensionalStats)) {
        for (const val of Object.keys(dimensionalStats[dim])) {
            const rawCount = dimensionalStats[dim][val];
            if (rawCount < 3)
                continue; // skip noise
            // Gather reviews with this tag value
            const matches = tagged.filter(r => {
                const raw = r.tags[dim];
                return (raw || '未提及') === val;
            });
            // Weighted count
            const weightedCount = round2(matches.reduce((sum, r) => sum + r._meta.combined_weight, 0));
            // ASIN coverage
            const asinMatches = new Set(matches.map(r => r.asin));
            const asinCov = `${asinMatches.size}/${totalAsins}`;
            // Time bucket counts
            const recent12 = matches.filter(r => r._meta.time_bucket === 'recent_12m').length;
            const mid1324 = matches.filter(r => r._meta.time_bucket === 'mid_13_24m').length;
            const older24 = matches.filter(r => r._meta.time_bucket === 'older_24m_plus').length;
            // Rating distribution (among matching reviews)
            const ratingDist = {};
            for (const m of matches) {
                const k = String(Math.round(m.rating));
                ratingDist[k] = (ratingDist[k] || 0) + 1;
            }
            const ratingStr = Object.entries(ratingDist)
                .map(([k, v]) => `${k}星:${v}`)
                .join(', ');
            // Confidence
            const confidence = computeConfidence(asinMatches.size, totalAsins, recent12, weightedCount, rawCount);
            results.push({
                dimension: dim,
                value: val,
                raw_count: rawCount,
                weighted_count: weightedCount,
                asin_coverage: asinCov,
                rating_distribution: ratingStr,
                recent_12m_count: recent12,
                mid_13_24m_count: mid1324,
                older_24m_count: older24,
                confidence,
            });
        }
    }
    return results;
}
function computeConfidence(asinMatches, totalAsins, recent12, weightedCount, rawCount) {
    const asinRatio = totalAsins > 0 ? asinMatches / totalAsins : 0;
    const singleAsinDominant = asinMatches === 1 && totalAsins > 1;
    // product_specific: single ASIN >= 50% of occurrences
    if (singleAsinDominant && asinRatio <= 0.5) {
        return 'product_specific';
    }
    // high: ASIN coverage >= 30%, not single-ASIN-dominant, recent sample sufficient
    if (asinRatio >= 0.3 && !singleAsinDominant && recent12 >= 3) {
        return 'high';
    }
    // medium: cross-ASIN but low recent samples, or signal weakened
    if (asinRatio >= 0.2 || weightedCount >= 5) {
        return 'medium';
    }
    // low: mostly old data or very low weighted count
    return 'low';
}
// ═══════════════════════════════════════════════════════════════
// Step 7: Buyer language candidates
// ═══════════════════════════════════════════════════════════════
function buildBuyerLanguageCandidates(tagged, dimensionalStats) {
    const candidates = [];
    for (const dim of types_1.TEXT_DIMENSIONS) {
        const dimStats = dimensionalStats[dim];
        if (!dimStats)
            continue;
        for (const val of Object.keys(dimStats)) {
            const count = dimStats[val];
            if (count < 3)
                continue;
            if (val === '未提及' || val === '无' || val === '不明')
                continue;
            const safeExpr = sanitizeForListing(val);
            const allowedMods = moduleMapping(dim);
            const matches = tagged.filter(r => r.tags[dim] === val);
            const highConfMatches = matches.filter(r => r._meta.combined_weight >= 1.0);
            const confidence = highConfMatches.length >= 3 ? 'high' : 'medium';
            candidates.push({
                dimension: dim,
                value: val,
                count,
                safe_expression: safeExpr,
                allowed_modules: allowedMods,
                confidence,
            });
        }
    }
    // Sort by count desc
    candidates.sort((a, b) => b.count - a.count);
    return candidates.slice(0, 50);
}
function sanitizeForListing(text) {
    // Keep it safe: lowercase, no special chars, max 80 chars
    let cleaned = text
        .replace(/[<>"']/g, '')
        .replace(/\s+/g, ' ')
        .trim();
    if (cleaned.length > 80)
        cleaned = cleaned.substring(0, 77) + '...';
    return cleaned;
}
function moduleMapping(dimension) {
    switch (dimension) {
        case 'function_specific':
            return ['bullet_1', 'bullet_2', 'bullet_3', 'item_highlights', 'product_description'];
        case 'scenario_usage':
            return ['bullet_3', 'bullet_4', 'image_6', 'aplus_module_2', 'product_description'];
        case 'competitor_comparison':
            return ['backend_search_terms']; // competitor brand names → backend only (as forbidden cross-check)
        default:
            return ['product_description'];
    }
}
// ═══════════════════════════════════════════════════════════════
// Step 8: Risk signals
// ═══════════════════════════════════════════════════════════════
function buildRiskSignals(tagged, dimensionalStats) {
    const risks = [];
    // Quality risks: high negative count + negative sentiment
    const qualityDims = ['quality_material', 'quality_workmanship', 'quality_durability'];
    const negativeVals = ['差', '粗糙', '易坏'];
    for (const dim of qualityDims) {
        for (const val of negativeVals) {
            const count = dimensionalStats[dim]?.[val] || 0;
            if (count < 10)
                continue;
            const matches = tagged.filter(r => r.tags[dim] === val);
            const weightedCount = round2(matches.reduce((sum, r) => sum + r._meta.combined_weight, 0));
            const negSentimentCount = matches.filter(r => r._meta.sentiment === 'negative').length;
            let severity = 'low';
            if (negSentimentCount >= count * 0.5)
                severity = 'high';
            else if (negSentimentCount >= count * 0.3)
                severity = 'medium';
            if (count >= 10) {
                risks.push({
                    dimension: dim,
                    value: val,
                    count,
                    weighted_count: weightedCount,
                    severity,
                    description: `${count} reviews report ${dim.replace('quality_', '')} issues (${val}), ${negSentimentCount} with negative sentiment`,
                    affected_dimension: dim,
                });
            }
        }
    }
    // Function satisfaction risk
    const belowExpect = dimensionalStats['function_satisfaction']?.['低于预期'] || 0;
    if (belowExpect >= 10) {
        const matches = tagged.filter(r => r.tags.function_satisfaction === '低于预期');
        const weightedCount = round2(matches.reduce((sum, r) => sum + r._meta.combined_weight, 0));
        risks.push({
            dimension: 'function_satisfaction',
            value: '低于预期',
            count: belowExpect,
            weighted_count: weightedCount,
            severity: belowExpect >= 30 ? 'high' : 'medium',
            description: `${belowExpect} reviews rate function below expectations — potential listing misalignment`,
            affected_dimension: 'function_satisfaction',
        });
    }
    // Repurchase risk
    const wontRepurchase = dimensionalStats['repurchase_intent']?.['不会'] || 0;
    if (wontRepurchase >= 10) {
        risks.push({
            dimension: 'repurchase_intent',
            value: '不会',
            count: wontRepurchase,
            weighted_count: 0,
            severity: wontRepurchase >= 30 ? 'high' : 'medium',
            description: `${wontRepurchase} reviewers say they will NOT repurchase — strong negative loyalty signal`,
            affected_dimension: 'repurchase_intent',
        });
    }
    return risks;
}
// ═══════════════════════════════════════════════════════════════
// Step 9: Tag completeness
// ═══════════════════════════════════════════════════════════════
function buildTagCompleteness(allReviews, tagged) {
    const completeness = {};
    const total = allReviews.length;
    for (const dim of types_1.TAG_DIMENSIONS) {
        let missing = 0;
        for (const r of tagged) {
            const raw = r.tags[dim.key];
            if (!raw || raw === '未提及' || raw === '不明' || raw === '无' || raw === '') {
                missing++;
            }
        }
        // Untagged reviews count as fully missing
        const effectiveMissing = missing + (allReviews.length - tagged.length);
        completeness[dim.key] = {
            total,
            missing: effectiveMissing,
            fill_rate: total > 0 ? round2(((total - effectiveMissing) / total) * 100) : 0,
        };
    }
    return completeness;
}
// ═══════════════════════════════════════════════════════════════
// Helpers
// ═══════════════════════════════════════════════════════════════
function round2(n) {
    return Math.round(n * 100) / 100;
}
//# sourceMappingURL=computeStats.js.map
