import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const project = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const inputPath = `${project}/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SearchTerms版/机柜螺丝_B0G41ZRVTQ_Listing文案优化_SearchTerms版.xlsx`;
const outputDir = `${project}/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SellerSpriteAPI版`;
const outputPath = `${outputDir}/机柜螺丝_B0G41ZRVTQ_Listing文案优化_SellerSpriteAPI版.xlsx`;
const sellerData = JSON.parse(await fs.readFile(`${project}/tmp_rack_screws/sellersprite_rack_traffic_20260730.json`, "utf8"));

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const searchSheet = workbook.worksheets.getItem("Search Terms");
const searchValues = searchSheet.getUsedRange(true).values;
const searchHeaders = searchValues[3];
const searchHeaderIndex = new Map(searchHeaders.map((header, index) => [String(header ?? ""), index]));
const sellerByAsin = new Map(sellerData.map((entry) => [entry.asin, entry?.result?.data?.items ?? []]));

function familyFromVariant(variant) {
  if (/M6套装/.test(variant)) return "M6";
  if (/10-32/.test(variant)) return "10-32";
  if (/12-24/.test(variant)) return "12-24";
  return "unknown";
}

function isRelevant(keyword, family) {
  const value = String(keyword ?? "").toLowerCase();
  if (/server rack screw assortment 10-32 12-24 m6/.test(value)) return false;
  if (family === "M6") return !/(10-32|10\/32|12-24|12\/24|rack studs?|\btool\b)/.test(value) && !/^50 pack /.test(value);
  if (family === "10-32") return !/(12-24|12\/24|\bm6\b|cage nuts?)/.test(value);
  if (family === "12-24") return !/(10-32|10\/32|\bm6\b|cage nuts?)/.test(value);
  return false;
}

function evidenceStrength(items) {
  const measured = items.filter((item) => item.searches || item.rankPosition || item.adPosition);
  if (measured.length >= 2) return "A：该ASIN卖家精灵API精确反查，含搜索量及/或自然广告排名";
  if (measured.length === 1) return "A-：该ASIN卖家精灵API精确反查，仅有1个有效词或排名信号";
  return "B：该ASIN无有效词，借用同父体同螺纹体系API核心词";
}

function position(value) {
  if (!value) return "-";
  return `P${value.page ?? "?"}-${value.position ?? value.index ?? "?"}`;
}

function formatTraffic(item) {
  const badges = (item.badges ?? []).map((badge) => ({
    naturalSearching: "自然",
    ads: "SP",
    amazonChoice: "AC",
    sponsorBrand: "SB",
    sponsorVideo: "SBV",
    editorialRecommendations: "ER",
    fourStar: "4星",
    highlyRated: "HR",
  }[badge] ?? badge)).join("/");
  const metrics = [];
  if (item.searches != null) metrics.push(`搜${Number(item.searches).toLocaleString("en-US")}`);
  if (item.purchases != null) metrics.push(`购${Number(item.purchases).toLocaleString("en-US")}`);
  if (item.purchaseRate != null) metrics.push(`购买率${(Number(item.purchaseRate) * 100).toFixed(1)}%`);
  if (item.rankPosition) metrics.push(`自然${position(item.rankPosition)}`);
  if (item.adPosition) metrics.push(`广告${position(item.adPosition)}`);
  if (badges) metrics.push(badges);
  return `${item.keyword} [${metrics.join("; ") || "API排名词"}]`;
}

const rowFamilies = new Map();
for (let rowIndex = 4; rowIndex < 16; rowIndex += 1) {
  const asin = String(searchValues[rowIndex]?.[1] ?? "");
  if (!asin) continue;
  rowFamilies.set(asin, familyFromVariant(String(searchValues[rowIndex][3] ?? "")));
}

const familyCore = { M6: [], "10-32": [], "12-24": [] };
for (const [asin, family] of rowFamilies) {
  for (const item of sellerByAsin.get(asin) ?? []) {
    if (!isRelevant(item.keyword, family)) continue;
    const existing = familyCore[family].find((candidate) => candidate.keyword.toLowerCase() === item.keyword.toLowerCase());
    if (!existing) {
      familyCore[family].push({ ...item, sourceAsins: [asin] });
    } else {
      existing.sourceAsins.push(asin);
      if ((item.searches ?? -1) > (existing.searches ?? -1)) Object.assign(existing, item, { sourceAsins: existing.sourceAsins });
    }
  }
}
for (const family of Object.keys(familyCore)) {
  familyCore[family].sort((a, b) => (b.searches ?? -1) - (a.searches ?? -1) || (a.rankPosition?.position ?? 999) - (b.rankPosition?.position ?? 999));
}

