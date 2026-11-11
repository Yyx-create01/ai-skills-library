import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = workbook.worksheets.getItem("113个子ASIN最终文案");
const rows = sheet.getUsedRange().values;
const header = rows[0];
const idx = Object.fromEntries(header.map((name, index) => [name, index]));
const targets = new Set(["B08HK1Q4F6", "B0BZNHR8JR", "B0G7DQYWCN", "B0G7FKPTMQ"]);
const result = rows.slice(1)
  .filter((row) => targets.has(String(row[idx.ASIN] ?? "")))
  .map((row) => ({
    父ASIN: row[idx["父ASIN"]],
    ASIN: row[idx.ASIN],
    SKU: row[idx.SKU],
    品类: row[idx["品类"]],
    Title: row[idx.Title],
    Highlights: row[idx["Item Highlights"]],
  }));
console.log(JSON.stringify(result, null, 2));
