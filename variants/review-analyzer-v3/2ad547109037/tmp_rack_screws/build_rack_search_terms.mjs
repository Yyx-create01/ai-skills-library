import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const project = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const inputPath = `${project}/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260727/机柜螺丝_B0G41ZRVTQ_Listing文案优化.xlsx`;
const outputDir = `${project}/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SearchTerms版`;
const outputPath = `${outputDir}/机柜螺丝_B0G41ZRVTQ_Listing文案优化_SearchTerms版.xlsx`;
const sourceData = JSON.parse(await fs.readFile(`${project}/tmp_rack_screws/rack_search_sources.json`, "utf8"));
const listingRaw = JSON.parse(await fs.readFile(`${project}/data/feishu_listing_raw.json`, "utf8"));

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const copySheet = workbook.worksheets.getItem("12个子ASIN最终文案");
const values = copySheet.getUsedRange(true).values;
const headers = values[3];
const headerIndex = new Map(headers.map((header, index) => [String(header ?? ""), index]));
const asinCol = headerIndex.get("ASIN");
const titleCol = headerIndex.get("新Title");
const highlightCol = headerIndex.get("Item Highlights");
const bulletCols = [1, 2, 3, 4, 5].map((number) => headerIndex.get(`Bullet ${number}`));
const descriptionCol = headerIndex.get("Product Description");
const searchCol = headerIndex.get("Backend Search Terms语义草案");
const keywordStatusCol = headerIndex.get("关键词状态");
const releaseCol = headerIndex.get("发布状态");

const listingMap = new Map(
  listingRaw.map((record) => record.fields ?? record).map((row) => [String(row.ASIN ?? ""), row]),
);

function plain(value) {
  if (Array.isArray(value)) return value.map((item) => item?.text ?? item).join("; ");
  return String(value ?? "");
}

function normalize(value) {
  return String(value ?? "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function variantFamily(variant) {
  if (/M6套装/.test(variant)) return "M6";
  if (/10-32/.test(variant)) return "10-32";
  if (/12-24/.test(variant)) return "12-24";
  throw new Error(`Unrecognized variant: ${variant}`);
}

const buyerTop10 = {
  M6: [
    "rack screws (39组订单)",
    "rack mount screws (17单)",
    "rack screws and cage nuts kit (18组订单)",
    "network rack screws (14组订单)",
    "M6 rack screws and cage nuts (12组订单)",
    "cage nuts (10组订单)",
    "server rack accessories (3组订单)",
    "m6 rack screws (3单)",
    "m6 cage nuts and screws (3单)",
    "patch bay screws (2组订单)",
  ],
  "10-32": [
    "rack screws (39组订单)",
    "rack mount screws (17单)",
    "network rack screws (14组订单)",
    "10-32 rack screws (6组订单)",
    "server rack accessories (3组订单)",
    "patch bay screws (2组订单)",
    "10-32 screws (2单)",
    "network rack screws 10-32 (2单)",
    "server rack screws (有成交)",
    "av rack screws (有成交)",
  ],
  "12-24": [
    "rack screws (39组订单)",
    "rack mount screws (17单)",
    "network rack screws (14组订单)",
    "12-24 rack screws (9组订单)",
    "server rack accessories (3组订单)",
    "patch bay screws (2组订单)",
    "network rack screws 12-24 (2单)",
    "rack screws 12-24 (2单)",
    "data rack screws 12-24 (1单)",
    "server rack screws (有成交)",
  ],
};

const trafficPool = {
  M6: [
    "rack screws [ABA 264,795; Niche SV 36,836]",
    "server rack screws [ABA 868,979; SV 14,661]",
    "rack mount screws [ABA 961,637; SV 13,918]",
    "network rack screws [ABA 2,076,303; SV 5,961]",
    "rackmount screws [ABA 2,421,916; SV 3,149]",
    "rack mounting hardware [SV 2,372]",
    "m6 rack screws [本品线成交词]",
    "m6 cage nuts and screws [本品线成交词]",
  ],
  "10-32": [
    "rack screws [ABA 264,795; Niche SV 36,836]",
    "10-32 rack screws [ABA 948,770; SV 9,301]",
    "server rack screws [ABA 868,979; SV 14,661]",
    "rack mount screws [ABA 961,637; SV 13,918]",
    "network rack screws [ABA 2,076,303; SV 5,961]",
    "rack screws 10-32 [ABA 2,648,366; SV 3,731]",
    "10/32 rack screws [SV 3,234]",
    "rackmount screws [ABA 2,421,916; SV 3,149]",
  ],
  "12-24": [
    "rack screws [ABA 264,795; Niche SV 36,836]",
    "server rack screws [ABA 868,979; SV 14,661]",
    "rack mount screws [ABA 961,637; SV 13,918]",
    "network rack screws [ABA 2,076,303; SV 5,961]",
    "rackmount screws [ABA 2,421,916; SV 3,149]",
    "rack mounting hardware [SV 2,372]",
    "12-24 rack screws [本品线9组订单; 无新ASIN精确反查]",
    "network rack screws 12-24 [本品线成交词]",
  ],
};

const finalTerms = {
  M6: "rackmount audio studio data center telecom enclosure patch bay adapter insert replacement fasteners machine bolt",
  "10-32": "rackmount studio recording data center telecom enclosure patch bay machine accessory replacement fasteners",
  "12-24": "rackmount studio recording data center telecom enclosure patch bay machine accessory replacement fasteners",
};

const exclusions = {
  M6: "排除10-32、12-24、universal fit、3/4 inch、品牌词及错误孔型；M6子体只保留方孔/无螺纹导轨语义",
  "10-32": "排除M6、12-24、cage nut、square-hole、universal fit及未确认长度；仅匹配10-32预攻丝导轨",
  "12-24": "排除M6、10-32、cage nut、square-hole、universal fit及未确认长度；仅匹配12-24预攻丝导轨",
};

const sourceStatus = "产品线成交搜索词+ABA/类目竞品流量词；未发现B0G41ZRVTQ新ASIN卖家精灵精确反查导出";

function styleTitle(sheet, range, text, subtitle) {
  sheet.showGridLines = false;
  sheet.getRange(range).merge();
  sheet.getRange(range).values = [[text]];
  sheet.getRange(range).format = {
    fill: "#17324D",
    font: { bold: true, color: "#FFFFFF", size: 16 },
    verticalAlignment: "center",
  };
  const [start, end] = range.split(":");
  const row = Number(start.match(/\d+/)[0]);
  const endCol = end.match(/[A-Z]+/)[0];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).merge();
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).values = [[subtitle]];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).format = {
    fill: "#E8F0F4",
    font: { color: "#334E5C", italic: true },
    wrapText: true,
    verticalAlignment: "center",
  };
}

