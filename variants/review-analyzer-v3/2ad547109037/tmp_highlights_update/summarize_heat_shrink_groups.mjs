import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_Listing文案优化_20260727_Highlights逐父体确认合并版/热缩接线端子_Listing文案总表_Highlights逐父体确认合并版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = workbook.worksheets.getItem("113个子ASIN最终文案");
const rows = sheet.getUsedRange().values;
const header = rows[0];
const col = (name) => header.indexOf(name);
const groups = new Map();

for (const row of rows.slice(1)) {
  const key = `${row[col("父ASIN")]}|${row[col("品类")]}`;
  if (!groups.has(key)) groups.set(key, []);
  groups.get(key).push(row);
}

const output = [...groups.entries()].map(([key, items]) => ({
  key,
  count: items.length,
  skus: items.map((row) => row[col("SKU")]),
  highlights: [...new Set(items.map((row) => row[col("Item Highlights")]))],
  bullet1: [...new Set(items.map((row) => row[col("Bullet 1")]))],
  bullet2: [...new Set(items.map((row) => row[col("Bullet 2")]))],
}));
console.log(JSON.stringify(output, null, 2));
