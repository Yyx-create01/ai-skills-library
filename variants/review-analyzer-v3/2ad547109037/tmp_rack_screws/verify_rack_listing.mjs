import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260727/机柜螺丝_B0G41ZRVTQ_Listing文案优化.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = workbook.worksheets.getItem("12个子ASIN最终文案");
const values = sheet.getUsedRange().values;
const headers = values[3];
const idx = Object.fromEntries(headers.map((header, index) => [header, index]));
const rows = values.slice(4).filter((row) => row[idx.ASIN]);
const get = (row, name) => row[idx[name]];
const failures = [];

for (const row of rows) {
  const asin = String(get(row, "ASIN") ?? "");
  const productName = String(get(row, "品名") ?? "");
  const title = String(get(row, "新Title") ?? "");
  const highlight = String(get(row, "Item Highlights") ?? "");
  const bullets = [1, 2, 3, 4, 5].map((number) => String(get(row, `Bullet ${number}`) ?? ""));
  const allCopy = [title, highlight, ...bullets].join(" ");
  if (title.length > 75 || !title.startsWith("Screwish ")) failures.push({ asin, issue: "Title length/brand", length: title.length });
  if (highlight.length > 125 || highlight.split(",").length < 3) failures.push({ asin, issue: "Highlights length/information units", length: highlight.length });
  if (!bullets.every((text) => text.length >= 10 && text.length <= 255 && !/[.!?;:]$/.test(text))) failures.push({ asin, issue: "Bullet rule", lengths: bullets.map((text) => text.length) });
  if (/Universal Fit|Works with All Rack Types|Rust-Free|Corrosion-Proof|Scratch-Proof|Never Cross-Threads|Guaranteed Easy Install/i.test(allCopy)) failures.push({ asin, issue: "Overclaim" });

  if (productName.includes("M6")) {
    if (!highlight.startsWith("For Square-Hole and Unthreaded Racks")) failures.push({ asin, issue: "M6 first phrase" });
    if (!bullets[0].includes("cage nuts create the matching M6 thread") || !bullets[0].includes("choose 10-32 or 12-24")) failures.push({ asin, issue: "M6 compatibility boundary" });
    if (productName.includes("60pcs") && (!highlight.includes("Cable Ties") || !bullets[4].includes("30 self-locking cable ties"))) failures.push({ asin, issue: "M6 60-set cable ties" });
    if (productName.includes("30pcs") && /Cable Ties|cable ties/.test(`${highlight} ${bullets[4]}`)) failures.push({ asin, issue: "M6 30-set incorrect cable ties" });
  } else {
    if (!highlight.startsWith("For Matching Pre-Threaded Rack Rails")) failures.push({ asin, issue: "Imperial first phrase" });
    if (!highlight.includes("No Cage Nuts Needed") || !bullets[0].includes("no cage nuts are required")) failures.push({ asin, issue: "Imperial cage-nut boundary" });
    if (!highlight.includes("Self-Guiding Pilot Points")) failures.push({ asin, issue: "Imperial pilot point" });
  }
}

const qa = workbook.worksheets.getItem("Q&A与决策矩阵").getUsedRange().values.slice(4).filter((row) => row[1]);
const evidence = workbook.worksheets.getItem("VOC与竞品证据").getUsedRange().values.slice(4).filter((row) => row[2]);
const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 200 },
  summary: "rack listing formula error scan",
});

const result = {
  sheetNames: workbook.worksheets.items.map((item) => item.name),
  asinCount: rows.length,
  qaCount: qa.length,
  evidenceCount: evidence.length,
  titleMax: Math.max(...rows.map((row) => String(get(row, "新Title") ?? "").length)),
  highlightMax: Math.max(...rows.map((row) => String(get(row, "Item Highlights") ?? "").length)),
  failureCount: failures.length,
  failures,
  formulaErrors: formulaErrors.ndjson,
};

if (rows.length !== 12 || qa.length !== 60 || evidence.length !== 16 || failures.length) {
  console.error(JSON.stringify(result, null, 2));
  process.exitCode = 1;
} else {
  console.log(JSON.stringify(result, null, 2));
}
