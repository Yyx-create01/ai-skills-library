// Shared utilities for all report generators
const fs = require('fs');
const path = require('path');
const https = require('https');

// ── Output directory resolver ──
// Priority: --out-dir CLI arg > COMPETITIVE_ANALYSIS_OUT_DIR env > ./output
function resolveOutDir(cliOutDir) {
  if (cliOutDir) return cliOutDir;
  if (process.env.COMPETITIVE_ANALYSIS_OUT_DIR) return process.env.COMPETITIVE_ANALYSIS_OUT_DIR;
  return path.join(__dirname, '..', 'output');
}

// ── Number formatting ──
function $N(n) { return n != null && !(typeof n === 'number' && !Number.isFinite(n)) ? n.toLocaleString() : '未知'; }
function $P(n) { return Number.isFinite(n) ? '$' + n.toFixed(2) : '待核实'; }
function $D(d) { return d || '-'; }

// ── FBA fee estimation ──
function estFba(price) {
  if (price <= 5) return 2.93; if (price <= 10) return 3.08;
  if (price <= 20) return 3.27; if (price <= 30) return 3.50; return 4.11;
}
function getFbaFee(w) {
  if (w <= 0.25) return 2.93; if (w <= 0.5) return 3.08;
  if (w <= 0.75) return 3.27; if (w <= 1) return 3.50; return 4.11;
}

// ── HTML helpers ──
function HL(text, color) { return '<span style="color:' + color + ';font-weight:bold">' + text + '</span>'; }
function HR(text) { return HL(text, '#c62828'); }
function HG(text) { return HL(text, '#16a34a'); }
function HB(text) { return HL(text, '#1565c0'); }

// ── ExcelJS rich text ──
function RT(text, bold, color) { return { text: text, font: { bold: bold !== false, size: 11, color: { argb: color || 'FF000000' } } }; }
function RTRed(text) { return RT(text, true, 'FFC62828'); }
function RTGrn(text) { return RT(text, true, 'FF16A34A'); }
function RTBlue(text) { return RT(text, true, 'FF1565C0'); }
function RTOrg(text) { return RT(text, true, 'FFE65100'); }
function RTNorm(text) { return RT(text, false, 'FF1E3A5F'); }
function RTBold(text) { return RT(text, true, 'FF1E3A5F'); }
function makeRT(arr) { return { richText: arr }; }

// ── ExcelJS styles ──
const hdr = { font: { bold: true, size: 9, color: { argb: 'FFFFFFFF' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FF1E3A5F' } }, alignment: { horizontal: 'center', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const cel = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const celNum = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { horizontal: 'center', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const celNumRight = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { horizontal: 'right', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const con = { font: { bold: true, size: 11, color: { argb: 'FF000000' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFC5CAE9' } }, alignment: { vertical: 'middle', wrapText: true }, border: { top: { style: 'medium' }, bottom: { style: 'medium' }, left: { style: 'medium' }, right: { style: 'medium' } } };
const tit = { font: { bold: true, size: 14, color: { argb: 'FF1E40AF' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFDBEAFE' } }, alignment: { horizontal: 'left', vertical: 'middle' }, border: { left: { style: 'medium', color: { argb: 'FF1E40AF' } } } };
const grn = { font: { size: 10, color: { argb: 'FF16A34A' }, bold: true }, alignment: { horizontal: 'center' } };
const org = { font: { size: 10, color: { argb: 'FFEA580C' }, bold: true }, alignment: { horizontal: 'center' } };
const red = { font: { size: 10, color: { argb: 'FFDC2626' }, bold: true }, alignment: { horizontal: 'center' } };
const hlCell = { font: { bold: true, size: 10, color: { argb: 'FFC62828' } } };

function writeHeader(ws, row, headers) {
  headers.forEach((h, i) => { ws.getCell(row, i + 1).value = h; ws.getCell(row, i + 1).style = hdr; });
  ws.getRow(row).height = 24;
}

// ── Image download with caching ──
function downloadImage(url, asin, cacheDir) {
  return new Promise((resolve) => {
    const fpath = path.join(cacheDir, asin + '.jpg');
    if (fs.existsSync(fpath)) { resolve(fpath); return; }
    if (!url || !url.includes('http')) { resolve(null); return; }
    const req = https.get(url, { timeout: 5000 }, (res) => {
      if (res.statusCode === 200) {
        const chunks = [];
        res.on('data', c => chunks.push(c));
        res.on('end', () => { fs.writeFileSync(fpath, Buffer.concat(chunks)); resolve(fpath); });
      } else { resolve(null); }
    });
    req.on('error', () => resolve(null));
    req.on('timeout', () => { req.destroy(); resolve(null); });
  });
}

function ensureDir(dir) { if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true }); }

module.exports = {
  ...require('./analysis'),
  $N, $P, $D, estFba, getFbaFee,
  HL, HR, HG, HB,
  RT, RTRed, RTGrn, RTBlue, RTOrg, RTNorm, RTBold, makeRT,
  hdr, cel, celNum, celNumRight, con, tit, grn, org, red, hlCell,
  writeHeader, downloadImage, ensureDir, resolveOutDir,
};
