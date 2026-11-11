import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const file = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
const values = workbook.worksheets.getItem("决策问题证据明细").getUsedRange().values;
const headers = values[3];
const idx = Object.fromEntries(headers.map((name, index) => [name, index]));
const parent = process.argv[2];
const category = process.argv[3];
const rows = values.slice(4).filter((row) => row[idx["父ASIN"]] === parent && row[idx["品类"]] === category).map((row) => Object.fromEntries([
  "问题ID", "买家决策问题", "严重度", "任务核心度", "不可逆性", "本父体评论数", "迁移评论数", "竞品评论数", "失败任务数", "任务/场景支持数", "本品Q&A数", "竞品Q&A数", "证据广度", "证据等级", "决策等级", "基础排序键", "差异加权", "最终排序键", "父体内排序", "产品回应/候选短语", "产品回应证据状态", "竞品差异状态", "建议投放位置"
].map((name) => [name, row[idx[name]]])));
console.log(JSON.stringify(rows.sort((a, b) => Number(a["父体内排序"]) - Number(b["父体内排序"])), null, 2));
