import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs/promises";

const workbookPath = "C:/Users/Administrator/Desktop/项目文件/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx";
const jsonPath = "C:/Users/Administrator/Desktop/项目文件/卖家精灵_ASIN流量词_原始数据.json";
const targets = new Set([
  "B09HH87DWD",
  "B0G5YBD34P",
  "B0G5YXFMYZ",
  "B0GYML6FBC",
  "B0GYMWK1MZ",
  "B096ZLD166",
  "B099W4FVRB",
  "B0BZC9JLFT",
  "B0DNT8DSRF",
]);

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
console.log("SHEETS");
console.log(JSON.stringify(workbook.worksheets.items.map((sheet) => sheet.name), null, 2));

for (const sheet of workbook.worksheets.items) {
  const rows = sheet.getUsedRange().values;
  const matches = rows.filter((row) => row.some((value) => targets.has(String(value ?? "").trim())));
  if (!matches.length) continue;
  console.log(`SHEET:${sheet.name}`);
  console.log(JSON.stringify({ header: rows[0], matches }, null, 2));
}

const raw = JSON.parse(await fs.readFile(jsonPath, "utf8"));
const results = raw.results ?? raw;
const keywordOutput = {};
for (const asin of targets) {
  const entry = results[asin];
  if (!entry) continue;
  const items = entry?.data?.items ?? entry?.items ?? [];
  keywordOutput[asin] = items.map((item) => ({
    keyword: item.keyword,
    searches: item.searches,
    purchases: item.purchases,
    purchaseRate: item.purchaseRate,
    searchesRank: item.searchesRank,
    trafficPercentage: item.trafficPercentage,
    trafficKeywordType: item.trafficKeywordType,
    conversionKeywordType: item.conversionKeywordType,
    rankPosition: item.rankPosition,
    adPosition: item.adPosition,
  }));
}
console.log("RAW_KEYWORDS");
console.log(JSON.stringify(keywordOutput, null, 2));
