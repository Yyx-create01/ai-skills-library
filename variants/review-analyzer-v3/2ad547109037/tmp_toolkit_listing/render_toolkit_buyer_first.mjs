import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const workbookPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_listing文案优化_买家优先重生成版_20260727/接线工具套装_Listing文案总表_买家优先重生成版.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_toolkit_listing/previews_buyer_first_imported";
await fs.mkdir(outputDir, { recursive: true });

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const targets = [
  ["说明与证据边界", "A1:B12", "01_说明与证据边界.png"],
  ["父体VOC与优化逻辑", "A1:M5", "02_父体VOC与优化逻辑.png"],
  ["子ASIN最终文案", "A1:Q8", "03_子ASIN最终文案.png"],
  ["VOC证据锚点", "A1:I17", "04_VOC证据锚点.png"],
  ["竞品Listing对照", "A1:J11", "05_竞品Listing对照.png"],
  ["关键词依据", "A1:I13", "06_关键词依据.png"],
  ["校验与风险", "A1:J8", "07_校验与风险.png"],
];

for (const [sheetName, range, fileName] of targets) {
  const image = await workbook.render({ sheetName, range, scale: 1, format: "png" });
  await fs.writeFile(`${outputDir}/${fileName}`, new Uint8Array(await image.arrayBuffer()));
  console.log(`RENDERED=${sheetName}`);
}
