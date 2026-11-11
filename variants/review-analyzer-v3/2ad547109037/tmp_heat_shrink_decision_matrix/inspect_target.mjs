import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const configs = [
  {
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_四层排序重生成版_20260727/热缩接线端子_Listing文案总表_四层排序重生成版.xlsx",
    sheets: ["22个父体模板", "113个子ASIN最终文案", "Highlights差异化矩阵"],
  },
  {
    path: "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_父体VOC差异化汇总_20260724/22父体热缩接线端子VOC差异化卖点分类总结.xlsx",
    sheets: [],
  },
];

for (const config of configs) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(config.path));
  const names = config.sheets.length ? config.sheets : workbook.worksheets.items.map((sheet) => sheet.name);
  for (const name of names) {
    const sheet = workbook.worksheets.getItem(name);
    const values = sheet.getUsedRange().values;
    console.log(JSON.stringify({
      path: config.path,
      sheet: name,
      rows: values.length,
      cols: values[0]?.length ?? 0,
      headers: values[0],
      sample: values.slice(1, 4),
    }, null, 2));
  }
}
