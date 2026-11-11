import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SellerSpriteAPI版/机柜螺丝_B0G41ZRVTQ_Listing文案优化_SellerSpriteAPI版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));

const searchSheet = workbook.worksheets.getItem("Search Terms");
const searchValues = searchSheet.getRange("A4:P16").values;
const searchHeaders = searchValues[0];
const searchRows = searchValues.slice(1).filter((row) => row[1]);
const asinIndex = searchHeaders.indexOf("ASIN");
const skuIndex = searchHeaders.indexOf("SKU");
const typeIndex = searchHeaders.indexOf("变体");
const finalIndex = searchHeaders.indexOf("最终Search Terms");
const statusIndex = searchHeaders.indexOf("卖家精灵API状态");

const apiSheet = workbook.worksheets.getItem("卖家精灵API流量词明细");
const apiValues = apiSheet.getRange("A4:T40").values;
const apiHeaders = apiValues[0];
const apiRows = apiValues.slice(1).filter((row) => row[1]);
const apiResultIndex = apiHeaders.indexOf("API结果");
const apiAsinIndex = apiHeaders.indexOf("ASIN");
const keywordIndex = apiHeaders.indexOf("关键词");
const decisionIndex = apiHeaders.indexOf("准入判断");

const exactAsins = new Set(apiRows.filter((row) => row[apiResultIndex] === "exact").map((row) => row[apiAsinIndex]));
const zeroAsins = new Set(apiRows.filter((row) => row[apiResultIndex] === "0词").map((row) => row[apiAsinIndex]));
const excluded = apiRows
  .filter((row) => String(row[decisionIndex] || "").startsWith("剔除"))
  .map((row) => ({ asin: row[apiAsinIndex], keyword: row[keywordIndex], decision: row[decisionIndex] }));

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "SellerSprite API workbook formula error scan",
});

console.log(JSON.stringify({
  workbook: path,
  searchTermRows: searchRows.length,
  searchTerms: searchRows.map((row) => ({
    asin: row[asinIndex],
    sku: row[skuIndex],
    variant: row[typeIndex],
    finalSearchTerms: row[finalIndex],
    apiStatus: row[statusIndex],
  })),
  exactAsins: exactAsins.size,
  zeroAsins: zeroAsins.size,
  excluded,
  formulaErrors: formulaErrors.ndjson,
}, null, 2));
