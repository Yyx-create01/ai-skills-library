#!/usr/bin/env node
"use strict";
/**
 * Review Normalizer — CLI
 *
 * Usage:
 *   npx ts-node index.ts --input <path> [--output <dir>]
 *
 * Input:  CSV or XLSX from third-party Amazon review scraper
 * Output: normalized_reviews.json + import_report.json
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
const normalize_1 = require("./normalize");
function main() {
    console.log('═══════════════════════════════════════════');
    console.log('  Review Normalizer v1.0.0');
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
        console.error('Usage: npx ts-node index.ts --input reviews.xlsx [--output ../data/]');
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
    // ── Normalize ──
    const { reviews, report } = (0, normalize_1.normalizeReviews)({ inputPath });
    // ── Print report ──
    console.log('───────────────────────────────────────────');
    console.log('  Import Report');
    console.log('───────────────────────────────────────────');
    console.log(`  Status:               ${report.status}`);
    console.log(`  Total rows:           ${report.total_rows}`);
    console.log(`  Valid reviews:        ${report.valid_reviews}`);
    console.log(`  Invalid reviews:      ${report.invalid_reviews}`);
    console.log(`  Unique ASINs:         ${report.asin_count}`);
    console.log(`  ASIN list:            ${report.asin_list.join(', ')}`);
    console.log('');
    console.log('  Rating distribution:');
    console.log(`    Positive (4-5★):    ${report.rating_distribution.positive_4_5}`);
    console.log(`    Neutral  (3★):      ${report.rating_distribution.neutral_3}`);
    console.log(`    Negative (1-2★):    ${report.rating_distribution.negative_1_2}`);
    console.log(`    Verified purchases: ${report.verified_purchase_count}`);
    console.log(`    Vine reviews:       ${report.vine_count}`);
    console.log('');
    console.log('  Time buckets:');
    console.log(`    Recent (0-12m):     ${report.recent_12m_count}`);
    console.log(`    Mid    (13-24m):    ${report.mid_13_24m_count}`);
    console.log(`    Older  (24m+):      ${report.older_24m_count}`);
    if (report.warnings.length > 0) {
        console.log('\n  Warnings:');
        for (const w of report.warnings) {
            console.log(`    ⚠ ${w}`);
        }
    }
    if (report.invalid_details.length > 0) {
        console.log(`\n  Invalid rows (first 10 of ${report.invalid_details.length}):`);
        for (const d of report.invalid_details.slice(0, 10)) {
            console.log(`    Row ${d.row}: ${d.reason} — "${d.data}"`);
        }
    }
    // ── Write output ──
    if (!fs.existsSync(outputDir))
        fs.mkdirSync(outputDir, { recursive: true });
    const baseName = path.basename(inputPath, path.extname(inputPath));
    // Full reviews (with source tracking for dedup)
    const fullPath = path.join(outputDir, `${baseName}_normalized.json`);
    fs.writeFileSync(fullPath, JSON.stringify(reviews, null, 2), 'utf-8');
    console.log(`\nFull reviews:    ${fullPath} (${(fs.statSync(fullPath).size / 1024).toFixed(1)} KB)`);
    // Buyer mindset version (stripped of PII)
    const buyerPath = path.join(outputDir, `${baseName}_buyer_mindset.json`);
    const stripped = (0, normalize_1.sanitizeBuyerMindsetForOutput)(reviews);
    fs.writeFileSync(buyerPath, JSON.stringify(stripped, null, 2), 'utf-8');
    console.log(`Buyer mindset:   ${buyerPath} (${(fs.statSync(buyerPath).size / 1024).toFixed(1)} KB)`);
    // Import report
    const reportPath = path.join(outputDir, `${baseName}_import_report.json`);
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2), 'utf-8');
    console.log(`Import report:   ${reportPath}`);
    console.log('\n═══════════════════════════════════════════');
    console.log(`  ${report.status === 'success' ? '✅ Normalization complete.' : report.status === 'partial' ? '⚠️ Partial — check invalid_details.' : '❌ Failed.'}`);
    console.log('═══════════════════════════════════════════\n');
    process.exit(report.status === 'failed' ? 1 : 0);
}
main();
//# sourceMappingURL=index.js.map