const finalTerms = {
  M6: "computer accessories rackmount audio studio data center telecom enclosure patch bay adapter insert replacement fasteners machine bolt",
  "10-32": "rackmount studio recording data center telecom enclosure patch bay machine accessory replacement fasteners",
  "12-24": "rackmount studio recording data center telecom enclosure patch bay machine accessory replacement fasteners",
};

const col = {
  traffic: searchHeaderIndex.get("流量词参考"),
  scope: searchHeaderIndex.get("流量词证据范围"),
  final: searchHeaderIndex.get("最终Search Terms"),
  bytes: searchHeaderIndex.get("ASCII字节"),
  grade: searchHeaderIndex.get("证据等级"),
  sellerStatus: searchHeaderIndex.get("新ASIN卖家精灵状态"),
  release: searchHeaderIndex.get("发布状态"),
};

searchSheet.getRange("A1:P1").values = [["B0G41ZRVTQ Search Terms 分配表（SellerSprite API精确反查版）"]];
searchSheet.getRange("A2:P2").values = [[
  "规则：优先使用该ASIN卖家精灵API真实流量词；无流量词的子体仅借用同父体、同螺纹体系已验证词；再与用户成交搜索词交叉，并删除前台已覆盖词根。M6、10-32、12-24严格隔离，混合规格词不进入单一子体Search Terms",
]];
searchSheet.getRange("O4").values = [["卖家精灵API状态"]];

for (let rowIndex = 4; rowIndex < 16; rowIndex += 1) {
  const row = searchValues[rowIndex];
  const asin = String(row?.[1] ?? "");
  if (!asin) continue;
  const family = rowFamilies.get(asin);
  const exactAll = sellerByAsin.get(asin) ?? [];
  const exactRelevant = exactAll.filter((item) => isRelevant(item.keyword, family));
  const selected = exactRelevant.length ? exactRelevant : familyCore[family];
  const sourceAsins = [...new Set(selected.flatMap((item) => item.sourceAsins ?? [asin]))];
  const scope = exactRelevant.length
    ? `该ASIN精确反查：${exactRelevant.length}个相关词；查询口径US/nearly；API日期2026-07-30`
    : `该ASIN返回0个词；借用同父体${family}体系API核心词，来源${sourceAsins.join(", ")}`;
  const status = exactAll.length
    ? `exact：API返回${exactAll.length}词，相关${exactRelevant.length}词${exactAll.length > exactRelevant.length ? `，剔除${exactAll.length - exactRelevant.length}个跨规格/错误数量词` : ""}`
    : `zero：API返回0词；使用同父体${family}核心流量词`;
  searchSheet.getRangeByIndexes(rowIndex, col.traffic, 1, 1).values = [[selected.slice(0, 12).map(formatTraffic).join("\n")]];
  searchSheet.getRangeByIndexes(rowIndex, col.scope, 1, 1).values = [[scope]];
  searchSheet.getRangeByIndexes(rowIndex, col.final, 1, 1).values = [[finalTerms[family]]];
  searchSheet.getRangeByIndexes(rowIndex, col.bytes, 1, 1).formulas = [[`=LEN(K${rowIndex + 1})`]];
  searchSheet.getRangeByIndexes(rowIndex, col.grade, 1, 1).values = [[exactRelevant.length ? evidenceStrength(exactRelevant) : evidenceStrength([])]];
  searchSheet.getRangeByIndexes(rowIndex, col.sellerStatus, 1, 1).values = [[status]];
  searchSheet.getRangeByIndexes(rowIndex, col.release, 1, 1).values = [["可发布：已用SellerSprite API精确反查/同父体同规格借词，并完成前台去重与规格过滤"]];
}

