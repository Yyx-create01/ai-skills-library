import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_Listing文案优化_20260727_Highlights逐父体确认合并版/热缩接线端子_Listing文案总表_Highlights逐父体确认合并版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));

console.log("SHEETS");
console.log(JSON.stringify(workbook.worksheets.items.map((sheet) => ({ name: sheet.name, range: sheet.getUsedRange()?.address })), null, 2));

for (const sheetName of ["产品线优化逻辑", "22个父体模板", "113个子ASIN最终文案", "Claim审核与待确认"]) {
  const sheet = workbook.worksheets.getItem(sheetName);
  const used = sheet.getUsedRange();
  const rowEnd = sheetName === "113个子ASIN最终文案" ? 8 : Math.min(used.rowCount, 26);
  const colEnd = sheetName === "113个子ASIN最终文案" ? 20 : Math.min(used.columnCount, 18);
  const range = sheet.getRangeByIndexes(0, 0, rowEnd, colEnd);
  console.log(`SHEET=${sheetName}`);
  console.log(JSON.stringify(range.values, null, 2));
}

const childSheet = workbook.worksheets.getItem("113个子ASIN最终文案");
const childRows = childSheet.getUsedRange().values;
const headers = childRows[0];
const wanted = ["父ASIN", "ASIN", "SKU", "品名", "品类", "Title", "Title字符", "Item Highlights", "Highlights字符", "ASIN首位差异卖点", "Bullet 1", "Bullet 2", "Bullet 3", "Bullet 4", "Bullet 5", "产品方确认事实", "待确认项", "规则库校验", "规则警告"];
const index = Object.fromEntries(wanted.map((name) => [name, headers.indexOf(name)]));
const grouped = new Map();
for (const row of childRows.slice(1)) {
  const key = `${row[index["父ASIN"]]}|${row[index["品类"]]}`;
  if (!grouped.has(key)) grouped.set(key, []);
  grouped.get(key).push(Object.fromEntries(wanted.map((name) => [name, row[index[name]]])));
}
const summary = [...grouped.entries()].map(([key, rows]) => ({
  key,
  childCount: rows.length,
  uniqueHighlights: [...new Set(rows.map((row) => row["Item Highlights"]))],
  examples: rows.slice(0, 3),
}));
console.log("GROUP_SUMMARY");
console.log(JSON.stringify(summary, null, 2));
