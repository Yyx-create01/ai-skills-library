#!/usr/bin/env node
"use strict";
/**
 * Review Tagger — CLI Entry Point
 *
 * Reads AI-tagged reviews JSON → validates → computes deterministic stats
 * → outputs ReviewStats for Phase 2.5 Step B consumption.
 *
 * Usage:
 *   npx ts-node index.ts --input <tagged_reviews.json> [--output <dir>]
 *
 * Input:  JSON file containing TaggedReview[]
 * Output: *_review_stats.json + *_tag_validation.json
 */
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const computeStats_1 = require("./computeStats");
const validateTags_1 = require("./validateTags");
function main() {
    console.log('═══════════════════════════════════════════');
    console.log('  Review Tagger — Stats Computer v1.0.0');
    console.log('  Phase 2.5: Deterministic Review Statistics');
    console.log('═══════════════════════════════════════════\n');
    const args = process.argv.slice(2);
    let inputPath = '';
    let outputDir = '';
    for (let i = 0; i < args.length; i++) {
        if (args[i] === '--input' || args[i] === '-i')
            inputPath = args[++i] || '';
        if (args[i] === '--output' || args[i] === '-o')
            outputDir = args[++i] || '';
    }
    if (!inputPath) {
        console.error('ERROR: --input <file> is required');
        console.error('Usage: npx ts-node index.ts --input <tagged_reviews.json> [--output <dir>]');
        process.exit(1);
    }
    if (!outputDir)
        outputDir = path.dirname(inputPath);
    if (!fs.existsSync(inputPath)) {
        console.error(`ERROR: File not found: ${inputPath}`);
        process.exit(1);
    }
    console.log(`Input:  ${inputPath}`);
    console.log(`Output: ${outputDir}\n`);
    // ── Load tagged reviews ──
    let reviews;
    try {
        reviews = JSON.parse(fs.readFileSync(inputPath, 'utf-8'));
        if (!Array.isArray(reviews)) {
            throw new Error('Input must be a JSON array of TaggedReview objects');
        }
    }
    catch (err) {
        console.error('ERROR loading input:', err.message);
        process.exit(1);
    }
    console.log(`Loaded ${reviews.length} reviews\n`);
    // ── Validate ──
    console.log('Validating tags...');
    const validation = (0, validateTags_1.validateTags)(reviews);
    console.log('───────────────────────────────────────────');
    console.log('  Tag Validation Report');
    console.log('───────────────────────────────────────────');
    console.log(`  Valid:         ${validation.valid ? '✅ YES' : '❌ NO'}`);
    console.log(`  Total reviews: ${validation.total_reviews}`);
    console.log(`  Valid reviews: ${validation.valid_reviews}`);
    console.log(`  Invalid:       ${validation.invalid_reviews}`);
    console.log(`  Warnings:      ${validation.warnings.length}`);
    if (validation.errors.length > 0) {
        console.log(`\n  Validation errors (first 10 of ${validation.errors.length}):`);
        for (const e of validation.errors.slice(0, 10)) {
            console.log(`    Row ${e.review_index}: [${e.field}] ${e.issue}`);
        }
    }
    if (validation.warnings.length > 0) {
        console.log(`\n  Warnings:`);
        for (const w of validation.warnings) {
            console.log(`    ⚠ ${w}`);
        }
    }
    console.log('\n  Dimension completeness:');
    const dims = Object.keys(validation.dimension_completeness);
    for (const dim of dims) {
        const c = validation.dimension_completeness[dim];
        const bar = c.fill_rate >= 50 ? '✅' : c.fill_rate >= 20 ? '⚠️' : '❌';
        console.log(`    ${bar} ${dim}: ${c.fill_rate}% (${c.total - c.missing}/${c.total})`);
    }
    // ── Compute stats ──
    console.log('\n───────────────────────────────────────────');
    console.log('  Computing Statistics');
    console.log('───────────────────────────────────────────');
    const stats = (0, computeStats_1.computeStats)(reviews);
    console.log(`  Rating distribution:        ${JSON.stringify(stats.rating_distribution)}`);
    console.log(`  Sentiment counts:           ${JSON.stringify(stats.sentiment_counts)}`);
    console.log(`  Dimensional stats entries:  ${Object.keys(stats.dimensional_stats).length} dimensions`);
    console.log(`  Top tags:                   ${Object.keys(stats.top_tags).length} entries`);
    console.log(`  Weighted stats:             ${stats.weighted_stats.length} entries`);
    console.log(`  Buyer language candidates:  ${stats.buyer_language_candidates.length} entries`);
    console.log(`  Risk signals:               ${stats.risk_signals.length} entries\n`);
    if (stats.risk_signals.length > 0) {
        console.log('  Risk signals:');
        for (const r of stats.risk_signals) {
            const sev = r.severity === 'high' ? '🔴' : r.severity === 'medium' ? '🟡' : '🟢';
            console.log(`    ${sev} [${r.severity}] ${r.dimension}:${r.value} — ${r.description}`);
        }
        console.log();
    }
    // ── Write output ──
    if (!fs.existsSync(outputDir))
        fs.mkdirSync(outputDir, { recursive: true });
    const baseName = path.basename(inputPath, path.extname(inputPath));
    // Strip suffixes to get a clean base
    const cleanBase = baseName
        .replace(/_tagged_reviews$/, '')
        .replace(/_tagged$/, '')
        .replace(/_buyer_mindset$/, '')
        .replace(/_normalized$/, '');
    // Write review_stats.json
    const statsPath = path.join(outputDir, `${cleanBase}_review_stats.json`);
    fs.writeFileSync(statsPath, JSON.stringify(stats, null, 2), 'utf-8');
    console.log(`Stats output:    ${statsPath} (${(fs.statSync(statsPath).size / 1024).toFixed(1)} KB)`);
    // Write tag_validation.json
    const valPath = path.join(outputDir, `${cleanBase}_tag_validation.json`);
    fs.writeFileSync(valPath, JSON.stringify(validation, null, 2), 'utf-8');
    console.log(`Validation:      ${valPath} (${(fs.statSync(valPath).size / 1024).toFixed(1)} KB)`);
    console.log('\n═══════════════════════════════════════════');
    console.log(`  ${validation.valid ? '✅ Stats computed successfully.' : '⚠️ Stats computed with validation warnings.'}`);
    console.log('  Ready for Phase 2.5 Step B: Signal Extraction.');
    console.log('═══════════════════════════════════════════\n');
    process.exit(validation.valid ? 0 : 0); // warnings don't block
}
main();
//# sourceMappingURL=index.js.map
