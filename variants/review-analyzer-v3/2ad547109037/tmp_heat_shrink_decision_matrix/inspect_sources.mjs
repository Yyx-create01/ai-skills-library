import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const files = [
  "C:/Users/Administrator/Desktop/项目文件/自有热缩接线端子_ASIN卖点矩阵_实际来源版.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_父体VOC差异化汇总_20260724/22父体热缩接线端子VOC差异化卖点分类总结.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/heat-shrink-competitor-selling-points-20260724/热缩接线端子竞品_65个ASIN卖点表.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_四层排序重生成版_20260727/热缩接线端子_Listing文案总表_四层排序重生成版.xlsx",
];

for (const path of files) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
  const sheets = workbook.worksheets.items.map((sheet) => {
    const used = sheet.getUsedRange();
    const values = used?.values ?? [];
    return {
      name: sheet.name,
      rows: values.length,
      cols: values[0]?.length ?? 0,
      headers: values[0] ?? [],
      sample: values.slice(0, 3).map((row) => row.slice(0, 30)),
    };
  });
  console.log(JSON.stringify({ path, sheets }, null, 2));
}
