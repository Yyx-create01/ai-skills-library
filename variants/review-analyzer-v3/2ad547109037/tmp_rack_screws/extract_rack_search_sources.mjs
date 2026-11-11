import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const sources = [
  {
    name: "机柜螺丝出单词",
    path: "C:/Users/Administrator/Desktop/2026/机柜螺丝/机柜螺丝出单词-1.xlsx",
  },
  {
    name: "机柜螺丝核心词",
    path: "C:/Users/Administrator/Desktop/2026/出单词+关键词对应ASIN/机柜螺丝核心词.xlsx",
  },
  {
    name: "rack_screws_SQP",
    path: "C:/Users/Administrator/Desktop/2026/screwish店铺拓品调研/rack screws细分市场分析SQP.xlsx",
  },
];

const output = {};
for (const source of sources) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source.path));
  output[source.name] = { path: source.path, sheets: {} };
  for (let i = 0; i < workbook.worksheets.items.length; i += 1) {
    const sheet = workbook.worksheets.getItemAt(i);
    if (source.name === "rack_screws_SQP" && !["细分市场平均转化率", "Niche源数据"].includes(sheet.name)) continue;
    const used = sheet.getUsedRange(true);
    output[source.name].sheets[sheet.name] = used ? used.values : [];
  }
}

const outPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_rack_screws/rack_search_sources.json";
await fs.writeFile(outPath, JSON.stringify(output, null, 2));
console.log(outPath);
