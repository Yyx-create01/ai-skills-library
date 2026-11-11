import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const sourcePath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const outputPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_语义校正版_20260727/绝缘接线端子_listing文案优化_语义校正版_20260727.xlsx";

const source = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));

function data(book, name) {
  const sheet = book.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  const header = rows[0].map(String);
  const idx = Object.fromEntries(header.map((field, col) => [field, col]));
  return { sheet, rows, header, idx };
}

function formulaCounts(book) {
  const result = {};
  for (const sheet of book.worksheets.items) {
    const formulas = sheet.getUsedRange().formulas;
    let count = 0;
    for (const row of formulas) for (const formula of row) if (typeof formula === "string" && formula.startsWith("=")) count += 1;
    result[sheet.name] = count;
  }
  return result;
}

const final = data(workbook, "子ASIN最终文案");
const rows = final.rows.slice(1).map((row) => Object.fromEntries(final.header.map((field, col) => [field, row[col]])));
const failures = [];
for (const row of rows) {
  const title = String(row["新标题"] ?? "");
  const highlight = String(row["新亮点"] ?? "");
  if (title.length > 75 || Number(row["标题字符数"]) !== title.length) failures.push({ sku: row.SKU, module: "Title", title, chars: title.length, stored: row["标题字符数"] });
  if (highlight.length > 125 || Number(row["亮点字符数"]) !== highlight.length) failures.push({ sku: row.SKU, module: "Highlights", highlight, chars: highlight.length, stored: row["亮点字符数"] });
  for (let i = 1; i <= 5; i += 1) {
    const bullet = String(row[`Bullet ${i}`] ?? "");
    if (bullet.length < 10 || bullet.length > 255 || /[.!?]$/.test(bullet)) failures.push({ sku: row.SKU, module: `Bullet ${i}`, chars: bullet.length, bullet });
  }
}

const parentSummary = [];
for (const parent of [...new Set(rows.map((row) => row["父ASIN"]))]) {
  const parentRows = rows.filter((row) => row["父ASIN"] === parent);
  parentSummary.push({
    parent,
    children: parentRows.length,
    titles: parentRows.map((row) => ({ sku: row.SKU, title: row["新标题"], chars: row["新标题"].length })),
    highlights: parentRows.map((row) => ({ sku: row.SKU, highlight: row["新亮点"], chars: row["新亮点"].length })),
  });
}

const validation = data(workbook, "校验与风险");
const validationCounts = {};
const failedValidationRows = [];
for (const row of validation.rows.slice(1)) {
  const result = String(row[validation.idx["结果"]] ?? "");
  validationCounts[result] = (validationCounts[result] ?? 0) + 1;
  if (result !== "PASS") failedValidationRows.push(row);
}

const oldPhraseScan = await workbook.inspect({
  kind: "match",
  searchTerm: "Thickened Barrel-and-Sleeve Construction|Secure Crimp Hold|0.75 mm² Metric Reference|metric conversion reference",
  options: { useRegex: true, maxResults: 200 },
  summary: "removed phrase scan",
});

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "formula error scan",
});

const aba = data(workbook, "卖家精灵ABA");
const speakerAba = aba.rows.slice(1)
  .map((row) => Object.fromEntries(aba.header.map((field, col) => [field, row[col]])))
  .filter((row) => String(row["关键词"] ?? "").toLowerCase() === "speaker connectors");

const candidate = data(workbook, "Highlights候选池证据");
const speakerCandidate = candidate.rows.slice(1)
  .map((row) => Object.fromEntries(candidate.header.map((field, col) => [field, row[col]])))
  .filter((row) => String(row["候选短语"] ?? "").toLowerCase() === "speaker connectors");

console.log(JSON.stringify({
  rowCount: rows.length,
  failures,
  parentSummary,
  validationCounts,
  failedValidationCount: failedValidationRows.length,
  oldPhraseScan: oldPhraseScan.ndjson,
  formulaErrors: formulaErrors.ndjson,
  sourceFormulaCounts: formulaCounts(source),
  outputFormulaCounts: formulaCounts(workbook),
  speakerAba,
  speakerCandidate,
}, null, 2));
