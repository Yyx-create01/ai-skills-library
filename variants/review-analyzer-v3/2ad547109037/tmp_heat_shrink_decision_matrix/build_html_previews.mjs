import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const workbookPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const outputPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_heat_shrink_decision_matrix/previews/workbook_preview.html";
const configs = [
  ["方法与口径", "A1:H25", [16, 28, 30, 18, 18, 18, 45, 16]],
  ["22父体决策总览", "A1:X26", [14, 22, 22, 11, 11, 11, 11, 11, 11, 34, 34, 34, 18, 18, 18, 30, 30, 30, 38, 38, 38, 42, 42, 42]],
  ["决策问题证据明细", "A1:AJ18", [14, 22, 18, 18, 18, 18, 34, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 30, 30, 30, 30, 30, 42, 42, 42]],
  ["Highlights排序建议", "A1:M26", [14, 22, 32, 32, 32, 32, 32, 32, 36, 36, 36, 36, 48]],
  ["VOC原话证据", "A1:L18", [14, 22, 22, 22, 22, 14, 14, 14, 45, 45, 45, 45]],
  ["Q&A预购疑问", "A1:G18", [18, 18, 18, 18, 18, 54, 24]],
  ["产品回应与竞品差异", "A1:O18", [20, 20, 24, 24, 24, 24, 42, 42, 14, 14, 14, 14, 34, 34, 34]],
];

const escapeHtml = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;");

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const sections = [];
for (const [sheetName, range, widths] of configs) {
  const values = workbook.worksheets.getItem(sheetName).getRange(range).values;
  const columns = widths.map((width) => `<col style="width:${Math.round(width * 7)}px">`).join("");
  const rows = [];
  rows.push(`<tr class="title"><th colspan="${widths.length}">${escapeHtml(values[0]?.[0])}</th></tr>`);
  rows.push(`<tr class="subtitle"><td colspan="${widths.length}">${escapeHtml(values[1]?.[0])}</td></tr>`);
  rows.push(`<tr class="spacer"><td colspan="${widths.length}"></td></tr>`);
  rows.push(`<tr class="headers">${(values[3] ?? []).map((value) => `<th>${escapeHtml(value)}</th>`).join("")}</tr>`);
  for (const row of values.slice(4)) rows.push(`<tr>${row.map((value) => `<td>${escapeHtml(value)}</td>`).join("")}</tr>`);
  sections.push(`<section id="${encodeURIComponent(sheetName)}"><h2>${escapeHtml(sheetName)}</h2><div class="sheet"><table><colgroup>${columns}</colgroup>${rows.join("")}</table></div></section>`);
}

const nav = configs.map(([name]) => `<a href="#${encodeURIComponent(name)}">${escapeHtml(name)}</a>`).join("");
const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>Workbook QA Preview</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f7f9;color:#243b53;font-family:Arial,"Microsoft YaHei",sans-serif;letter-spacing:0}nav{position:sticky;top:0;z-index:5;display:flex;gap:8px;flex-wrap:wrap;padding:10px 16px;background:#fff;border-bottom:1px solid #cbd5df}nav a{color:#17324d;text-decoration:none;font-size:13px;padding:5px 8px;border:1px solid #cbd5df;border-radius:4px}section{padding:18px 16px 28px}h2{font-size:18px;margin:0 0 10px}.sheet{overflow:auto;max-height:78vh;background:#fff;border:1px solid #b8c5d1}table{border-collapse:collapse;table-layout:fixed;min-width:max-content}th,td{padding:6px 7px;border-bottom:1px solid #dbe3ea;border-right:1px solid #e6edf2;vertical-align:top;white-space:normal;overflow-wrap:anywhere;font-size:12px;line-height:1.35}.title th{height:28px;background:#17324d;color:white;font-size:16px;text-align:left}.subtitle td{height:42px;background:#e9f0f5;color:#334e68;font-size:11px}.spacer td{height:8px;background:white;border:0}.headers th{height:34px;background:#2f5d7c;color:white;font-size:11px;text-align:left;position:sticky;top:0}tbody tr:nth-child(even) td,table>tr:nth-child(even) td{background:#f8fafc}
</style></head><body><nav>${nav}</nav>${sections.join("")}</body></html>`;
await fs.mkdir(outputPath.replace(/\/[^/]+$/, ""), { recursive: true });
await fs.writeFile(outputPath, html, "utf8");
console.log(outputPath);
