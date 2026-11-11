import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const workbookPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const sheetStats = workbook.worksheets.items.map((sheet) => {
  const values = sheet.getUsedRange().values;
  return { name: sheet.name, rows: values.length, cols: values[0]?.length ?? 0 };
});

const summaryValues = workbook.worksheets.getItem("22父体决策总览").getUsedRange().values;
const summaryHeaders = summaryValues[3];
const sIdx = Object.fromEntries(summaryHeaders.map((name, index) => [name, index]));
const summaryData = summaryValues.slice(4);
const transferDirectViolations = summaryData.filter((row) => row[sIdx["分析状态"]] !== "direct_deep_voc" && Number(row[sIdx["直接评论"]] ?? 0) > 0);
const summaryByUnit = new Map(summaryData.map((row) => [`${row[sIdx["父ASIN"]]}|${row[sIdx["品类"]]}`, row]));

const detailValues = workbook.worksheets.getItem("决策问题证据明细").getUsedRange().values;
const detailHeaders = detailValues[3];
const dIdx = Object.fromEntries(detailHeaders.map((name, index) => [name, index]));
const detailData = detailValues.slice(4);
const formulaConsistency = detailData.filter((row) => {
  const base = Number(row[dIdx["基础排序键"]] ?? NaN);
  const diff = Number(row[dIdx["差异加权"]] ?? NaN);
  const finalKey = Number(row[dIdx["最终排序键"]] ?? NaN);
  return !Number.isFinite(base) || !Number.isFinite(diff) || !Number.isFinite(finalKey) || finalKey !== base * 10 + (2 - diff);
});
const badTiers = detailData.filter((row) => !["P0", "P1", "P2"].includes(String(row[dIdx["决策等级"]] ?? "")));
const badEvidence = detailData.filter((row) => !["A", "B", "C", "D"].includes(String(row[dIdx["证据等级"]] ?? "")));
const bhtMatingMislabels = detailData.filter((row) => row[dIdx["品类"]] === "袋装BHT" && row[dIdx["问题ID"]] === "mating_fit" && /Mating|Male|Female|Quick Disconnect/i.test(String(row[dIdx["产品回应/候选短语"]] ?? "")));
const packagingResponseMislabels = detailData.filter((row) => ["packaging_count", "housing_breakage"].includes(row[dIdx["问题ID"]]) && /Translucent Tubing/i.test(String(row[dIdx["产品回应/候选短语"]] ?? "")));

const criticalSemanticChecks = [
  {
    name: "盒装铲型父体首位不得使用公母配对专属表达",
    pass: !/Male and Female/i.test(String(summaryByUnit.get("B09N6P4XKR|盒装铲型热缩")?.[sIdx["Highlights首位可写信息单元"]] ?? "")),
  },
  {
    name: "瓶装铲型父体首位不得使用公母配对专属表达",
    pass: !/Male and Female/i.test(String(summaryByUnit.get("B0CQWXBX24|瓶装铲型热缩")?.[sIdx["Highlights首位可写信息单元"]] ?? "")),
  },
  {
    name: "瓶装圆形厚度必须保留为子体变量",
    pass: /0\.7 mm/.test(String(summaryByUnit.get("B0CRP8F68N|瓶装圆形热缩")?.[sIdx["子体专属事实/变量"]] ?? "")) && /1\.0 mm/.test(String(summaryByUnit.get("B0CRP8F68N|瓶装圆形热缩")?.[sIdx["子体专属事实/变量"]] ?? "")),
  },
  {
    name: "盒装铲型性别必须保留为子体变量",
    pass: /Female/.test(String(summaryByUnit.get("B09N6P4XKR|盒装铲型热缩")?.[sIdx["子体专属事实/变量"]] ?? "")) && /Male\/Female/.test(String(summaryByUnit.get("B09N6P4XKR|盒装铲型热缩")?.[sIdx["子体专属事实/变量"]] ?? "")),
  },
];

const formulaErrorCells = [];
for (const sheet of workbook.worksheets.items) {
  const values = sheet.getUsedRange().values;
  values.forEach((row, rowIndex) => row.forEach((value, colIndex) => {
    if (typeof value === "string" && /^#(REF!|DIV\/0!|VALUE!|NAME\?|N\/A)$/.test(value)) {
      formulaErrorCells.push({ sheet: sheet.name, row: rowIndex + 1, col: colIndex + 1, value });
    }
  }));
}

console.log(JSON.stringify({
  workbookPath,
  sheetStats,
  summaryRows: summaryData.length,
  detailRows: detailData.length,
  transferDirectViolationCount: transferDirectViolations.length,
  formulaConsistencyFailures: formulaConsistency.length,
  badTierCount: badTiers.length,
  badEvidenceCount: badEvidence.length,
  bhtMatingMislabelCount: bhtMatingMislabels.length,
  packagingResponseMislabelCount: packagingResponseMislabels.length,
  criticalSemanticChecks,
  criticalSemanticFailureCount: criticalSemanticChecks.filter((item) => !item.pass).length,
  formulaErrorCount: formulaErrorCells.length,
  formulaErrorCells: formulaErrorCells.slice(0, 20),
  summarySample: summaryData.slice(0, 5).map((row) => ({
    parent: row[sIdx["父ASIN"]],
    category: row[sIdx["品类"]],
    topDecision: row[sIdx["最高决策问题"]],
    leadUnit: row[sIdx["Highlights首位可写信息单元"]],
    reason: row[sIdx["为何采用/为何不直接写最高问题"]],
  })),
}, null, 2));
