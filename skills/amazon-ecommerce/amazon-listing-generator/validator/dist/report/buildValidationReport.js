"use strict";
/**
 * buildValidationReport.ts — Report formatting utilities
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.formatConsoleReport = formatConsoleReport;
exports.buildHtmlReport = buildHtmlReport;
/** Format a report as console-friendly text */
function formatConsoleReport(report) {
    const lines = [];
    const { summary, checks, failed_items } = report;
    lines.push('═══════════════════════════════════════════');
    lines.push('  Listing Validation Report');
    lines.push('═══════════════════════════════════════════');
    lines.push(`  Generated: ${report.meta.generated_at}`);
    lines.push(`  Product:   ${report.meta.listing_brand} — ${report.meta.listing_keyword}`);
    lines.push(`  Baseline:  ${report.meta.rule_baseline}`);
    lines.push('───────────────────────────────────────────');
    lines.push(`  TOTAL:   ${summary.total} checks`);
    lines.push(`  PASSED:  ${summary.passed} (${pct(summary.passed, summary.total)}%)`);
    lines.push(`  FAILED:  ${summary.failed} (blocking)`);
    lines.push(`  WARNING: ${summary.warnings}`);
    lines.push('───────────────────────────────────────────\n');
    for (const check of checks) {
        const icon = check.passed ? '✅' : (check.severity === 'blocking' ? '❌' : '⚠️');
        lines.push(`${icon} ${check.check_id} [${check.severity}] ${check.name}`);
        if (check.detail)
            lines.push(`   → ${check.detail}`);
        if (check.evidence) {
            for (const ev of check.evidence)
                lines.push(`     ${ev}`);
        }
        lines.push('');
    }
    if (failed_items.length > 0) {
        lines.push('───────────────────────────────────────────');
        lines.push(`  Failed Items (${failed_items.length})`);
        lines.push('───────────────────────────────────────────');
        for (const fi of failed_items) {
            lines.push(`  [${fi.check_id}] ${fi.module}`);
            lines.push(`   Issue:      ${fi.issue}`);
            lines.push(`   Found:      ${fi.found}`);
            lines.push(`   Suggestion: ${fi.suggestion}`);
            lines.push('');
        }
    }
    return lines.join('\n');
}
/** Generate HTML report */
function buildHtmlReport(report) {
    const { summary, checks, failed_items } = report;
    const statusColor = summary.failed === 0 ? '#22c55e' : (summary.failed > 2 ? '#ef4444' : '#f59e0b');
    const statusText = summary.failed === 0 ? 'PASSED' : (summary.failed > 2 ? 'FAILED' : 'WARNINGS');
    let html = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Validation Report — ${report.meta.listing_brand}</title>
<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:0 auto;padding:24px;background:#f9fafb;color:#1f2937}
.meta{background:#fff;padding:20px;border-radius:8px;margin-bottom:20px;border:1px solid #e5e7eb}
.summary{display:flex;gap:20px;font-size:1.1rem}
.summary .stat{padding:12px 20px;border-radius:6px;text-align:center;min-width:80px}
.stat-pass{background:#ecfdf5;color:#065f46}
.stat-fail{background:#fef2f2;color:#991b1b}
.stat-warn{background:#fffbeb;color:#92400e}
.status-badge{display:inline-block;padding:4px 14px;border-radius:4px;font-weight:700;font-size:1.2rem;color:#fff;background:${statusColor}}
.check{border:1px solid #e5e7eb;background:#fff;padding:14px 18px;margin:8px 0;border-radius:6px}
.check h3{font-size:0.9rem;margin:0 0 4px}
.check .evidence{font-family:monospace;font-size:0.8rem;color:#6b7280;margin:4px 0}
.failed-item{background:#fef2f2;border:1px solid #fecaca;padding:10px 14px;margin:6px 0;border-radius:4px;font-size:0.85rem}
.failed-item .module{font-weight:600;color:#991b1b}
table{width:100%;border-collapse:collapse;margin:10px 0}
th,td{padding:8px 12px;text-align:left;border-bottom:1px solid #e5e7eb;font-size:0.85rem}
th{background:#f3f4f6;font-weight:600}</style></head><body>
<h1>Listing Validation Report</h1>
<div class="meta">
<div class="summary">
<div class="stat stat-pass">${summary.passed} PASSED</div>
<div class="stat stat-fail">${summary.failed} FAILED</div>
<div class="stat stat-warn">${summary.warnings} WARNINGS</div>
<div class="status-badge">${statusText}</div>
</div>
<p>Product: ${report.meta.listing_brand} — ${report.meta.listing_keyword} | Baseline: ${report.meta.rule_baseline} | Generated: ${report.meta.generated_at}</p>
</div>`;
    for (const check of checks) {
        const icon = check.passed ? '✅' : (check.severity === 'blocking' ? '❌' : '⚠️');
        html += `<div class="check"><h3>${icon} ${check.check_id} [${check.severity}] ${check.name}</h3>`;
        if (check.description)
            html += `<p>${check.description}</p>`;
        if (check.detail)
            html += `<p style="color:#dc2626">${check.detail}</p>`;
        if (check.evidence) {
            for (const ev of check.evidence) {
                html += `<div class="evidence">${ev}</div>`;
            }
        }
        html += '</div>';
    }
    if (failed_items.length > 0) {
        html += `<h2>Failed Items (${failed_items.length})</h2>`;
        for (const fi of failed_items) {
            html += `<div class="failed-item">
<span class="module">[${fi.check_id}] ${fi.module}</span> — ${fi.issue}<br>
<strong>Found:</strong> ${fi.found}<br>
<strong>Fix:</strong> ${fi.suggestion}
</div>`;
        }
    }
    html += '</body></html>';
    return html;
}
function pct(part, total) {
    return total === 0 ? 0 : Math.round((part / total) * 100);
}
//# sourceMappingURL=buildValidationReport.js.map
