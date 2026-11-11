import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_listing文案优化_买家优先重生成版_20260727/接线工具套装_Listing文案总表_买家优先重生成版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = workbook.worksheets.getItem("子ASIN最终文案");
const rows = sheet.getRange("A4:Q8").values;
const qaValues = workbook.worksheets.getItem("校验与风险").getRange("A3:L8").values;

const validation = rows.map((row) => {
  const bullets = row.slice(8, 13).map((value) => String(value ?? ""));
  const title = String(row[4] ?? "");
  const highlights = String(row[6] ?? "");
  return {
    parent: row[0],
    asin: row[1],
    sku: row[2],
    titleLength: title.length,
    titlePass: title.length <= 75,
    highlightsLength: highlights.length,
    highlightsPass: highlights.length <= 125,
    bulletLengths: bullets.map((text) => text.length),
    bulletsPass: bullets.every((text) => text.length >= 10 && text.length <= 255),
    noEndingPunctuation: bullets.every((text) => !/[.!?;:]$/.test(text)),
    exactHighlights: highlights,
  };
});

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});

console.log(JSON.stringify({ validation, qaValues, formulaErrors: errors.ndjson }, null, 2));
