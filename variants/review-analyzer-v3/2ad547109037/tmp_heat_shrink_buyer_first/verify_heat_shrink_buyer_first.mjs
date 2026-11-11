import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const childSheet = workbook.worksheets.getItem("113个子ASIN最终文案");
const rows = childSheet.getUsedRange().values;
const header = rows[0];
const idx = Object.fromEntries(header.map((name, index) => [name, index]));
const get = (row, name) => idx[name] === undefined ? undefined : row[idx[name]];
const normalize = (value) => String(value ?? "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

const validations = [];
const groups = new Map();
const exactTitlePhraseDuplicates = [];
const boundaryFailures = [];

for (const row of rows.slice(1)) {
  const parent = String(get(row, "父ASIN") ?? "");
  const category = String(get(row, "品类") ?? "");
  const asin = String(get(row, "ASIN") ?? "");
  const sku = String(get(row, "SKU") ?? "");
  const title = String(get(row, "Title") ?? "");
  const highlight = String(get(row, "Item Highlights") ?? "");
  const phrases = highlight.split(",").map((phrase) => phrase.trim()).filter(Boolean);
  const bullets = [1, 2, 3, 4, 5].map((number) => String(get(row, `Bullet ${number}`) ?? ""));
  const key = `${parent}|${category}`;
  if (!groups.has(key)) groups.set(key, { count: 0, highlights: new Set(), firstPhrases: new Set() });
  const group = groups.get(key);
  group.count += 1;
  group.highlights.add(highlight);
  group.firstPhrases.add(phrases[0] ?? "");

  for (const phrase of phrases) {
    const normalizedPhrase = normalize(phrase);
    const isStudNumber = /^#\d+(?:\s|$)/.test(phrase);
    if (!isStudNumber && normalizedPhrase && normalize(title).includes(normalizedPhrase)) {
      exactTitlePhraseDuplicates.push({ asin, sku, phrase });
    }
  }

  if (category === "袋装BHT" && /Mating Dimensions|Male|Female/i.test(highlight)) {
    boundaryFailures.push({ asin, sku, issue: "BHT扩大到公母或配合尺寸" });
  }
  if (key === "B09N6P4XKR|盒装铲型热缩" && sku !== "HX1257" && /^(Female|Male)/i.test(phrases[0] ?? "")) {
    boundaryFailures.push({ asin, sku, issue: "盒装铲型普通子体首位误用单性别事实" });
  }
  if (/蓝黄/.test(category) && /Reinforced Refillable Case/.test(phrases[0] ?? "")) {
    boundaryFailures.push({ asin, sku, issue: "蓝黄盒包装差异压过核心连接任务" });
  }

  const auditLengths = [
    Number(get(row, "Highlights字符")),
    ...[1, 2, 3, 4, 5].map((number) => Number(get(row, `B${number}字符`))),
  ];
  const actualLengths = [highlight.length, ...bullets.map((text) => text.length)];
  validations.push({
    asin,
    sku,
    key,
    titleLength: title.length,
    highlightLength: highlight.length,
    phraseCount: phrases.length,
    bulletLengths: bullets.map((text) => text.length),
    titlePass: title.length <= 75,
    highlightPass: highlight.length <= 125,
    informationUnitsPass: phrases.length >= 2,
    bulletsPass: bullets.every((text) => text.length >= 10 && text.length <= 255),
    punctuationPass: bullets.every((text) => !/[.!?;:]$/.test(text)),
    auditPass: auditLengths.every((value, index) => Number.isFinite(value) && value === actualLengths[index]),
  });
}

const failures = validations.filter((item) => !item.titlePass || !item.highlightPass || !item.informationUnitsPass || !item.bulletsPass || !item.punctuationPass || !item.auditPass);
const ringBottleRows = validations.filter((item) => item.key === "B0CRP8F68N|瓶装圆形热缩");
const childByAsin = new Map(rows.slice(1).map((row) => [String(get(row, "ASIN") ?? ""), row]));
const ringThickness = { mm07: 0, mm10: 0 };
for (const item of ringBottleRows) {
  const highlight = String(get(childByAsin.get(item.asin), "Item Highlights") ?? "");
  if (highlight.includes("0.7 mm")) ringThickness.mm07 += 1;
  if (highlight.includes("1.0 mm")) ringThickness.mm10 += 1;
}

const auditSheet = workbook.worksheets.getItem("Highlights三表融合审计");
const auditRows = auditSheet.getUsedRange().values;
const auditHeader = auditRows[0];
const aIdx = Object.fromEntries(auditHeader.map((name, index) => [name, index]));
const highlightByAsin = new Map(rows.slice(1).map((row) => [String(get(row, "ASIN") ?? ""), String(get(row, "Item Highlights") ?? "")]));
const auditMismatches = auditRows.slice(1).filter((row) => {
  const asin = String(row[aIdx["ASIN"]] ?? "");
  return asin && highlightByAsin.has(asin) && row[aIdx["最终Highlights"]] !== highlightByAsin.get(asin);
});

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});

const result = {
  sheetNames: workbook.worksheets.items.map((sheet) => sheet.name),
  asinCount: validations.length,
  parentUnitCount: groups.size,
  failureCount: failures.length,
  failures: failures.slice(0, 20),
  boundaryFailureCount: boundaryFailures.length,
  boundaryFailures,
  exactTitlePhraseDuplicateCount: exactTitlePhraseDuplicates.length,
  exactTitlePhraseDuplicates: exactTitlePhraseDuplicates.slice(0, 20),
  auditMismatchCount: auditMismatches.length,
  ringBottleThickness: ringThickness,
  formulaErrors: formulaErrors.ndjson,
};

if (validations.length !== 113 || groups.size !== 22 || failures.length || boundaryFailures.length || exactTitlePhraseDuplicates.length || auditMismatches.length || !ringThickness.mm07 || !ringThickness.mm10) {
  console.error(JSON.stringify(result, null, 2));
  process.exitCode = 1;
} else {
  console.log(JSON.stringify(result, null, 2));
}