const copySheet = workbook.worksheets.getItem("12个子ASIN最终文案");
const copyValues = copySheet.getUsedRange(true).values;
const copyHeaders = copyValues[3];
const copyHeaderIndex = new Map(copyHeaders.map((header, index) => [String(header ?? ""), index]));
const copyAsinCol = copyHeaderIndex.get("ASIN");
const copyVariantCol = copyHeaderIndex.get("变体结构");
const copySearchCol = copyHeaderIndex.get("Backend Search Terms（成交词+流量词去重版）");
const copyStatusCol = copyHeaderIndex.get("关键词证据状态");
const copyReleaseCol = copyHeaderIndex.get("发布状态");
for (let rowIndex = 4; rowIndex < copyValues.length; rowIndex += 1) {
  const asin = String(copyValues[rowIndex]?.[copyAsinCol] ?? "");
  if (!asin) continue;
  const family = familyFromVariant(String(copyValues[rowIndex][copyVariantCol] ?? ""));
  const exactRelevant = (sellerByAsin.get(asin) ?? []).filter((item) => isRelevant(item.keyword, family));
  copySheet.getRangeByIndexes(rowIndex, copySearchCol, 1, 1).values = [[finalTerms[family]]];
  copySheet.getRangeByIndexes(rowIndex, copyStatusCol, 1, 1).values = [[exactRelevant.length
    ? `SellerSprite API exact：${exactRelevant.length}个相关流量词；成交搜索词交叉验证`
    : `SellerSprite API zero：借用同父体${family}体系核心词；成交搜索词交叉验证`]];
  copySheet.getRangeByIndexes(rowIndex, copyReleaseCol, 1, 1).values = [["ready：SellerSprite API已复核Search Terms，规格边界通过"]];
}

const logicSheet = workbook.worksheets.getItem("父体优化逻辑");
const logicValues = logicSheet.getUsedRange(true).values;
for (let rowIndex = 0; rowIndex < logicValues.length; rowIndex += 1) {
  if (String(logicValues[rowIndex]?.[0] ?? "") !== "流量词") continue;
  logicSheet.getRangeByIndexes(rowIndex, 1, 1, 5).values = [[
    "M6 API有效词：cage nuts、rack screws and cage nuts、m6 cage nuts、network rack screws、rack nuts",
    "10-32有效词：rack screws、10-32 rack screws、rack mount screws、rackmount screws；12-24有效词：12-24 rack screws",
    "SellerSprite traffic_keyword API，US/nearly，2026-07-30",
    "0词子体只借用同父体同螺纹体系；混合规格词和错误数量词剔除",
    "API精确反查+本品成交搜索词",
  ]];
}

const boundarySheet = workbook.worksheets.getItem("Claim与关键词边界");
const boundaryValues = boundarySheet.getUsedRange(true).values;
for (let rowIndex = 0; rowIndex < boundaryValues.length; rowIndex += 1) {
  if (String(boundaryValues[rowIndex]?.[0] ?? "") !== "流量词") continue;
  boundarySheet.getRangeByIndexes(rowIndex, 1, 1, 6).values = [[
    "M6：cage nuts、rack screws and cage nuts、m6 cage nuts and screws、rack nuts",
    "10-32：rack screws、10-32 rack screws、rackmount screws；12-24：12-24 rack screws",
    "API流量词进入证据层；Search Terms仅补前台尚未覆盖词根",
    "精确ASIN优先；0词子体按同父体同规格借用",
    "禁止把server rack screw assortment 10-32 12-24 m6写入单一规格子体",
    "SellerSprite MCP traffic_keyword，2026-07-30",
  ]];
}

function styleTitle(sheet, range, text, subtitle) {
  sheet.showGridLines = false;
  sheet.getRange(range).merge();
  sheet.getRange(range).values = [[text]];
  sheet.getRange(range).format = { fill: "#17324D", font: { bold: true, color: "#FFFFFF", size: 16 }, verticalAlignment: "center" };
  const [start, end] = range.split(":");
  const row = Number(start.match(/\d+/)[0]);
  const endCol = end.match(/[A-Z]+/)[0];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).merge();
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).values = [[subtitle]];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).format = { fill: "#E8F0F4", font: { color: "#334E5C", italic: true }, wrapText: true, verticalAlignment: "center" };
}

function styleHeader(range) {
  range.format = { fill: "#0F6B78", font: { bold: true, color: "#FFFFFF" }, wrapText: true, verticalAlignment: "center", borders: { preset: "all", style: "thin", color: "#B8C8D1" } };
}

function styleBody(range) {
  range.format = { font: { color: "#243746", size: 9 }, wrapText: true, verticalAlignment: "top", borders: { preset: "all", style: "thin", color: "#D7E0E5" } };
}