function styleHeader(range) {
  range.format = {
    fill: "#0F6B78",
    font: { bold: true, color: "#FFFFFF" },
    wrapText: true,
    verticalAlignment: "center",
    borders: { preset: "all", style: "thin", color: "#B8C8D1" },
  };
}

function styleBody(range) {
  range.format = {
    font: { color: "#243746", size: 9 },
    wrapText: true,
    verticalAlignment: "top",
    borders: { preset: "all", style: "thin", color: "#D7E0E5" },
  };
}

const searchSheet = workbook.worksheets.add("Search Terms");
styleTitle(
  searchSheet,
  "A1:P1",
  "B0G41ZRVTQ Search Terms 分配表",
  "规则：先用成交搜索词确认买家语言，再用ABA/类目竞品流量词补充词根；删除Title、Highlights、Bullets和Description已覆盖词；严格隔离M6、10-32、12-24规格。新ASIN卖家精灵精确反查缺失，不冒充已验证流量词",
);

const outputHeaders = [
  "父ASIN", "ASIN", "SKU", "变体", "兼容体系", "用户搜索词Top10", "成交证据口径",
  "流量词参考", "流量词证据范围", "前台已覆盖词根", "最终Search Terms", "ASCII字节",
  "规格与风险排除", "证据等级", "新ASIN卖家精灵状态", "发布状态",
];
searchSheet.getRange("A4:P4").values = [outputHeaders];

