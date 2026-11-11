import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));

function readSheet(name) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  return { rows, header: rows[0], idx: Object.fromEntries(rows[0].map((v, i) => [v, i])) };
}

const finalData = readSheet("子ASIN最终文案");
const sorting = readSheet("Highlights最终排序");
const validations = readSheet("校验与风险");
const sceneEvidence = readSheet("Highlights细场景证据");
const abaEvidence = readSheet("卖家精灵ABA");

const parentSummary = new Map();
const finalRows = [];
for (const row of finalData.rows.slice(1)) {
  const parent = String(row[finalData.idx["父ASIN"]] ?? "");
  const highlight = String(row[finalData.idx["新亮点"]] ?? "");
  const title = String(row[finalData.idx["新标题"]] ?? "");
  const bullets = [1, 2, 3, 4, 5].map((n) => String(row[finalData.idx[`Bullet ${n}`]] ?? ""));
  if (!parentSummary.has(parent)) parentSummary.set(parent, { parent, count: 0, categories: new Set(), highlights: new Set(), firstPhrases: new Set() });
  const item = parentSummary.get(parent);
  item.count += 1;
  item.categories.add(String(row[finalData.idx["品类"]] ?? ""));
  item.highlights.add(highlight);
  item.firstPhrases.add(highlight.split(",")[0]?.trim() ?? "");
  finalRows.push({
    parent,
    asin: row[finalData.idx["ASIN"]],
    sku: row[finalData.idx["SKU"]],
    name: row[finalData.idx["品名"]],
    category: row[finalData.idx["品类"]],
    title,
    titleChars: row[finalData.idx["标题字符数"]],
    highlight,
    highlightChars: row[finalData.idx["亮点字符数"]],
    firstPhrase: highlight.split(",")[0]?.trim() ?? "",
    bullets,
    trafficStatus: row[finalData.idx["广告/流量证据状态"]],
    evidenceBoundary: row[finalData.idx["VOC/事实边界"]],
    change: row[finalData.idx["相对旧版主要变化"]],
    status: row[finalData.idx["发布状态"]],
  });
}

const sortingBySku = new Map();
for (const row of sorting.rows.slice(1)) {
  sortingBySku.set(String(row[sorting.idx["SKU"]] ?? ""), {
    firstFeature: row[sorting.idx["首位产品特性短语"]],
    scene: row[sorting.idx["具体场景短语"]],
    benefit: row[sorting.idx["价值/利益短语"]],
    traffic: row[sorting.idx["流量词"]],
    languageSource: row[sorting.idx["前三类美国市场语言来源"]],
    trafficSource: row[sorting.idx["流量词来源/未准入原因"]],
    factAdmission: row[sorting.idx["事实准入结论"]],
    vocWeight: row[sorting.idx["VOC买家价值权重"]],
    competitorDifference: row[sorting.idx["竞品覆盖与差异结论"]],
    orderCheck: row[sorting.idx["顺序校验"]],
  });
}
for (const item of finalRows) Object.assign(item, sortingBySku.get(String(item.sku)) ?? {});

const validationCounts = {};
const failedValidations = [];
for (const row of validations.rows.slice(1)) {
  const result = String(row[validations.idx["结果"]] ?? "");
  validationCounts[result] = (validationCounts[result] ?? 0) + 1;
  if (result !== "PASS") {
    failedValidations.push({
      asin: row[validations.idx["ASIN"]],
      parent: row[validations.idx["父ASIN"]],
      module: row[validations.idx["模块"]],
      rule: row[validations.idx["规则"]],
      result,
      detail: row[validations.idx["当前值/说明"]],
    });
  }
}

console.log("PARENT_SUMMARY");
console.log(JSON.stringify([...parentSummary.values()].map((item) => ({
  parent: item.parent,
  count: item.count,
  categories: [...item.categories],
  distinctHighlights: item.highlights.size,
  distinctFirstPhrases: item.firstPhrases.size,
  firstPhrases: [...item.firstPhrases],
})), null, 2));

console.log("FINAL_ROWS");
console.log(JSON.stringify(finalRows.map((item) => ({
  parent: item.parent,
  asin: item.asin,
  sku: item.sku,
  name: item.name,
  title: item.title,
  titleChars: item.titleChars,
  highlight: item.highlight,
  highlightChars: item.highlightChars,
  firstPhrase: item.firstPhrase,
  scene: item.scene,
  benefit: item.benefit,
  traffic: item.traffic,
  trafficStatus: item.trafficStatus,
  competitorDifference: item.competitorDifference,
  orderCheck: item.orderCheck,
})), null, 2));

console.log("VALIDATIONS");
console.log(JSON.stringify({ validationCounts, failedValidations }, null, 2));

console.log("SCENE_EVIDENCE");
console.log(JSON.stringify(sceneEvidence.rows.slice(1).map((row) => Object.fromEntries(sceneEvidence.header.map((field, i) => [field, row[i]]))), null, 2));

const finalTrafficTerms = new Set(finalRows.map((item) => String(item.traffic ?? "").toLowerCase()).filter((term) => term && term !== "不准入"));
console.log("ABA_FOR_FINAL_TRAFFIC");
console.log(JSON.stringify(abaEvidence.rows.slice(1).filter((row) => finalTrafficTerms.has(String(row[abaEvidence.idx["关键词"]] ?? "").toLowerCase())).map((row) => Object.fromEntries(abaEvidence.header.map((field, i) => [field, row[i]]))), null, 2));

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "formula error scan",
});
console.log("FORMULA_ERRORS");
console.log(errors.ndjson);
