import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const outputPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_语义校正版_20260727/绝缘接线端子_listing文案优化_语义校正版_20260727.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));

const summaries = [];
for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange();
  const values = used.values;
  const rowCount = values.length;
  const colCount = values.reduce((max, row) => Math.max(max, row.length), 0);
  const sampleCols = Math.min(colCount, 4);
  const sampleRows = Math.min(rowCount, 3);
  const lastRows = Math.min(rowCount, 2);
  const topRange = sampleCols && sampleRows ? `A1:${String.fromCharCode(64 + sampleCols)}${sampleRows}` : "A1";
  const bottomStart = Math.max(1, rowCount - lastRows + 1);
  const bottomRange = sampleCols ? `A${bottomStart}:${String.fromCharCode(64 + sampleCols)}${rowCount}` : "A1";
  const topStyle = await workbook.inspect({ kind: "computedStyle", sheetId: sheet.name, range: topRange, maxChars: 1400 });
  const bottomStyle = await workbook.inspect({ kind: "computedStyle", sheetId: sheet.name, range: bottomRange, maxChars: 1400 });
  summaries.push({
    sheet: sheet.name,
    rowCount,
    colCount,
    headerNonBlank: values[0]?.filter((value) => value !== null && value !== "").length ?? 0,
    topRange,
    topStyle: topStyle.ndjson,
    bottomRange,
    bottomStyle: bottomStyle.ndjson,
  });
}

console.log(JSON.stringify(summaries, null, 2));
