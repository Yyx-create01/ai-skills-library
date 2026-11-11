import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "C:/Users/Administrator/Desktop/项目文件";
const files = [
  `C:/Users/Administrator/Desktop/2026/机柜螺丝/机柜螺丝出单词-1.xlsx`,
  `C:/Users/Administrator/Desktop/2026/出单词+关键词对应ASIN/机柜螺丝核心词.xlsx`,
  `C:/Users/Administrator/Desktop/2026/screwish店铺拓品调研/rack screws细分市场分析SQP.xlsx`,
  `${root}/产品listing优化_各ASIN十大核心用户搜索词.xlsx`,
  `${root}/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx`,
  `${root}/各ASIN_卖家精灵流量词与广告搜索词对比.xlsx`,
  `${root}/review-analyzer-v3/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260727/机柜螺丝_B0G41ZRVTQ_Listing文案优化.xlsx`,
];

const targetAsins = new Set([
  "B0G41QWH5K", "B0G41XPBY9", "B0G41VYL8N", "B0G41XB17J",
  "B0G41Y7ZHQ", "B0G41YSMS2", "B0G41YVRCD", "B0G41TPBQQ",
  "B0G41YRG33", "B0G41XLVTY", "B0G41TMXYB", "B0G41YMC7K",
]);
const outputs = [];

function cellText(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

for (const file of files) {
  try {
    await fs.access(file);
  } catch {
    console.log(JSON.stringify({ file, missing: true }));
    continue;
  }
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
  const summary = { file, sheets: [] };
  for (let i = 0; i < workbook.worksheets.items.length; i += 1) {
    const sheet = workbook.worksheets.getItemAt(i);
    const used = sheet.getUsedRange(true);
    if (!used) {
      summary.sheets.push({ name: sheet.name, empty: true });
      continue;
    }
    const values = used.values;
    const matches = [];
    for (let r = 0; r < values.length; r += 1) {
      const rowText = values[r].map(cellText).join(" | ");
      const asins = [...targetAsins].filter((asin) => rowText.includes(asin));
      if (asins.length || /B0G41ZRVTQ/i.test(rowText)) {
        matches.push({ row: r + 1, asins, values: values[r].slice(0, 35) });
      }
    }
    summary.sheets.push({
      name: sheet.name,
      rows: values.length,
      cols: Math.max(0, ...values.map((row) => row.length)),
      headers: values.slice(0, 6),
      matches: matches.slice(0, 300),
      matchCount: matches.length,
    });
  }
  outputs.push(summary);
}

await fs.writeFile(`${root}/review-analyzer-v3/tmp_rack_screws/rack_keyword_inspection.json`, JSON.stringify(outputs, null, 2));
console.log(JSON.stringify(outputs.map((file) => ({
  file: file.file,
  sheets: file.sheets.map((sheet) => ({ name: sheet.name, matchCount: sheet.matchCount, rows: sheet.rows, cols: sheet.cols })),
})), null, 2));
