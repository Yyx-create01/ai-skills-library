import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));

for (const name of ["VOC证据摘要", "VOC证据锚点", "尼龙铲型统一痛点", "反痛点卖点验证池"]) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  const header = rows[0].map(String);
  const objects = rows.slice(1).map((row, index) => ({
    __row: index + 2,
    ...Object.fromEntries(header.map((field, col) => [field, row[col]])),
  })).filter((row) => {
    const text = JSON.stringify(row).toLowerCase();
    return text.includes("b0g34m5h1s") || text.includes("b0g34tdvkf") ||
      text.includes("speaker") || text.includes("switch") || text.includes("relay") ||
      text.includes("vehicle accessory") || text.includes("low-voltage");
  });
  console.log(name);
  console.log(JSON.stringify({ header, objects }, null, 2));
}
