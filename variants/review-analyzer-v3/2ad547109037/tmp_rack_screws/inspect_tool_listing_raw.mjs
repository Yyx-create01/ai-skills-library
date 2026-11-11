import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_Listing文案优化_父体VOC初版_20260727/接线工具套装_Listing文案总表_父体VOC初版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = workbook.worksheets.getItem("子ASIN文案初版");
console.log(JSON.stringify(sheet.getRange("A1:Q8").values, null, 2));