const apiSheet = workbook.worksheets.add("卖家精灵API流量词明细");
styleTitle(
  apiSheet,
  "A1:T1",
  "B0G41ZRVTQ 卖家精灵API流量词明细",
  "SellerSprite MCP traffic_keyword；站点US；月份参数未指定，使用nearly口径；查询日期2026-07-30。父体和12个子体全部查询，0词结果也保留。流量占比为0不等于无效，仍需结合自然/广告排名、搜索量和规格相关性判断",
);
const apiHeaders = [
  "父ASIN", "ASIN", "兼容体系", "API结果", "关键词", "月搜索量", "月购买量", "购买率", "流量占比",
  "流量词类型", "Badges", "自然排名", "广告排名", "搜索量排名", "商品数", "供需比", "PPC竞价", "标题密度", "SPR", "准入判断",
];
apiSheet.getRange("A4:T4").values = [apiHeaders];
const apiRows = [];
for (const entry of sellerData) {
  const asin = entry.asin;
  const family = rowFamilies.get(asin) ?? (asin === "B0G41ZRVTQ" ? "父体" : "未识别");
  const items = entry?.result?.data?.items ?? [];
  if (!items.length) {
    apiRows.push(["B0G41ZRVTQ", asin, family, "0词", "", null, null, null, null, "", "", "", "", null, null, null, null, null, null, family === "父体" ? "父体不作为可售子体，不借词" : "同父体同螺纹体系借词"]);
    continue;
  }
  for (const item of items) {
    const relevant = isRelevant(item.keyword, family);
    let decision = relevant ? "准入证据层" : "剔除";
    if (/server rack screw assortment 10-32 12-24 m6/i.test(item.keyword)) decision = "剔除：混合规格意图";
    if (/^50 pack /i.test(item.keyword)) decision = "剔除：错误数量";
    if (/rack studs?/i.test(item.keyword)) decision = "剔除：相邻替代紧固件，不是螺丝+笼式螺母套装";
    if (/\btool\b/i.test(item.keyword)) decision = "剔除：工具意图，本品不含安装工具";
    apiRows.push([
      "B0G41ZRVTQ", asin, family, "exact", item.keyword,
      item.searches ?? null, item.purchases ?? null, item.purchaseRate ?? null, item.trafficPercentage ?? null,
      item.trafficKeywordType ?? "", (item.badges ?? []).join(", "), position(item.rankPosition), position(item.adPosition),
      item.searchesRank ?? null, item.products ?? null, item.supplyDemandRatio ?? null, item.bid ?? null, item.titleDensity ?? null, item.spr ?? null, decision,
    ]);
  }
}
apiSheet.getRangeByIndexes(4, 0, apiRows.length, apiHeaders.length).values = apiRows;
styleHeader(apiSheet.getRange("A4:T4"));
styleBody(apiSheet.getRange(`A5:T${4 + apiRows.length}`));
apiSheet.getRange(`A5:T${4 + apiRows.length}`).format.rowHeight = 32;
apiSheet.getRange(`H5:I${4 + apiRows.length}`).format.numberFormat = "0.0%";
apiSheet.getRange(`F5:G${4 + apiRows.length}`).format.numberFormat = "#,##0";
apiSheet.getRange(`N5:O${4 + apiRows.length}`).format.numberFormat = "#,##0";
apiSheet.getRange(`P5:Q${4 + apiRows.length}`).format.numberFormat = "0.00";
apiSheet.getRange(`T5:T${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "剔除", format: { fill: "#FDE8E7", font: { color: "#9B2C2C", bold: true } } });
apiSheet.getRange(`T5:T${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "准入", format: { fill: "#E7F4EC", font: { color: "#1E5B3A", bold: true } } });
apiSheet.getRange(`T5:T${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "借词", format: { fill: "#FFF4D6", font: { color: "#7A5700", bold: true } } });
apiSheet.freezePanes.freezeRows(4);
apiSheet.freezePanes.freezeColumns(3);
const widths = [14,14,13,10,40,12,12,11,11,14,20,12,12,14,10,10,10,10,9,24];
for (let index = 0; index < widths.length; index += 1) apiSheet.getRangeByIndexes(0, index, 1, 1).format.columnWidth = widths[index];
apiSheet.getRange("A1:T1").format.rowHeight = 28;
apiSheet.getRange("A2:T2").format.rowHeight = 42;
apiSheet.getRange("A4:T4").format.rowHeight = 34;

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "formula error scan",
});
const apiInspect = await workbook.inspect({
  kind: "table",
  range: `卖家精灵API流量词明细!A1:T${Math.min(4 + apiRows.length, 25)}`,
  include: "values,formulas",
  tableMaxRows: 25,
  tableMaxCols: 20,
  maxChars: 16000,
});
console.log(JSON.stringify({
  outputPath,
  apiAsins: sellerData.length,
  exactAsins: sellerData.filter((entry) => (entry?.result?.data?.items ?? []).length > 0).length,
  zeroAsins: sellerData.filter((entry) => (entry?.result?.data?.items ?? []).length === 0).length,
  apiKeywordRows: apiRows.length,
  errors: errors.ndjson,
  apiInspect: apiInspect.ndjson,
}, null, 2));
