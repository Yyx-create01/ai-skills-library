#!/usr/bin/env node
"use strict";
/**
 * Two-Panel HTML Report: Analysis → Output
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
function main() {
    let inputDir = '', outputPath = '';
    for (let i = 2; i < process.argv.length; i++) {
        if (process.argv[i] === '--input' || process.argv[i] === '-i')
            inputDir = process.argv[++i] || '';
        if (process.argv[i] === '--output' || process.argv[i] === '-o')
            outputPath = process.argv[++i] || '';
    }
    if (!inputDir) {
        console.error('Usage: --input <dir>');
        process.exit(1);
    }
    if (!outputPath)
        outputPath = path.join(inputDir, 'html_report.html');
    const a = {};
    const ROOT = path.resolve(__dirname, '..', '..');
    const names = ['phase2_output.json', 'stage3_contract.json', 'listing_pack.json', 'validation_report.json', 'review_delta_contract.json'];
    for (const name of names) {
        const searchPaths = [path.join(inputDir, name), path.join(ROOT, 'output', name)];
        // Also search fixture dirs for phase2_output
        try {
            const fd = path.join(ROOT, 'fixtures');
            for (const d of fs.readdirSync(fd)) {
                const fp = path.join(fd, d, name);
                if (fs.existsSync(fp))
                    searchPaths.push(fp);
            }
        }
        catch (e) { }
        let found = false;
        for (const p of searchPaths) {
            if (fs.existsSync(p)) {
                try {
                    a[name] = JSON.parse(fs.readFileSync(p, 'utf-8'));
                    found = true;
                    break;
                }
                catch (e) { }
            }
        }
        if (!found)
            a[name] = null;
    }
    if (!a['listing_pack.json']) {
        const v2 = path.join(inputDir, 'listing_pack_v2.json');
        if (fs.existsSync(v2))
            try {
                a['listing_pack.json'] = JSON.parse(fs.readFileSync(v2, 'utf-8'));
            }
            catch (e) { }
    }
    // Also check e2e subdir
    const e2ep = path.join(inputDir, 'e2e_report.json');
    if (fs.existsSync(e2ep))
        try {
            a['e2e_report.json'] = JSON.parse(fs.readFileSync(e2ep, 'utf-8'));
        }
        catch (e) { }
    const html = build(a);
    fs.writeFileSync(outputPath, html, 'utf-8');
    console.log(`Report: ${outputPath} (${(fs.statSync(outputPath).size / 1024).toFixed(1)} KB)`);
}
function build(a) {
    const p2 = a['phase2_output.json'];
    const c = a['stage3_contract.json'];
    const l = a['listing_pack.json'];
    const v = a['validation_report.json'];
    const rd = a['review_delta_contract.json'];
    const brand = p2?._meta?.brand || c?.meta?.brand || '—';
    const product = p2?._meta?.keyword || c?.meta?.keyword || '—';
    const vTotal = v?.summary?.total || 0;
    const vPassed = v?.summary?.passed || 0;
    const status = vPassed === vTotal ? 'READY' : 'NEEDS FIXES';
    return `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>${esc(brand)} — Listing Report</title><style>${CSS}</style></head><body>
<div class="toc"><b>Contents</b><a href="#analysis">How We Analyzed</a><a href="#output">Final Output</a></div>
<div class="container">

<div class="hero">
  <h1>${esc(brand)} — ${esc(product)}</h1>
  <div class="hero-meta">
    <span class="status" style="background:${status === 'READY' ? '#22c55e' : '#ef4444'}">${status}</span>
    <span>Validator: ${vPassed}/${vTotal}</span>
  </div>
</div>

<h2 id="analysis" class="panel-title">Section 1 — How The System Analyzed</h2>
${analysisMarket(p2)}
${analysisCompetitors(p2)}
${analysisStrategy(p2)}
${analysisBuyerDecision(p2)}
${analysisReviewDelta(rd)}
${analysisContract(c)}

<h2 id="output" class="panel-title">Section 2 — Final Output</h2>
${outputListing(l, c)}
${outputValidation(v)}

<div class="footer">Listing Contract System · ${new Date().toISOString()}</div></div>
<script>${JS}</script></body></html>`;
}
// ═════════ Panel 1: Analysis ═════════
function analysisMarket(p2) {
    if (!p2)
        return card('Market Analysis', '<p class="missing">Phase 2 Output not provided.</p>');
    const ac = p2.anchor_card;
    if (!ac)
        return '';
    const specs = (ac.confirmed_hard_specs || []).map((s) => '<b>' + esc(s.param_name) + ':</b> ' + esc(s.param_value)).join(' · ');
    return card('Market Analysis', '<p><b>Product:</b> ' + esc(ac.product_identity?.product_name) + '</p>' +
        '<p><b>Cluster:</b> ' + esc(ac.product_identity?.cluster_id) + ' · <b>Category:</b> ' + (ac.product_identity?.category_path || []).join(' > ') + '</p>' +
        '<p><b>Hard Specs:</b> ' + specs + '</p>' +
        '<p><b>Primary Scenario:</b> ' + esc(ac.target_user_scenario?.primary_scenario) + '</p>' +
        '<p><b>Excluded:</b> ' + (ac.target_user_scenario?.excluded_scenarios || []).map((s) => esc(s)).join(' · ') + '</p>' +
        '<p><b>Variations:</b> ' + JSON.stringify(ac.product_identity?.variation_structure || {}) + '</p>');
}
function analysisCompetitors(p2) {
    const cg = p2?.competitor_grading;
    if (!cg)
        return '';
    let html = cardStart('Competitor Grading');
    html += '<table><tr><th>Tier</th><th>Brand</th><th>ASIN</th><th>Key Differences</th></tr>';
    for (const c of (cg.p0_competitors || [])) {
        html += '<tr><td><span class="badge badge-p0">P0</span></td><td>' + esc(c.brand) + '</td><td>' + esc(c.asin) + '</td><td>' + esc((c.key_differences || []).join('; ')) + '</td></tr>';
    }
    for (const c of (cg.p1_competitors || [])) {
        html += '<tr><td><span class="badge badge-p1">P1</span></td><td>' + esc(c.brand) + '</td><td>' + esc(c.asin) + '</td><td>' + esc((c.key_differences || []).join('; ')) + '</td></tr>';
    }
    html += '</table>';
    html += '<p style="font-size:.78rem;color:#6b7280"><b>Excluded:</b> ' + (cg.excluded || []).map((e) => esc(e.asin + ': ' + e.exclusion_reason)).join(' · ') + '</p>';
    html += cardEnd();
    return html;
}
function analysisStrategy(p2) {
    const ds = p2?.differentiation_statement;
    const pm = p2?.parameter_matrix;
    if (!ds || !pm)
        return '';
    let html = cardStart('Strategy & Positioning');
    html += '<p><b>Strategy:</b> ' + esc(ds.strategy) + '</p>';
    html += '<p><b>Internal:</b> ' + esc(ds.internal_statement) + '</p>';
    html += '<table><tr><th>Parameter</th><th>Us</th><th>P0</th><th>Result</th></tr>';
    for (const row of (pm.main_matrix || []).slice(0, 8)) {
        html += '<tr><td>' + esc(row.param_name) + '</td><td>' + esc(row.our_value) + '</td><td>' + esc(Object.values(row.p0_values || {}).join(', ')) + '</td><td><span class="badge ' + (row.result === 'advantage' ? 'badge-green' : 'badge-gray') + '">' + esc(row.result) + '</span></td></tr>';
    }
    html += '</table>';
    html += '<p style="margin-top:6px"><b>Anti-Positioning:</b></p><ul>';
    for (const ap of (ds.anti_positioning || [])) {
        html += '<li>' + esc(ap.direction) + ' — ' + esc(ap.reason) + '</li>';
    }
    html += '</ul>';
    html += cardEnd();
    return html;
}
function analysisBuyerDecision(p2) {
    const bd = p2?.buyer_decision_path;
    if (!bd)
        return '';
    let html = cardStart('Buyer Decision Path');
    html += '<p><b>Purchase Triggers:</b></p><ul>';
    for (const s of (bd.purchase_triggers || []))
        html += '<li>' + esc(s.signal) + ' <span class="badge badge-gray">' + esc(s.importance) + '</span></li>';
    html += '</ul><p><b>Blockers:</b></p><ul>';
    for (const s of (bd.purchase_blockers || []))
        html += '<li>' + esc(s.signal) + '</li>';
    html += '</ul><p><b>Misuse Risks:</b></p><ul>';
    for (const s of (bd.misuse_risks || []))
        html += '<li>' + esc(s.signal) + '</li>';
    html += '</ul>';
    html += cardEnd();
    return html;
}
function analysisReviewDelta(rd) {
    if (!rd)
        return card('Review Deep', '<p class="missing">Review delta not provided. Basic Contract only.</p>');
    const s = rd.review_scope || {};
    let html = cardStart('Review Deep (Competitor Reviews)');
    html += '<p>' + (s.total_reviews || 0) + ' reviews · ' + (s.english_reviews_used || 0) + ' English · ' + (s.recent_12m_reviews || 0) + ' recent</p>';
    const rs = rd.signal_summary;
    if (rs) {
        html += '<ul>';
        for (const f of (rs.upgraded_decision_factors || []))
            html += '<li>' + esc(f.factor) + ': ' + esc(f.reason) + '</li>';
        html += '</ul>';
    }
    html += cardEnd();
    return html;
}
function analysisContract(c) {
    if (!c)
        return '';
    return card('Stage 3 Contract', '<p>' + (c.verified_pool || []).length + ' verified · ' + (c.pending_pool || []).length + ' pending · ' + (c.forbidden_pool || []).length + ' forbidden · ' + (c.keyword_pool || []).length + ' keywords · ' + (c.routing_table || []).length + ' routing</p>' +
        '<p><b>Review Delta:</b> ' + (c.meta?.review_delta_applied ? '✅ Applied' : 'Not applied') + ' · <b>Visual Delta:</b> ' + (c.meta?.visual_delta_applied ? '✅ Applied' : 'Not applied') + '</p>');
}
// ═════════ Panel 2: Output ═════════
function outputListing(l, c) {
    if (!l)
        return card('Final Listing', '<p class="missing">Listing pack not found.</p>');
    let html = '<div class="output-section"><h2>Final Listing Pack</h2>';
    html += '<div class="listing-block"><div class="listing-label">Title <span>' + (l.title?.length || 0) + '/75</span></div><div class="listing-value">' + esc(l.title || '—') + '</div></div>';
    html += '<div class="listing-block"><div class="listing-label">Item Highlights <span>' + (l.item_highlights?.length || 0) + '/125</span></div><div class="listing-value">' + esc(l.item_highlights || '—') + '</div></div>';
    html += '<div class="listing-block"><div class="listing-label">Bullet Points</div>';
    for (const b of (l.bullet_points || [])) {
        html += '<div class="bullet-line"><b>' + esc(b.decision_label) + ':</b> ' + esc(b.body) + ' <span class="badge">' + b.char_count + 'c</span></div>';
    }
    html += '</div>';
    if (l.product_description?.html) {
        html += '<div class="listing-block"><div class="listing-label">Product Description</div>';
        html += '<div class="desc-box">' + l.product_description.html + '</div>';
        html += '<details style="margin-top:6px"><summary>Plain Text</summary><pre style="white-space:pre-wrap;font-size:.78rem;background:#fafafa;padding:8px;border-radius:4px">' + esc(l.product_description.plain_text || '') + '</pre></details>';
        html += '</div>';
    }
    if (l.image_scripts?.length > 0) {
        html += '<div class="listing-block"><div class="listing-label">Image Scripts <span>' + l.image_scripts.length + ' images</span></div>';
        for (const img of l.image_scripts) {
            html += '<div class="img-card"><div class="img-title">' + esc(img.image_id) + ': ' + esc(img.content_goal) + '</div>';
            html += '<div class="img-grid"><span><b>Visual:</b> ' + esc(img.visual_goal) + '</span><span><b>Composition:</b> ' + esc((img.visual_composition || '').substring(0, 200)) + '</span><span><b>Copy:</b> ' + esc(img.copy_density) + '</span><span><b>Avoid:</b> ' + esc((img.avoid_pattern || '').substring(0, 120)) + '</span><span><b>Designer:</b> ' + esc((img.designer_notes || '').substring(0, 180)) + '</span></div></div>';
        }
        html += '</div>';
    }
    if (l.aplus_content?.modules?.length > 0) {
        html += '<div class="listing-block"><div class="listing-label">A+ Content <span>strategy: ' + esc(l.aplus_content.strategy) + '</span></div>';
        for (const m of l.aplus_content.modules) {
            html += '<div class="img-card"><div class="img-title">' + esc(m.module_id) + ': ' + esc(m.purpose) + '</div>';
            html += '<div class="img-grid"><span><b>Layout:</b> ' + esc((m.visual_layout || '').substring(0, 200)) + '</span><span><b>Content:</b> ' + (m.content_blocks || []).map((b) => esc(b)).join(' · ') + '</span></div></div>';
        }
        html += '</div>';
    }
    const stb = Buffer.byteLength(l.backend_search_terms || '', 'utf-8');
    html += '<div class="listing-block"><div class="listing-label">Backend Search Terms <span>' + stb + '/250 bytes</span></div><div class="listing-value mono">' + esc(l.backend_search_terms || '—') + '</div></div>';
    html += '</div>';
    return html;
}
function outputValidation(v) {
    if (!v)
        return '';
    let html = '<div class="output-section"><h2>Validation Report</h2><p style="font-size:.85rem;margin-bottom:8px">' + (v.summary?.passed || 0) + '/' + (v.summary?.total || 0) + ' checks passed</p>';
    for (const check of (v.checks || [])) {
        const icon = check.passed ? '✅' : (check.severity === 'blocking' ? '❌' : '⚠️');
        html += '<div style="font-size:.8rem;color:' + (check.passed ? '#22c55e' : check.severity === 'blocking' ? '#ef4444' : '#f59e0b') + ';padding:1px 0">' + icon + ' ' + esc(check.name) + '</div>';
    }
    html += '</div>';
    return html;
}
function esc(s) { return (s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function cardStart(title) { return '<div class="card"><h3>' + title + '</h3>'; }
function cardEnd() { return '</div>'; }
function card(title, body) { return '<div class="card"><h3>' + title + '</h3>' + body + '</div>'; }
const CSS = `*{margin:0;padding:0;box-sizing:border-box}body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f9fafb;color:#1f2937;line-height:1.5}.container{max-width:900px;margin:0 auto;padding:20px 24px 40px}.hero{background:#1e3a2f;color:#fff;padding:20px 28px;border-radius:8px;margin:12px 0 24px}.hero h1{font-size:1.15rem;margin:0}.hero-meta{display:flex;gap:12px;margin-top:6px;font-size:.75rem;align-items:center}.status{padding:3px 10px;border-radius:3px;font-weight:700;font-size:.68rem;text-transform:uppercase;color:#fff}.panel-title{font-size:1rem;font-weight:700;margin:32px 0 10px;padding-bottom:6px;border-bottom:2px solid #2d5a3d}.card{background:#fff;border:1px solid #e5e7eb;border-radius:6px;padding:14px 18px;margin:8px 0}.card h3{font-size:.82rem;color:#2d5a3d;margin-bottom:6px}.card p{font-size:.82rem;margin:3px 0}.card li{font-size:.8rem;margin:2px 0 2px 16px}table{width:100%;border-collapse:collapse;font-size:.76rem;margin:6px 0}th,td{padding:4px 8px;text-align:left;border-bottom:1px solid #f3f4f6}th{background:#f9fafb;font-weight:600;color:#6b7280;font-size:.7rem;text-transform:uppercase}.badge{font-size:.65rem;background:#e8f5e9;color:#2d5a3d;padding:1px 5px;border-radius:3px;font-weight:400}.badge-p0{background:#fee2e2;color:#991b1b}.badge-p1{background:#fef3c7;color:#92400e}.badge-gray{background:#f3f4f6;color:#6b7280}.badge-green{background:#dcfce7;color:#166534}.missing{color:#ef4444;font-size:.78rem}.output-section h2{font-size:.9rem;font-weight:700;margin-bottom:10px}.listing-block{background:#fff;border:1px solid #e5e7eb;border-radius:6px;padding:14px 18px;margin:8px 0}.listing-label{font-size:.72rem;font-weight:700;text-transform:uppercase;color:#6b7280;display:flex;justify-content:space-between;margin-bottom:3px}.listing-label span{font-size:.68rem;background:#e8f5e9;color:#2d5a3d;padding:1px 6px;border-radius:3px;font-weight:400}.listing-value{font-size:.88rem}.listing-value.mono{font-family:monospace;font-size:.78rem}.bullet-line{font-size:.85rem;margin:3px 0}.desc-box{font-size:.82rem;line-height:1.7;max-height:300px;overflow-y:auto;padding:8px;background:#fafafa;border-radius:4px}.img-card{background:#fafafa;padding:8px 12px;margin:4px 0;border-radius:4px;font-size:.76rem}.img-title{font-weight:700;color:#2d5a3d;margin-bottom:3px}.img-grid{display:flex;flex-wrap:wrap;gap:6px 16px}.img-grid span{font-size:.74rem;color:#4b5563}.toc{position:fixed;top:12px;right:12px;background:#fff;border:1px solid #e5e7eb;border-radius:6px;padding:8px 12px;font-size:.68rem;z-index:999;box-shadow:0 1px 4px rgba(0,0,0,.08)}.toc b{display:block;font-size:.72rem;margin-bottom:2px}.toc a{display:block;color:#2d5a3d;text-decoration:none;padding:1px 0}.footer{text-align:center;font-size:.68rem;color:#9ca3af;padding:20px 0;margin-top:28px;border-top:1px solid #e5e7eb}@media print{body{background:#fff}.hero{background:#1e3a2f!important;-webkit-print-color-adjust:exact}.toc{display:none}}`;
const JS = `document.querySelectorAll('.toc a').forEach(function(a){a.onclick=function(e){e.preventDefault();var t=document.querySelector(a.getAttribute('href'));if(t)t.scrollIntoView({behavior:'smooth'});};});`;
main();
