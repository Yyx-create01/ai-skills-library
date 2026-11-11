import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const file = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
const sheet = workbook.worksheets.getItem(process.argv[2] || "22父体决策总览");
const values = sheet.getUsedRange().values;
console.log(JSON.stringify({ sheet: sheet.name, rows: values.length, cols: values[0]?.length ?? 0, sample: values.slice(0, 7).map((row) => row.slice(0, 8)) }, null, 2));
