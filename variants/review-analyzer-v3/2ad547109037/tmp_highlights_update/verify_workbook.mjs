import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_Listing文案优化_20260727_Highlights逐父体确认合并版/热缩接线端子_Listing文案总表_Highlights逐父体确认合并版.xlsx";
const previewDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_highlights_update/final_previews";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
await fs.mkdir(previewDir, { recursive: true });

const keyCheck = await workbook.inspect({
  kind: "table",
  range: "113个子ASIN最终文案!A92:CB114",
  include: "values,formulas",
  tableMaxRows: 23,
  tableMaxCols: 80,
  tableMaxCellChars: 140,
  maxChars: 24000,
});
console.log("KEY_CHECK");
console.log(keyCheck.ndjson);

const confirmCheck = await workbook.inspect({
  kind: "table",
  range: "逐父体确认记录!A1:H27",
  include: "values,formulas",
  tableMaxRows: 30,
  tableMaxCols: 8,
  tableMaxCellChars: 180,
  maxChars: 18000,
});
console.log("CONFIRM_CHECK");
console.log(confirmCheck.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log("ERRORS");
console.log(errors.ndjson);

const preview = await workbook.render({
  sheetName: "逐父体确认记录",
  range: "A1:H27",
  scale: 0.7,
  format: "png",
});
await fs.writeFile(path.join(previewDir, "逐父体确认记录.png"), new Uint8Array(await preview.arrayBuffer()));
console.log("RENDER_OK");
