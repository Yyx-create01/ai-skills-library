import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const listingPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_四层排序重生成版_20260727/热缩接线端子_Listing文案总表_四层排序重生成版.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(listingPath));
const parent = process.argv[2];
const category = process.argv[3];

function rowsFrom(sheetName) {
  const values = workbook.worksheets.getItem(sheetName).getUsedRange().values;
  const headers = values[0];
  return values.slice(1).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]])));
}

const children = rowsFrom("113个子ASIN最终文案").filter((row) => row["父ASIN"] === parent && row["品类"] === category);
const features = rowsFrom("Highlights差异化矩阵").filter((row) => row["父ASIN"] === parent && row["品类"] === category);
const template = rowsFrom("22个父体模板").filter((row) => row["父ASIN"] === parent && row["品类"] === category);

console.log(JSON.stringify({
  unit: `${parent}|${category}`,
  children: children.map((row) => ({
    asin: row["ASIN"],
    sku: row["SKU"],
    title: row["Title"],
    highlight: row["Item Highlights"],
  })),
  features: features.map((row) => ({
    featureId: row["特性ID"],
    feature: row["候选特性"],
    phrase: row["英文短语"],
    allChildren: row["本品全部子体确认"],
    confirmed: `${row["已确认子体数"]}/${row["子体总数"]}`,
    selected: row["是否入选"],
    source: row["事实来源"],
    competitor: `${row["竞品Listing匹配数"]}/${row["竞品池数"]}`,
    boundary: row["判断边界"],
  })),
  template,
}, null, 2));
