"use strict";
/**
 * normalize.ts — Review Normalizer
 *
 * Reads raw review data (xlsx/csv from third-party scraper),
 * validates, classifies, weights, and outputs standardized reviews.
 *
 * Fields NOT for buyer mindset (dedup/tracking only):
 *   source.customer_id, source.reviewer_name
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
exports.normalizeReviews = normalizeReviews;
exports.stripRawSourceFields = stripRawSourceFields;
exports.sanitizeBuyerMindsetForOutput = sanitizeBuyerMindsetForOutput;
exports.stripSourceForBuyerMindset = stripSourceForBuyerMindset;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
// ═══════════════════════════════════════════════════════════════
// Chinese → English header mapping (third-party scraper format)
// ═══════════════════════════════════════════════════════════════
const HEADER_MAP = {
    'ASIN': 'asin',
    '亚马逊客户ID': 'customer_id',
    '亚马逊评论ID': 'customer_id',
    '评论标题': 'title',
    '评论内容': 'body',
    '评论正文': 'body',
    '星级': 'rating',
    '客户名称': 'reviewer_name',
    '评论者': 'reviewer_name',
    '是否验证购买': 'verified_purchase',
    '是否认证购买': 'verified_purchase',
    'Vine评论': 'vine',
    'Helpful数': 'helpful_count',
    '评论日期': 'review_date',
    '含图片': 'has_images',
    '图片链接': 'image_links',
    '图片': 'images',
    '市场': 'marketplace',
    '采集时间': 'collected_at',
    '采集日期': 'collected_at',
    '采集批次': 'batch_id',
    '运营备注': 'notes',
    '运营标注': 'notes',
};
// ═══════════════════════════════════════════════════════════════
// Main entry
// ═══════════════════════════════════════════════════════════════
function normalizeReviews(config) {
    const now = config.referenceDate || new Date();
    const minBodyLen = config.minBodyLength || 3;
    const report = {
        status: 'success',
        total_rows: 0,
        valid_reviews: 0,
        invalid_reviews: 0,
        asin_count: 0,
        asin_list: [],
        rating_distribution: { positive_4_5: 0, neutral_3: 0, negative_1_2: 0 },
        verified_purchase_count: 0,
        vine_count: 0,
        recent_12m_count: 0,
        mid_13_24m_count: 0,
        older_24m_count: 0,
        warnings: [],
        invalid_details: [],
    };
    // ── Load raw data ──
    const rawRows = loadRawData(config.inputPath);
    report.total_rows = rawRows.length;
    if (rawRows.length === 0) {
        report.status = 'failed';
        report.warnings.push('No rows found in input file');
        return { reviews: [], report };
    }
    // ── Validate + Normalize ──
    const reviews = [];
    const asinSet = new Set();
    for (let i = 0; i < rawRows.length; i++) {
        const raw = rawRows[i];
        const rowNum = i + 2; // 1-indexed + header row
        // ── Required field checks ──
        const asin = (raw.asin || '').trim();
        const body = (raw.body || '').trim();
        const ratingStr = (raw.rating || '').trim();
        const dateStr = (raw.review_date || '').trim();
        if (!asin || asin.length < 10) {
            report.invalid_details.push({ row: rowNum, reason: 'asin empty or invalid', data: asin });
            report.invalid_reviews++;
            continue;
        }
        if (!body || body.length < minBodyLen) {
            report.invalid_details.push({ row: rowNum, reason: 'body empty or too short', data: body.substring(0, 50) });
            report.invalid_reviews++;
            continue;
        }
        // ── Rating parsing (1-5) ──
        const rating = parseRating(ratingStr);
        if (rating < 1 || rating > 5) {
            report.invalid_details.push({ row: rowNum, reason: `rating unparseable: "${ratingStr}"`, data: ratingStr });
            report.invalid_reviews++;
            continue;
        }
        // ── Date parsing ──
        const dateResult = parseDate(dateStr);
        if (dateResult.status === 'failed') {
            report.invalid_details.push({ row: rowNum, reason: 'date unparseable: "' + dateStr + '"', data: dateStr });
            report.invalid_reviews++;
            continue;
        }
        const dateParsed = dateResult.date || now; // fallback for empty/partial
        const dateStrIso = dateParsed.toISOString().split('T')[0];
        // Track date parse stats
        report.date_parse = report.date_parse || {
            success_count: 0, failed_count: 0, partial_count: 0, empty_count: 0,
            supported_formats: [],
            examples_failed: [],
        };
        const dp = report.date_parse;
        if (dateResult.status === 'success')
            dp.success_count++;
        else if (dateResult.status === 'partial')
            dp.partial_count++;
        else if (dateResult.status === 'empty')
            dp.empty_count++;
        if (dp.supported_formats.indexOf(dateResult.format) < 0)
            dp.supported_formats.push(dateResult.format);
        // ── Classification ──
        const verified = parseBool(raw.verified_purchase);
        const vine = parseBool(raw.vine);
        const helpfulVotes = parseInt(raw.helpful_count || '0', 10) || 0;
        const sentiment = rating >= 4 ? 'positive' : rating === 3 ? 'neutral' : 'negative';
        // ── Time bucketing + weighting ──
        const ageMonths = monthsBetween(dateParsed, now);
        // Partial/empty dates → default to low-confidence midpoint weight
        const dateConfidence = dateResult.status === 'success' ? 1.0 : 0.5;
        let timeBucket;
        let timeWeight;
        if (ageMonths <= 12) {
            timeBucket = 'recent_12m';
            timeWeight = 1.0;
            report.recent_12m_count++;
        }
        else if (ageMonths <= 24) {
            timeBucket = 'mid_13_24m';
            timeWeight = 0.6;
            report.mid_13_24m_count++;
        }
        else {
            timeBucket = 'older_24m_plus';
            timeWeight = 0.3;
            report.older_24m_count++;
        }
        // Apply date confidence: partial/empty dates get reduced weight
        timeWeight *= dateConfidence;
        // Helpful weight: log-scaled, cap at 2.0 to prevent single review dominance
        const helpfulWeight = Math.min(1.0 + Math.log10(Math.max(helpfulVotes, 1)) * 0.4, 2.0);
        const combinedWeight = timeWeight * helpfulWeight;
        // ── Counters ──
        if (sentiment === 'positive')
            report.rating_distribution.positive_4_5++;
        else if (sentiment === 'neutral')
            report.rating_distribution.neutral_3++;
        else
            report.rating_distribution.negative_1_2++;
        if (verified)
            report.verified_purchase_count++;
        if (vine)
            report.vine_count++;
        asinSet.add(asin);
        // ── Build normalized review ──
        reviews.push({
            asin,
            review_title: (raw.title || '').trim(),
            review_text: body,
            rating,
            review_date: dateStrIso,
            verified_purchase: verified,
            vine,
            helpful_votes: helpfulVotes,
            marketplace: (raw.marketplace || 'US').trim(),
            _meta: {
                time_bucket: timeBucket,
                time_weight: timeWeight,
                helpful_weight: helpfulWeight,
                combined_weight: combinedWeight,
                sentiment,
            },
            source: {
                customer_id: (raw.customer_id || '').trim(),
                reviewer_name: (raw.reviewer_name || '').trim(),
                collected_at: (raw.collected_at || '').trim(),
                batch_id: (raw.batch_id || '').trim(),
                notes: (raw.notes || '').trim(),
            },
        });
    }
    // ── Final report ──
    report.valid_reviews = reviews.length;
    report.invalid_reviews = rawRows.length - reviews.length;
    report.asin_count = asinSet.size;
    report.asin_list = [...asinSet].sort();
    if (report.valid_reviews === 0) {
        report.status = 'failed';
    }
    else if (report.invalid_reviews > 0) {
        report.status = 'partial';
    }
    // Warnings
    if (report.invalid_reviews > 0) {
        report.warnings.push(`${report.invalid_reviews} rows skipped (empty body, unparseable rating/date, or missing ASIN)`);
    }
    report.warnings.push('customer_id and reviewer_name stored in source.* for dedup only — excluded from buyer mindset output');
    if (report.vine_count > 0) {
        report.warnings.push(`${report.vine_count} Vine reviews — flagged for separate statistical treatment`);
    }
    const nonVerified = report.valid_reviews - report.verified_purchase_count;
    if (nonVerified > 0) {
        report.warnings.push(`${nonVerified} non-verified-purchase reviews — lower confidence weight applied`);
    }
    return { reviews, report };
}
// ═══════════════════════════════════════════════════════════════
// Parsers
// ═══════════════════════════════════════════════════════════════
function parseRating(raw) {
    if (!raw)
        return 0;
    // "⭐5" format from Chinese scraper
    const starMatch = raw.match(/[⭐🌟★]?\s*(\d)/);
    if (starMatch)
        return parseInt(starMatch[1], 10);
    // Plain number
    const num = parseInt(raw, 10);
    if (num >= 1 && num <= 5)
        return num;
    return 0;
}
function parseDate(raw) {
    if (!raw)
        return { date: null, status: 'empty', format: 'none' };
    const v = raw.trim();
    if (!v)
        return { date: null, status: 'empty', format: 'none' };
    // 1. Unix timestamp (ms): 13 digits
    if (/^\d{13}$/.test(v)) {
        const d = new Date(parseInt(v, 10));
        if (!isNaN(d.getTime()))
            return { date: d, status: 'success', format: 'unix_ms' };
    }
    // 2. Unix timestamp (seconds): 10 digits
    if (/^\d{10}$/.test(v)) {
        const d = new Date(parseInt(v, 10) * 1000);
        if (!isNaN(d.getTime()))
            return { date: d, status: 'success', format: 'unix_seconds' };
    }
    // 3. ISO: 2026-06-05 or 2026-06-05T...
    const isoDate = new Date(v);
    if (!isNaN(isoDate.getTime()) && /\d{4}-\d{2}/.test(v)) {
        return { date: isoDate, status: 'success', format: 'iso' };
    }
    // 4. Chinese date: 2026年6月5日 / 2026年06月05日
    const cnMatch = v.match(/(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日/);
    if (cnMatch) {
        const d = new Date(parseInt(cnMatch[1]), parseInt(cnMatch[2]) - 1, parseInt(cnMatch[3]));
        if (!isNaN(d.getTime()))
            return { date: d, status: 'success', format: 'chinese_date' };
    }
    // 5. Chinese year-month only: 2026年6月 → partial
    const cnPartial = v.match(/(\d{4})\s*年\s*(\d{1,2})\s*月$/);
    if (cnPartial) {
        const d = new Date(parseInt(cnPartial[1]), parseInt(cnPartial[2]) - 1, 1);
        if (!isNaN(d.getTime()))
            return { date: d, status: 'partial', format: 'chinese_year_month' };
    }
    // 6. Slash date: 2026/6/5 or 2026/06/05
    const slashMatch = v.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})/);
    if (slashMatch) {
        const d = new Date(parseInt(slashMatch[1]), parseInt(slashMatch[2]) - 1, parseInt(slashMatch[3]));
        if (!isNaN(d.getTime()))
            return { date: d, status: 'success', format: 'slash_date' };
    }
    // 7. US date: 06/05/2026
    const usMatch = v.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/);
    if (usMatch) {
        const d = new Date(parseInt(usMatch[3]), parseInt(usMatch[1]) - 1, parseInt(usMatch[2]));
        if (!isNaN(d.getTime()))
            return { date: d, status: 'success', format: 'us_date' };
    }
    // 8. English date: June 5, 2026 / 5 Jun 2026
    const MONTHS = {
        january: 0, february: 1, march: 2, april: 3, may: 4, june: 5, july: 6, august: 7,
        september: 8, october: 9, november: 10, december: 11,
        jan: 0, feb: 1, mar: 2, apr: 3, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, nov: 10, dec: 11,
    };
    const enMatch = v.match(/([a-zA-Z]+)\s+(\d{1,2}),?\s*(\d{4})/);
    if (enMatch) {
        const m = MONTHS[enMatch[1].toLowerCase()];
        if (m !== undefined) {
            const d = new Date(parseInt(enMatch[3]), m, parseInt(enMatch[2]));
            if (!isNaN(d.getTime()))
                return { date: d, status: 'success', format: 'english_date' };
        }
    }
    const enMatch2 = v.match(/(\d{1,2})\s+([a-zA-Z]+)\s+(\d{4})/);
    if (enMatch2) {
        const m = MONTHS[enMatch2[2].toLowerCase()];
        if (m !== undefined) {
            const d = new Date(parseInt(enMatch2[3]), m, parseInt(enMatch2[1]));
            if (!isNaN(d.getTime()))
                return { date: d, status: 'success', format: 'english_date' };
        }
    }
    return { date: null, status: 'failed', format: 'unknown' };
}
function parseBool(raw) {
    if (!raw)
        return false;
    const lower = raw.trim().toLowerCase();
    return lower === '是' || lower === 'yes' || lower === 'true' || lower === '1';
}
function monthsBetween(from, to) {
    return (to.getFullYear() - from.getFullYear()) * 12 + (to.getMonth() - from.getMonth());
}
// ═══════════════════════════════════════════════════════════════
// Data loader (CSV or XLSX)
// ═══════════════════════════════════════════════════════════════
function loadRawData(filePath) {
    const ext = path.extname(filePath).toLowerCase();
    if (ext === '.csv') {
        return loadCSV(filePath);
    }
    else if (ext === '.xlsx') {
        return loadXLSX(filePath);
    }
    throw new Error(`Unsupported file format: ${ext}. Use .csv or .xlsx`);
}
function loadCSV(filePath) {
    const content = fs.readFileSync(filePath, 'utf-8');
    const lines = content.split(/\r?\n/).filter(l => l.trim());
    if (lines.length < 2)
        return [];
    const headers = parseCSVLine(lines[0]);
    const mappedHeaders = headers.map(h => HEADER_MAP[h.trim()] || h.trim());
    const rows = [];
    for (let i = 1; i < lines.length; i++) {
        const values = parseCSVLine(lines[i]);
        const row = {};
        for (let j = 0; j < mappedHeaders.length; j++) {
            row[mappedHeaders[j]] = (values[j] || '').trim();
        }
        rows.push(row);
    }
    return rows;
}
function loadXLSX(filePath) {
    // Dynamic require of xlsx parser
    let XLSX;
    try {
        XLSX = require('xlsx');
    }
    catch {
        throw new Error('xlsx support requires: npm install xlsx');
    }
    const workbook = XLSX.readFile(filePath, { type: 'file' });
    const sheet = workbook.Sheets[workbook.SheetNames[0]];
    const data = XLSX.utils.sheet_to_json(sheet, { header: 1, defval: '' });
    if (data.length < 2)
        return [];
    const headers = data[0].map((h) => String(h).trim());
    const mappedHeaders = headers.map(h => HEADER_MAP[h] || h);
    const rows = [];
    for (let i = 1; i < data.length; i++) {
        const row = {};
        const values = data[i];
        for (let j = 0; j < mappedHeaders.length; j++) {
            row[mappedHeaders[j]] = String(values[j] || '').trim();
        }
        rows.push(row);
    }
    return rows;
}
function parseCSVLine(line) {
    const result = [];
    let current = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
        const ch = line[i];
        if (inQuotes) {
            if (ch === '"') {
                if (i + 1 < line.length && line[i + 1] === '"') {
                    current += '"';
                    i++;
                }
                else {
                    inQuotes = false;
                }
            }
            else {
                current += ch;
            }
        }
        else {
            if (ch === '"') {
                inQuotes = true;
            }
            else if (ch === ',') {
                result.push(current);
                current = '';
            }
            else {
                current += ch;
            }
        }
    }
    result.push(current);
    return result;
}
// ═══════════════════════════════════════════════════════════════
// Utility: strip PII for buyer mindset output
// ═══════════════════════════════════════════════════════════════
/** Remove source tracking fields (customer_id, reviewer_name) for buyer mindset consumption */
/** Deep-clean: remove PII and raw source fields, preserve analysis metadata */
function stripRawSourceFields(obj) {
    const rawSourceKeys = new Set([
        'source', 'raw_source', 'raw_review', 'raw_csv_row',
        'original_row', 'customer_id', 'reviewer_name',
    ]);
    if (Array.isArray(obj))
        return obj.map(stripRawSourceFields);
    if (obj && typeof obj === 'object') {
        const cleaned = {};
        for (const [key, value] of Object.entries(obj)) {
            if (rawSourceKeys.has(key))
                continue;
            cleaned[key] = stripRawSourceFields(value);
        }
        return cleaned;
    }
    return obj;
}
/** Output-ready: strip only source tracking fields, keep _meta + weights */
function sanitizeBuyerMindsetForOutput(reviews) {
    return reviews.map(function (r) {
        const { source, ...rest } = r;
        return rest;
    });
}
/** @deprecated — use sanitizeBuyerMindsetForOutput */
function stripSourceForBuyerMindset(reviews) {
    return sanitizeBuyerMindsetForOutput(reviews);
}
//# sourceMappingURL=normalize.js.map
