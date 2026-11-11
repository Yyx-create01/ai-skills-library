import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "C:/Users/Administrator/Desktop/项目文件";
const project = `${root}/review-analyzer-v3`;
const parent = "B0G41ZRVTQ";

const alexaRaw = JSON.parse(await fs.readFile(`${project}/tmp_heat_shrink_decision_matrix/feishu_alexa_raw.json`, "utf8"));
const alexaRows = alexaRaw.filter((row) => String(row["父ASIN"] ?? "").includes(parent));
const alexaByAsin = new Map(alexaRows.map((row) => [String(row.ASIN ?? ""), row]));
const childAsins = new Set(alexaRows.map((row) => String(row.ASIN ?? "")));

const listingRaw = JSON.parse(await fs.readFile(`${project}/data/feishu_listing_raw.json`, "utf8"));
const listingRows = listingRaw
  .map((record) => record.fields ?? record)
  .filter((row) => childAsins.has(String(row.ASIN ?? "")));

function plain(value) {
  if (Array.isArray(value)) return value.map((item) => item?.text ?? item).join("; ");
  return value ?? "";
}

function compactListing(row) {
  const qa = alexaByAsin.get(String(row.ASIN ?? "")) ?? {};
  return {
    asin: row.ASIN,
    parent: plain(row["父ASIN"]),
    brand: plain(row["品牌"]),
    productName: plain(row["品名"]),
    category: plain(row["品类"]),
    rating: row["评分"] ?? row["星级"] ?? "",
    reviewCount: row["评论数"] ?? "",
    title: row["标题"] ?? row.Title ?? "",
    bullet1: row["五点1"] ?? "",
    bullet2: row["五点2"] ?? "",
    bullet3: row["五点3"] ?? "",
    bullet4: row["五点4"] ?? "",
    bullet5: row["五点5"] ?? "",
    mainImage: row["主图URL"] ?? "",
    qa: [qa["问题1"], qa["问题2"], qa["问题3"], qa["问题4"], qa["问题5"]].filter(Boolean),
  };
}

async function extractWorkbook(path) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
  const output = [];
  for (const sheet of workbook.worksheets.items) {
    const values = sheet.getUsedRange()?.values ?? [];
    if (!values.length) continue;
    const matches = values.filter((row) => row.some((value) => String(value ?? "").includes(parent) || childAsins.has(String(value ?? ""))));
    if (matches.length) output.push({ sheet: sheet.name, headers: values[0], matches });
  }
  return output;
}

const keywordFiles = [
  `${root}/产品listing优化_各ASIN十大核心用户搜索词.xlsx`,
  `${root}/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx`,
];

const keywordEvidence = [];
for (const path of keywordFiles) {
  keywordEvidence.push({ path, sheets: await extractWorkbook(path) });
}

const result = {
  parent,
  listingCount: listingRows.length,
  alexaCount: alexaRows.length,
  listings: listingRows.map(compactListing),
  keywordEvidence,
};

await fs.writeFile(`${project}/tmp_rack_screws/rack_parent_evidence.json`, JSON.stringify(result, null, 2), "utf8");
console.log(JSON.stringify({
  parent,
  listingCount: result.listingCount,
  alexaCount: result.alexaCount,
  asins: result.listings.map((row) => row.asin),
  keywordMatches: keywordEvidence.map((item) => ({ path: item.path, sheets: item.sheets.map((sheet) => ({ name: sheet.sheet, rows: sheet.matches.length })) })),
}, null, 2));
