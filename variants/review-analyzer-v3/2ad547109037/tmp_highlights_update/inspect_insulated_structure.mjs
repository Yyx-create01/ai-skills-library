import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs/promises";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const keywordSource = "C:/Users/Administrator/Desktop/项目文件/卖家精灵_ASIN流量词_原始数据.json";

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheetNames = workbook.worksheets.items.map((sheet) => sheet.name);
console.log("SHEETS");
console.log(JSON.stringify(sheetNames, null, 2));

const targets = [
  "子ASIN最终文案",
  "Highlights最终排序",
  "父体优化逻辑",
  "Highlights细场景证据",
  "Highlights候选池证据",
  "校验与风险",
  "卖家精灵ABA",
];

for (const name of targets) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  console.log(`SHEET:${name}`);
  console.log(JSON.stringify({ header: rows[0], rows: rows.slice(1) }, null, 2));
}

const raw = JSON.parse(await fs.readFile(keywordSource, "utf8"));
const matches = [];

function walk(node, path = []) {
  if (!node || typeof node !== "object") return;
  if (Array.isArray(node)) {
    node.forEach((value, index) => walk(value, [...path, index]));
    return;
  }
  const keyword = String(node.keyword ?? node.searchTerm ?? node.searchTerms ?? "").trim().toLowerCase();
  if (keyword === "speaker connectors") {
    matches.push({
      keyword,
      searchesRank: node.searchesRank ?? node.searchRank ?? node.abaRank ?? null,
      trafficPercentage: node.trafficPercentage ?? node.trafficShare ?? null,
      asin: path.length >= 2 && path[0] === "results" ? path[1] : null,
      path,
      node,
    });
  }
  for (const [key, value] of Object.entries(node)) walk(value, [...path, key]);
}

walk(raw);
console.log("SPEAKER_CONNECTORS");
console.log(JSON.stringify(matches, null, 2));
