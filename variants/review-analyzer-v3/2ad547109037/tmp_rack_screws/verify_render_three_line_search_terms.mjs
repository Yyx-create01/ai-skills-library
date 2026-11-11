import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const configs = [
  {
    line: "热缩接线端子",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_SearchTerms优化_20260731_完整短语校正版/热缩接线端子_SearchTerms表_完整短语校正版.xlsx",
    expectedRows: 113,
  },
  {
    line: "绝缘接线端子",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_SearchTerms优化_20260731_完整短语校正版/绝缘接线端子_SearchTerms表_完整短语校正版.xlsx",
    expectedRows: 18,
  },
  {
    line: "接线工具套装",
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_SearchTerms优化_20260731_完整短语校正版/接线工具套装_SearchTerms表_完整短语校正版.xlsx",
    expectedRows: 5,
  },
];

const baseDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const catalog = JSON.parse(await fs.readFile(`${baseDir}/tmp_rack_screws/three_line_search_catalog.json`, "utf8"));
const generated = JSON.parse(await fs.readFile(`${baseDir}/tmp_rack_screws/three_line_search_terms_generated.json`, "utf8"));
const catalogByAsin = new Map(catalog.map((item) => [item.asin, item]));
const generatedByAsin = new Map(generated.map((item) => [item.asin, item]));
const previewRoot = `${baseDir}/tmp_rack_screws/previews_three_line_search_terms_complete_phrase`;
await fs.mkdir(previewRoot, { recursive: true });

function normalizePhrase(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").replace(/\s+/g, " ").trim();
}

function containsWholePhrase(moduleText, phrase) {
  const normalizedModule = normalizePhrase(moduleText);
  const normalizedPhrase = normalizePhrase(phrase);
  return Boolean(normalizedModule && normalizedPhrase && ` ${normalizedModule} `.includes(` ${normalizedPhrase} `));
}

const summaries = [];
for (const config of configs) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(config.path));
  const searchSheet = workbook.worksheets.getItem("Search Terms");
  const used = searchSheet.getUsedRange(true).values;
  const headers = used[3];
  const rows = used.slice(4).filter((row) => row[1]);
  const finalIndex = headers.indexOf("最终Search Terms");
  const byteIndex = headers.indexOf("ASCII字符/字节");
  const validationIndex = headers.indexOf("校验");
  const exactDuplicatePhraseRows = [];
  const strippedPhraseRows = [];
  const frontendCoveredPhraseRows = [];
  const overLimit = [];
  const bannedRows = [];
  for (const row of rows) {
    const value = String(row[finalIndex] || "").trim();
    const asin = String(row[1] || "");
    const phrases = generatedByAsin.get(asin)?.usedPhrases || [];
    const normalizedPhrases = phrases.map(normalizePhrase).filter(Boolean);
    if (normalizedPhrases.length !== new Set(normalizedPhrases).size) exactDuplicatePhraseRows.push(asin);
    if (value !== phrases.join(" ")) strippedPhraseRows.push(asin);
    const source = catalogByAsin.get(asin);
    const modules = source ? [source.title, source.highlights, ...(source.bullets || []), source.description] : [];
    const covered = phrases.filter((phrase) => modules.some((moduleText) => containsWholePhrase(moduleText, phrase)));
    if (covered.length) frontendCoveredPhraseRows.push({ asin, covered });
    if (Number(row[byteIndex] || 0) > 249) overLimit.push(row[1]);
    if (/(haisstronica|amazon|molex|wirefy|nilight|sopoby|wago|kuject|b0[a-z0-9]{8,})/i.test(value)) bannedRows.push(row[1]);
  }
  const formulaErrors = await workbook.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
    options: { useRegex: true, maxResults: 300 },
    summary: `${config.line} final formula error scan`,
  });
  const lineDir = `${previewRoot}/${config.line}`;
  await fs.mkdir(lineDir, { recursive: true });
  const targets = [
    ["Search Terms", `A1:S${Math.min(12, rows.length + 4)}`, "01_search_terms.png"],
    ["卖家精灵API流量词明细", "A1:V18", "02_api_detail.png"],
    ["规则与汇总", "A1:F23", "03_rules_summary.png"],
  ];
  const renderFailures = [];
  for (const [sheetName, range, fileName] of targets) {
    try {
      const preview = await workbook.render({ sheetName, range, scale: 1.2, format: "png" });
      await fs.writeFile(`${lineDir}/${fileName}`, new Uint8Array(await preview.arrayBuffer()));
    } catch (error) {
      renderFailures.push({ sheetName, range, error: String(error) });
    }
  }
  summaries.push({
    line: config.line,
    path: config.path,
    rows: rows.length,
    expectedRows: config.expectedRows,
    passRows: rows.filter((row) => String(row[validationIndex] || "").startsWith("PASS")).length,
    blankButCovered: rows.filter((row) => row[validationIndex] === "PASS-无需补充").length,
    exactDuplicatePhraseRows,
    strippedPhraseRows,
    frontendCoveredPhraseRows,
    overLimit,
    bannedRows,
    formulaErrors: formulaErrors.ndjson,
    renderFailures,
    previewDir: lineDir,
  });
}

console.log(JSON.stringify({ summaries }, null, 2));
