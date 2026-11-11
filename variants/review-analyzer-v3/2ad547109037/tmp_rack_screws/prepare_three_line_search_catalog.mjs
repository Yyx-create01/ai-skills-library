import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const outputPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_rack_screws/three_line_search_catalog.json";
const top10Path = "C:/Users/Administrator/Desktop/项目文件/产品listing优化_各ASIN十大核心用户搜索词.xlsx";
const sellerPath = "C:/Users/Administrator/Desktop/项目文件/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx";
const listingConfigs = [
  {
    line: "热缩接线端子",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx",
    sheet: "113个子ASIN最终文案",
  },
  {
    line: "绝缘接线端子",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_买家优先重生成版_20260727/绝缘接线端子_Listing文案总表_买家优先重生成版.xlsx",
    sheet: "子ASIN最终文案",
  },
  {
    line: "接线工具套装",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_Listing文案优化_父体VOC初版_20260727/接线工具套装_Listing文案总表_父体VOC初版.xlsx",
    sheet: "子ASIN文案初版",
  },
];

function rowsFromSheet(sheet, requiredHeaders = ["ASIN", "父ASIN"]) {
  const values = sheet.getUsedRange(true).values;
  const headerIndex = values.findIndex((row) => requiredHeaders.every((header) => row.includes(header)));
  if (headerIndex < 0) throw new Error(`Header row not found in ${sheet.name}`);
  const headers = values[headerIndex].map((value) => String(value || "").trim());
  return values.slice(headerIndex + 1)
    .filter((row) => row[headers.indexOf("ASIN")])
    .map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]])));
}

function first(record, names) {
  for (const name of names) {
    if (record[name] != null && String(record[name]).trim()) return record[name];
  }
  return "";
}

const listingByAsin = new Map();
for (const config of listingConfigs) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(config.path));
  const records = rowsFromSheet(workbook.worksheets.getItem(config.sheet));
  for (const record of records) {
    listingByAsin.set(String(record.ASIN), {
      line: config.line,
      sourceWorkbook: config.path,
      parentAsin: String(record["父ASIN"] || ""),
      asin: String(record.ASIN || ""),
      sku: String(record.SKU || ""),
      store: String(record["店铺"] || ""),
      name: String(first(record, ["品名", "子体事实"]) || ""),
      category: String(first(record, ["品类", "产品线"]) || (config.line === "接线工具套装" ? (/Open Barrel/i.test(String(first(record, ["Title", "新标题"]))) ? "开放式端子工具套装" : "热缩端子工具套装") : "")),
      brand: String(record["品牌"] || "haisstronica"),
      title: String(first(record, ["Title", "新标题"]) || ""),
      highlights: String(first(record, ["Item Highlights", "新亮点", "Highlights"]) || ""),
      bullets: [1, 2, 3, 4, 5].map((index) => String(record[`Bullet ${index}`] || "")),
      description: String(first(record, ["Product Description", "产品描述"]) || ""),
      currentBackend: String(first(record, ["Backend Search Terms", "Search Terms"]) || ""),
    });
  }
}

const topWorkbook = await SpreadsheetFile.importXlsx(await FileBlob.load(top10Path));
const topRecords = rowsFromSheet(topWorkbook.worksheets.getItem("ASIN核心词"));
const topByAsin = new Map(topRecords.map((record) => [String(record.ASIN), record]));

const sellerWorkbook = await SpreadsheetFile.importXlsx(await FileBlob.load(sellerPath));
const trafficRecords = rowsFromSheet(sellerWorkbook.worksheets.getItem("卖家精灵流量词Top30"), ["ASIN", "关键词"]);
const matrixRecords = rowsFromSheet(sellerWorkbook.worksheets.getItem("关键词交叉矩阵"), ["ASIN", "关键词"]);
const excludedRecords = rowsFromSheet(sellerWorkbook.worksheets.getItem("剔除词"), ["ASIN", "关键词"]);

const grouped = (records) => {
  const map = new Map();
  for (const record of records) {
    const asin = String(record.ASIN || "");
    if (!map.has(asin)) map.set(asin, []);
    map.get(asin).push(record);
  }
  return map;
};

const trafficByAsin = grouped(trafficRecords);
const matrixByAsin = grouped(matrixRecords);
const excludedByAsin = grouped(excludedRecords);

const catalog = [];
for (const listing of listingByAsin.values()) {
  const top = topByAsin.get(listing.asin) || {};
  const coreTerms = Array.from({ length: 10 }, (_, index) => String(top[`核心用户搜索词${index + 1}`] || "").trim()).filter(Boolean);
  catalog.push({
    ...listing,
    adDataStatus: String(top["广告数据状态"] || ""),
    adSourceAsin: String(top["借用来源ASIN"] || ""),
    top10: coreTerms,
    historicalTraffic: (trafficByAsin.get(listing.asin) || []).map((record) => ({
      rank: Number(record["排名"] || 0),
      keyword: String(record["关键词"] || ""),
      keywordCn: String(record["中文"] || ""),
      trafficPercentage: record["流量占比"],
      searches: record["月搜索量"],
      purchases: record["月购买量"],
      purchaseRate: record["购买率"],
      naturalRank: record["自然排名"],
      adRank: record["广告排名"],
    })),
    historicalMatrix: (matrixByAsin.get(listing.asin) || []).map((record) => ({
      keyword: String(record["关键词"] || ""),
      category: String(record["分类"] || ""),
      action: String(record["建议动作"] || ""),
      risk: String(record["属性风险"] || ""),
      score: record["综合优先分"],
      sellerRank: record["卖家精灵排名"],
      trafficPercentage: record["流量占比"],
      searches: record["月搜索量"],
    })),
    historicalExcluded: (excludedByAsin.get(listing.asin) || []).map((record) => ({
      keyword: String(record["关键词"] || ""),
      reason: String(record["剔除原因"] || ""),
    })),
  });
}

catalog.sort((a, b) => a.line.localeCompare(b.line, "zh-CN") || a.parentAsin.localeCompare(b.parentAsin) || a.asin.localeCompare(b.asin));
await fs.writeFile(outputPath, JSON.stringify(catalog, null, 2), "utf8");

const counts = Object.fromEntries([...new Set(catalog.map((item) => item.line))].map((line) => [line, catalog.filter((item) => item.line === line).length]));
console.log(JSON.stringify({ outputPath, count: catalog.length, counts, missingTop10: catalog.filter((item) => !item.top10.length).map((item) => item.asin) }, null, 2));
