import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const files = [
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_买家优先重生成版_20260727/绝缘接线端子_Listing文案总表_买家优先重生成版.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_Listing文案优化_父体VOC初版_20260727/接线工具套装_Listing文案总表_父体VOC初版.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/产品listing优化_各ASIN十大核心用户搜索词.xlsx",
  "C:/Users/Administrator/Desktop/项目文件/各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx",
];

for (const path of files) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
  const sheets = workbook.worksheets.items.map((sheet) => {
    const used = sheet.getUsedRange(true);
    const values = used ? used.values : [];
    return {
      name: sheet.name,
      rows: values.length,
      cols: values[0]?.length || 0,
      sample: values.slice(0, 5).map((row) => row.slice(0, 12)),
    };
  });
  console.log(JSON.stringify({ path, sheets }, null, 2));
}