const outputRows = [];
for (let rowIndex = 4; rowIndex < values.length; rowIndex += 1) {
  const row = values[rowIndex];
  const asin = String(row[asinCol] ?? "");
  if (!asin) continue;
  const variant = String(row[headerIndex.get("变体结构")] ?? "");
  const family = variantFamily(variant);
  const listing = listingMap.get(asin) ?? {};
  const frontend = [row[titleCol], row[highlightCol], ...bulletCols.map((col) => row[col]), row[descriptionCol]].join(" ");
  const normalizedFrontend = normalize(frontend);
  const roots = family === "M6"
    ? ["m6", "rack screws", "cage nuts", "square hole", "server", "network", "av", "patch panel", "equipment", "mounting", "hardware"]
    : [family, "rack screws", "nylon washers", "pre threaded rails", "server", "network", "av", "audio", "patch panels", "equipment", "mounting", "hardware"];
  const covered = roots.filter((root) => normalize(root).split(" ").every((token) => normalizedFrontend.split(" ").includes(token)));
  const terms = finalTerms[family];
  const exactStatus = "缺失：现有卖家精灵总表未命中父体/12个子体；当前使用旧同款成交词与ABA/竞品类目词池";
  outputRows.push([
    "B0G41ZRVTQ",
    asin,
    plain(listing.SKU),
    variant,
    family === "M6" ? "M6 cage-nut：方孔/无螺纹导轨" : `${family}：匹配预攻丝导轨`,
    buyerTop10[family].join("\n"),
    "机柜螺丝历史广告成交词；订单组来自专项汇总，非本次12个新ASIN逐子体归因",
    trafficPool[family].join("\n"),
    family === "10-32"
      ? "ABA排名+Niche搜索量；B0G41XLVTY仅在Niche商品池出现，未形成逐词精确反查"
      : "ABA排名+Niche搜索量+同类竞品流量方向；非新ASIN卖家精灵精确反查",
    covered.join(", "),
    terms,
    null,
    exclusions[family],
    "B：成交语言与市场流量方向一致；精确ASIN卖家精灵证据待补",
    exactStatus,
    "可发布候选；新ASIN精确反查到位后再做增量替换，不必推翻当前结构",
  ]);

  row[searchCol] = terms;
  row[keywordStatusCol] = sourceStatus;
  row[releaseCol] = "ready_candidate；Search Terms已按成交词+ABA/类目词去重，待新ASIN卖家精灵精确反查增量复核";
  copySheet.getRangeByIndexes(rowIndex, searchCol, 1, 1).values = [[row[searchCol]]];
  copySheet.getRangeByIndexes(rowIndex, keywordStatusCol, 1, 1).values = [[row[keywordStatusCol]]];
  copySheet.getRangeByIndexes(rowIndex, releaseCol, 1, 1).values = [[row[releaseCol]]];
}

searchSheet.getRangeByIndexes(4, 0, outputRows.length, outputHeaders.length).values = outputRows;
for (let excelRow = 5; excelRow < 5 + outputRows.length; excelRow += 1) {
  searchSheet.getRange(`L${excelRow}`).formulas = [[`=LEN(K${excelRow})`]];
}
styleHeader(searchSheet.getRange("A4:P4"));
styleBody(searchSheet.getRange(`A5:P${4 + outputRows.length}`));
searchSheet.getRange(`A5:P${4 + outputRows.length}`).format.rowHeight = 165;
searchSheet.getRange(`L5:L${4 + outputRows.length}`).format = {
  fill: "#E7F4EC",
  font: { bold: true, color: "#1E5B3A" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "all", style: "thin", color: "#D7E0E5" },
};
searchSheet.getRange(`N5:P${4 + outputRows.length}`).format.fill = "#FFF4D6";
searchSheet.getRange("A4:P4").format.rowHeight = 34;
searchSheet.getRange("A1:P1").format.rowHeight = 28;
searchSheet.getRange("A2:P2").format.rowHeight = 42;
searchSheet.freezePanes.freezeRows(4);
searchSheet.freezePanes.freezeColumns(2);
searchSheet.getRange("A:A").format.columnWidth = 14;
searchSheet.getRange("B:B").format.columnWidth = 14;
searchSheet.getRange("C:C").format.columnWidth = 13;
searchSheet.getRange("D:D").format.columnWidth = 27;
searchSheet.getRange("E:E").format.columnWidth = 24;
searchSheet.getRange("F:F").format.columnWidth = 35;
searchSheet.getRange("G:G").format.columnWidth = 28;
searchSheet.getRange("H:H").format.columnWidth = 40;
searchSheet.getRange("I:I").format.columnWidth = 30;
searchSheet.getRange("J:J").format.columnWidth = 28;
searchSheet.getRange("K:K").format.columnWidth = 38;
searchSheet.getRange("L:L").format.columnWidth = 11;
searchSheet.getRange("M:M").format.columnWidth = 34;
searchSheet.getRange("N:N").format.columnWidth = 26;
searchSheet.getRange("O:O").format.columnWidth = 34;
searchSheet.getRange("P:P").format.columnWidth = 34;

