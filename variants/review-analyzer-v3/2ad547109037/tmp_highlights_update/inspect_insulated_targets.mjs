import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));

function compact(name, fields, filter = () => true) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  const header = rows[0];
  const idx = Object.fromEntries(header.map((value, index) => [String(value), index]));
  const objects = rows.slice(1).map((row, rowOffset) => ({
    __row: rowOffset + 2,
    ...Object.fromEntries(fields.map((field) => [field, row[idx[field]]])),
  })).filter(filter);
  console.log(name);
  console.log(JSON.stringify({ header, objects }, null, 2));
}

compact("Highlights最终排序", [
  "父ASIN", "ASIN", "SKU", "品类", "首位产品特性短语", "具体场景短语", "价值/利益短语", "流量词",
  "前三类美国市场语言来源", "流量词来源/未准入原因", "事实准入结论", "VOC买家价值权重", "竞品覆盖与差异结论", "顺序校验",
]);

compact("父体优化逻辑", [
  "父ASIN", "品类", "父体角色", "父体共享VOC证据", "子体专属证据状态", "标题结构", "Highlights统一逻辑", "五点统一顺序", "共享事实", "共享VOC", "子体变量", "禁用声明",
]);

compact("Highlights细场景证据", [
  "父ASIN", "品类", "原宽泛场景", "细化场景短语", "美国Review原始锚点", "规范化方式", "使用边界",
]);

compact("Highlights候选池证据", [
  "父ASIN", "ASIN", "SKU", "品类", "候选短语", "短语类型", "产品事实状态", "VOC状态", "竞品覆盖状态", "差异判定", "准入结论", "排序建议", "证据/边界",
], (row) => ["B0GYDQFTFD", "B0BB1K6MR6", "B0G34M5H1S", "B0G34TDVKF"].includes(String(row["父ASIN"])));

compact("校验与风险", ["父ASIN", "ASIN", "模块", "规则", "结果", "当前值/说明"]);
