import { Workbook } from "@oai/artifact-tool";
import fs from "node:fs/promises";

const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Test");
sheet.getRange("A1:B3").values = [["A", "B"], [1, 2], [3, 4]];
const preview = await workbook.render({ sheetName: "Test", range: "A1:B3", scale: 1, format: "png" });
await fs.writeFile("C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_highlights_update/test_render.png", new Uint8Array(await preview.arrayBuffer()));
console.log("ok");