const detailStart = 19;
searchSheet.getRange(`A${detailStart}:H${detailStart}`).merge();
searchSheet.getRange(`A${detailStart}:H${detailStart}`).values = [["用户搜索词证据摘要"]];
searchSheet.getRange(`I${detailStart}:P${detailStart}`).merge();
searchSheet.getRange(`I${detailStart}:P${detailStart}`).values = [["流量词与来源边界"]];
styleHeader(searchSheet.getRange(`A${detailStart}:H${detailStart}`));
styleHeader(searchSheet.getRange(`I${detailStart}:P${detailStart}`));

const buyerRows = sourceData["机柜螺丝核心词"].sheets.Sheet3.slice(2)
  .filter((row) => row[0])
  .map((row) => [row[0], Number(row[1] ?? 0), row[2] ?? ""]);
searchSheet.getRange(`A${detailStart + 1}:C${detailStart + 1}`).values = [["核心成交词组", "订单数", "原始词组"]];
searchSheet.getRangeByIndexes(detailStart + 1, 0, buyerRows.length, 3).values = buyerRows;
styleHeader(searchSheet.getRange(`A${detailStart + 1}:C${detailStart + 1}`));
styleBody(searchSheet.getRange(`A${detailStart + 2}:C${detailStart + 1 + buyerRows.length}`));
searchSheet.getRange(`B${detailStart + 2}:B${detailStart + 1 + buyerRows.length}`).format.numberFormat = "#,##0";

const nicheRows = sourceData.rack_screws_SQP.sheets["Niche源数据"].slice(1)
  .filter((row) => row[0])
  .map((row) => [row[0], Number(row[1] ?? 0), Number(row[5] ?? 0), Number(row[12] ?? 0), row[7] ?? "", row[9] ?? "", row[11] ?? ""]);
searchSheet.getRange(`I${detailStart + 1}:O${detailStart + 1}`).values = [["关键词", "360天搜索量", "搜索转化率", "估算搜索订单", "Top点击ASIN1", "Top点击ASIN2", "Top点击ASIN3"]];
searchSheet.getRangeByIndexes(detailStart + 1, 8, nicheRows.length, 7).values = nicheRows;
styleHeader(searchSheet.getRange(`I${detailStart + 1}:O${detailStart + 1}`));
styleBody(searchSheet.getRange(`I${detailStart + 2}:O${detailStart + 1 + nicheRows.length}`));
searchSheet.getRange(`J${detailStart + 2}:J${detailStart + 1 + nicheRows.length}`).format.numberFormat = "#,##0";
searchSheet.getRange(`K${detailStart + 2}:K${detailStart + 1 + nicheRows.length}`).format.numberFormat = "0.0%";
searchSheet.getRange(`L${detailStart + 2}:L${detailStart + 1 + nicheRows.length}`).format.numberFormat = "#,##0.0";

const sourceNoteRow = Math.max(detailStart + 2 + buyerRows.length, detailStart + 2 + nicheRows.length) + 2;
searchSheet.getRange(`A${sourceNoteRow}:P${sourceNoteRow}`).merge();
searchSheet.getRange(`A${sourceNoteRow}:P${sourceNoteRow}`).values = [[
  "来源：C:/Users/Administrator/Desktop/2026/机柜螺丝/机柜螺丝出单词-1.xlsx；C:/Users/Administrator/Desktop/2026/出单词+关键词对应ASIN/机柜螺丝核心词.xlsx；C:/Users/Administrator/Desktop/2026/screwish店铺拓品调研/rack screws细分市场分析SQP.xlsx。现有产品listing优化Top10与卖家精灵总表均未覆盖B0G41ZRVTQ，因此本表不把类目词标记为新ASIN已验证流量词",
]];
searchSheet.getRange(`A${sourceNoteRow}:P${sourceNoteRow}`).format = {
  fill: "#EEF3F6",
  font: { color: "#405865", italic: true, size: 9 },
  wrapText: true,
  verticalAlignment: "center",
};
searchSheet.getRange(`A${sourceNoteRow}:P${sourceNoteRow}`).format.rowHeight = 42;

copySheet.getRange("Z4").values = [["Backend Search Terms（成交词+流量词去重版）"]];
copySheet.getRange("AA4").values = [["关键词证据状态"]];

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const inspection = await workbook.inspect({
  kind: "table",
  range: `Search Terms!A1:P${sourceNoteRow}`,
  include: "values,formulas",
  tableMaxRows: 18,
  tableMaxCols: 16,
  maxChars: 18000,
});
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(JSON.stringify({
  outputPath,
  asinCount: outputRows.length,
  maxSearchTermBytes: Math.max(...outputRows.map((row) => Buffer.byteLength(row[10], "utf8"))),
  inspection: inspection.ndjson,
  errors: errors.ndjson,
}, null, 2));
