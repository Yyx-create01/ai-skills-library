import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const workbookPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const previewDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_heat_shrink_decision_matrix/previews";
const sheetName = process.argv[2];
const range = process.argv[3];
const outputName = process.argv[4];

if (!sheetName || !range || !outputName) throw new Error("Usage: node render_sheet_preview.mjs <sheet> <range> <output.png>");

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const sourceValues = workbook.worksheets.getItem(sheetName).getRange(range).values;
const mini = Workbook.create();
const sheet = mini.worksheets.add(sheetName);
sheet.showGridLines = false;
sheet.getRangeByIndexes(0, 0, sourceValues.length, sourceValues[0].length).values = sourceValues;

const lastColumn = range.split(":")[1].replace(/\d+/g, "");
sheet.getRange(`A1:${lastColumn}1`).merge();
sheet.getRange(`A2:${lastColumn}2`).merge();
sheet.getRange(`A1:${lastColumn}1`).format = { fill: "#17324D", font: { bold: true, color: "#FFFFFF", size: 16 }, verticalAlignment: "center" };
sheet.getRange(`A2:${lastColumn}2`).format = { fill: "#E9F0F5", font: { color: "#334E68", size: 10 }, wrapText: true, verticalAlignment: "center" };
sheet.getRange(`A4:${lastColumn}4`).format = { fill: "#2F5D7C", font: { bold: true, color: "#FFFFFF", size: 10 }, wrapText: true, verticalAlignment: "center" };
sheet.getRange(`A5:${lastColumn}${sourceValues.length}`).format = { font: { color: "#243B53", size: 9 }, verticalAlignment: "top", wrapText: true };
sheet.getRange("1:1").format.rowHeight = 28;
sheet.getRange("2:2").format.rowHeight = 42;
sheet.getRange("4:4").format.rowHeight = 34;

const widths = {
  "方法与口径": [16, 28, 30, 18, 18, 18, 45, 16],
  "22父体决策总览": [14, 22, 22, 11, 11, 11, 11, 11, 11, 34, 34, 34, 18, 18, 18, 30, 30, 30, 38, 38, 38, 42, 42, 42],
  "决策问题证据明细": [14, 22, 18, 18, 18, 18, 34, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 30, 30, 30, 30, 30, 42, 42, 42],
  "Highlights排序建议": [14, 22, 32, 32, 32, 32, 32, 32, 36, 36, 36, 36, 48],
  "VOC原话证据": [14, 22, 22, 22, 22, 14, 14, 14, 45, 45, 45, 45],
  "Q&A预购疑问": [18, 18, 18, 18, 18, 54, 24],
  "产品回应与竞品差异": [20, 20, 24, 24, 24, 24, 42, 42, 14, 14, 14, 14, 34, 34, 34],
};
for (let index = 0; index < (widths[sheetName] ?? []).length; index += 1) {
  sheet.getRangeByIndexes(0, index, sourceValues.length, 1).format.columnWidth = widths[sheetName][index];
}

const preview = await mini.render({ sheetName, range, scale: 1, format: "png" });
await fs.mkdir(previewDir, { recursive: true });
await fs.writeFile(`${previewDir}/${outputName}`, new Uint8Array(await preview.arrayBuffer()));
console.log(`${previewDir}/${outputName}`);
