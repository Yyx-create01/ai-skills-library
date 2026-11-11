import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));

function rowsFor(name, predicate = () => true) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  const header = rows[0].map(String);
  const objects = rows.slice(1).map((row, index) => ({
    __row: index + 2,
    ...Object.fromEntries(header.map((field, col) => [field, row[col]])),
  })).filter(predicate);
  console.log(name);
  console.log(JSON.stringify({ header, objects }, null, 2));
}

rowsFor("父体优化逻辑");
rowsFor("Highlights候选池证据", (row) => [
  "Dual-Crimp Wings",
  "Speaker Wire Terminals",
  "0.75 mm² Metric Reference",
  "Thickened Barrel-and-Sleeve Construction",
  "Backup Camera Wiring",
  "Closet LED Strip Wiring",
  "Secure Crimp Hold",
].includes(String(row["候选短语"] ?? "")));
rowsFor("品牌搜索查询参考", (row) => String(row["搜索词"] ?? row["关键词"] ?? "").toLowerCase().includes("speaker"));
rowsFor("父体竞品关键词对比", (row) => String(row["关键词"] ?? "").toLowerCase().includes("speaker"));
