import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const file = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
const values = workbook.worksheets.getItem("22父体决策总览").getUsedRange().values;
const headers = values[3];
const idx = Object.fromEntries(headers.map((name, index) => [name, index]));
console.log(JSON.stringify(values.slice(4).map((row) => ({
  unit: `${row[idx["父ASIN"]]}|${row[idx["品类"]]}`,
  decision: row[idx["最高决策问题"]],
  level: `${row[idx["决策等级"]]}/${row[idx["证据等级"]]}`,
  lead: row[idx["Highlights首位可写信息单元"]],
  difference: row[idx["竞品差异状态"]],
})), null, 2));
