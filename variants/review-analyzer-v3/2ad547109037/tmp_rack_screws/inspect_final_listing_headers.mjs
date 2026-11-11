import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const configs = [
  ["热缩接线端子", "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx"],
  ["绝缘接线端子", "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_买家优先重生成版_20260727/绝缘接线端子_Listing文案总表_买家优先重生成版.xlsx"],
  ["接线工具套装", "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_Listing文案优化_父体VOC初版_20260727/接线工具套装_Listing文案总表_父体VOC初版.xlsx"],
];

for (const [line, path] of configs) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
  const candidates = workbook.worksheets.items.filter((sheet) => /子ASIN/.test(sheet.name));
  console.log(JSON.stringify({
    line,
    path,
    allSheets: workbook.worksheets.items.map((sheet) => sheet.name),
    finalSheets: candidates.map((sheet) => {
      const values = sheet.getUsedRange(true).values;
      return { name: sheet.name, rows: values.length, cols: values[0]?.length || 0, headers: values[0] };
    }),
  }, null, 2));
}
