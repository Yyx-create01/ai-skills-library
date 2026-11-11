import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SellerSpriteAPI版/机柜螺丝_B0G41ZRVTQ_Listing文案优化_SellerSpriteAPI版.xlsx";
const previewDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_rack_screws/previews_sellersprite_api";
const logPath = `${previewDir}/render.log`;
await fs.mkdir(previewDir, { recursive: true });
await fs.writeFile(logPath, "start\n", "utf8");
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
await fs.appendFile(logPath, "imported\n", "utf8");

const targets = [
  ["Search Terms", "A1:P16", "07_SearchTerms主表.png"],
  ["Search Terms", "A19:P34", "08_SearchTerms证据.png"],
  ["卖家精灵API流量词明细", "A1:T40", "09_卖家精灵API流量词明细.png"],
];

for (const [sheetName, range, filename] of targets) {
  await fs.appendFile(logPath, `render ${sheetName} ${range}\n`, "utf8");
  const preview = await workbook.render({ sheetName, range, scale: 1.5, format: "png" });
  await fs.writeFile(`${previewDir}/${filename}`, new Uint8Array(await preview.arrayBuffer()));
  await fs.appendFile(logPath, `saved ${filename}\n`, "utf8");
}
console.log(JSON.stringify({ previewDir, files: targets.map((target) => target[2]) }, null, 2));
