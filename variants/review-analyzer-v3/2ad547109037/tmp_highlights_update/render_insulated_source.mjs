import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs/promises";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_highlights_update/baseline_previews";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
await fs.mkdir(outputDir, { recursive: true });

const targets = [
  ["子ASIN最终文案", "A1:AC19"],
  ["Highlights最终排序", "A1:V19"],
  ["父体优化逻辑", "A1:M5"],
  ["校验与风险", "A1:F40"],
];

for (const [sheetName, range] of targets) {
  try {
    const preview = await workbook.render({ sheetName, range, scale: 0.6, format: "png" });
    await fs.writeFile(`${outputDir}/${sheetName}.png`, new Uint8Array(await preview.arrayBuffer()));
  } catch (error) {
    console.error(sheetName, error?.stack ?? error);
    process.exitCode = 1;
  }
}

console.log(outputDir);
