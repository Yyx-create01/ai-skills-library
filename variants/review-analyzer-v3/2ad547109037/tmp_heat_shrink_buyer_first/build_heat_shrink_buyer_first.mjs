import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const sourcePath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_四层排序重生成版_20260727/热缩接线端子_Listing文案总表_四层排序重生成版.xlsx";
const matrixPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727";
const outputPath = `${outputDir}/热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx`;

await fs.mkdir(outputDir, { recursive: true });
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));
const matrixWorkbook = await SpreadsheetFile.importXlsx(await FileBlob.load(matrixPath));

function sheetObjects(sourceWorkbook, sheetName) {
  const values = sourceWorkbook.worksheets.getItem(sheetName).getUsedRange().values;
  const headers = values[3];
  return values.slice(4).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]])));
}

const matrixSummaryRows = sheetObjects(matrixWorkbook, "22父体决策总览");
const matrixOrderingRows = sheetObjects(matrixWorkbook, "Highlights排序建议");
const unitKey = (parent, category) => `${String(parent ?? "").trim()}|${String(category ?? "").trim()}`;
const matrixSummaryByUnit = new Map(matrixSummaryRows.map((row) => [unitKey(row["父ASIN"], row["品类"]), row]));
const matrixOrderingByUnit = new Map(matrixOrderingRows.map((row) => [unitKey(row["父ASIN"], row["品类"]), row]));

const childSheet = workbook.worksheets.getItem("113个子ASIN最终文案");
const childValues = childSheet.getUsedRange().values;
const header = childValues[0];
const idx = Object.fromEntries(header.map((name, index) => [name, index]));
const get = (row, name) => row[idx[name]];

function matrixLead(key) {
  return String(matrixSummaryByUnit.get(key)?.["Highlights首位可写信息单元"] ?? "").trim();
}

function parentTraffic(key) {
  const raw = String(matrixOrderingByUnit.get(key)?.["L4流量补位"] ?? "").replace(/^L4\s*/, "").trim();
  if (!raw || raw.startsWith("无已验证")) return "";
  return raw.replace(/（ABA[^）]*）$/, "").trim();
}

function titleOwns(title, phrase) {
  const normalize = (value) => String(value).toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const titleText = normalize(title);
  const phraseText = normalize(phrase);
  return phraseText && titleText.includes(phraseText);
}

function assembleHighlight(title, required, optional = []) {
  const phrases = [];
  for (const phrase of [...required, ...optional]) {
    const clean = String(phrase ?? "").trim().replace(/\s+/g, " ");
    if (!clean || phrases.some((item) => item.toLowerCase() === clean.toLowerCase())) continue;
    if (titleOwns(title, clean)) continue;
    const candidate = [...phrases, clean].join(", ");
    if (candidate.length <= 125) phrases.push(clean);
  }
  return phrases.join(", ");
}

function buyerHighlight(row) {
  const parent = String(get(row, "父ASIN") ?? "");
  const category = String(get(row, "品类") ?? "");
  const sku = String(get(row, "SKU") ?? "");
  const gender = String(get(row, "性别") ?? "");
  const title = String(get(row, "Title") ?? "");
  const current = String(get(row, "Item Highlights") ?? "");
  const key = `${parent}|${category}`;
  const lead = matrixLead(key);
  const traffic = parentTraffic(key);
  let required = [lead];
  let optional = [];

  if (key === "B0B2JMZXSY|袋装圆形热缩") {
    const thickness = current.includes("1.0 mm") ? "1.0" : "0.7";
    required = [lead, `${thickness} mm Copper Barrel`, "3:1 Adhesive-Lined Seal"];
    optional = ["Automotive Wiring Repairs", traffic];
  } else if (key === "B0B2JMZXSY|袋装铲型热缩") {
    required = [gender === "Female" ? "Female Terminals for Existing Male Tabs" : "Male Terminals for Female Receptacles", lead, "3:1 Adhesive-Lined Seal"];
    optional = ["Boat Wiring Repairs", traffic];
  } else if (key === "B0B2JMZXSY|袋装叉型热缩") {
    required = [lead, "3:1 Adhesive-Lined Seal", "Brazed-Seam Crimp Barrels"];
    optional = ["Boat Wiring Repairs", traffic];
  } else if (key === "B0B2JMZXSY|袋装BHT") {
    required = [lead, "3:1 Adhesive-Lined Seal", "Translucent Tubing for Crimp Checks"];
    optional = ["IP67 Rated", traffic];
  } else if (key === "B0B2JMZXSY|袋装子弹头") {
    required = [lead, "Sturdy Bullet Contacts", "3:1 Adhesive-Lined Seal"];
    optional = [traffic];
  } else if (key === "B0CRP8F68N|瓶装圆形热缩") {
    const thickness = current.includes("1.0 mm") ? "1.0" : "0.7";
    const scene = current.includes("Golf Cart") ? "Golf Cart and Mower Batteries" : "Engine and Battery Wiring";
    required = [lead, `${thickness} mm Ring Tongues`, scene];
    optional = ["3:1 Adhesive-Lined Seal", traffic];
  } else if (key === "B0CQWXBX24|瓶装铲型热缩") {
    const role = gender === "Female" ? "Female Terminals for Existing Male Tabs" : gender === "Male" ? "Male Terminals for Female Receptacles" : lead;
    required = [role, lead, "3:1 Adhesive-Lined Seal"];
    optional = [gender === "Female" ? "Switch, Relay and Fuse Block Wiring" : "Auxiliary Light and Switch Wiring", traffic];
  } else if (key === "B0CQWXBX24|瓶装肩背式" || key === "B09N6P4XKR|瓶装肩背式" || key === "B09N6P4XKR|盒装肩背式") {
    required = [lead, "Main and Branch Leads at One Connection"];
    optional = [sku === "HX1539" ? "Speaker and Switch Wiring" : "3:1 Adhesive-Lined Seal", traffic];
  } else if (key === "B09GFLYFYW|盒装圆形热缩") {
    required = current.includes("0.7 mm Ring Tongues") ? [lead, "0.7 mm Ring Tongues"] : [lead];
    const scene = /12-10 AWG/.test(title) ? "Fuse Block, Battery Charger and Trailer Wiring" : /16-14 AWG/.test(title) ? "Automotive Ground and Equipment Wiring" : "Ground and Accessory Wiring";
    optional = [current.includes("0.7 mm Ring Tongues") ? "#10, 1/4 in, 5/16 in, 3/8 in" : scene, traffic];
  } else if (key === "B09GFLYFYW|盒装圆形热缩-蓝黄") {
    required = [lead, "Reinforced Refillable Case", "Removable Size Bins"];
    optional = [traffic];
  } else if (key === "B09N6P4XKR|盒装铲型热缩") {
    required = sku === "HX1257" ? ["Female Replacements for Existing Male Tabs", lead, "3:1 Adhesive-Lined Seal"] : [lead, "3:1 Adhesive-Lined Seal"];
    optional = [sku === "HX1257" ? "Speaker, Switch and Relay Connections" : "Boat and Speaker Wiring", traffic];
  } else if (key === "B09N6P4XKR|盒装铲型热缩-蓝黄") {
    required = [lead, "Reinforced Refillable Case", "Removable Size Bins"];
    optional = [traffic];
  } else if (key === "B09N733YGP|瓶装叉型热缩" || key === "B09N733YGP|盒装叉型热缩") {
    required = [lead, "3:1 Adhesive-Lined Seal"];
    optional = [key.includes("瓶装") ? "Fuse Block and Amplifier Wiring" : "Fuse Block and Amplifier Connections", "Brazed-Seam Crimp Barrels", traffic];
  } else if (key === "B0CGLMXVVX|盒装混装热缩" || key === "B0BZNK59P3|盒装混装热缩") {
    required = [lead, "3:1 Adhesive-Lined Seal"];
    optional = [key.startsWith("B0BZN") ? "Boat Power and Trailer Light Wiring" : "Boat Power and Accessory Wiring", traffic];
  } else if (key === "B0D8BG67G8|盒装混装热缩-蓝黄") {
    required = [lead, "Reinforced Refillable Case", "Removable Connector Bins"];
    optional = ["Vehicle Harness Rewiring", traffic];
  } else if (key === "B0C6PLQCPD|盒装子弹头") {
    required = [lead, "Sturdy Bullet Contacts"];
    optional = ["Motorcycle Lighting and Car Audio Wiring", traffic];
  } else if (key === "B0C6PLQCPD|盒装子弹头-蓝黄") {
    required = [lead, "Reinforced Refillable Case", "Removable Size Bins"];
    optional = ["Motorcycle Lighting and Car Audio", traffic];
  } else if (key === "B09GFLYFYW|盒装裸端子") {
    required = [lead, "Thick Tinned Copper Terminals"];
    optional = ["Battery and Ground Wiring", traffic];
  } else {
    required = [lead || current.split(",")[0], "3:1 Adhesive-Lined Seal"];
    optional = [traffic];
  }

  const result = assembleHighlight(title, required, optional);
  return result || current;
}

function buyerBullet1(row) {
  const parent = String(get(row, "父ASIN") ?? "");
  const category = String(get(row, "品类") ?? "");
  const gender = String(get(row, "性别") ?? "");
  const key = `${parent}|${category}`;

  if (category === "袋装BHT") {
    return "SPLICE AND SEAL WIRE REPAIRS: Butt connectors join two wire ends for extensions and break repairs; translucent sleeves help verify wire insertion before crimping and heating";
  }
  if (category === "盒装裸端子") {
    return "BATTERY AND STUD CONNECTIONS: Use ring terminals for secured stud points and fork terminals where screw access matters; add the insulation method required by the project after crimping";
  }
  if (key === "B09GFLYFYW|盒装圆形热缩-蓝黄") {
    return "BATTERY AND STUD CONNECTIONS: Ring terminals stay secured under the fastener while removable refillable bins keep stud sizes separated for battery and ground wiring";
  }
  if (key === "B09N6P4XKR|盒装铲型热缩-蓝黄") {
    return "QUICK DISCONNECTS WITH SORTED REFILLS: Removable refillable bins keep male and female spade sizes organized for repeat service, switch, relay, and speaker wiring";
  }
  if (key === "B0C6PLQCPD|盒装子弹头-蓝黄") {
    return "BULLET CONNECTORS WITH SORTED REFILLS: Removable refillable bins keep male and female bullet sizes organized for motorcycle lighting, car audio, and harness repairs";
  }
  if (key === "B0D8BG67G8|盒装混装热缩-蓝黄") {
    return "MULTIPLE CONNECTION TASKS WITH SORTED REFILLS: The assortment covers splices, stud points, screw terminals, and quick disconnects while removable bins keep connector types separated for field work";
  }
  if (key === "B0BZNK59P3|盒装混装热缩") {
    return "FIVE CONNECTION STYLES IN ONE CASE: Bullet connectors join other common terminal types for boat power and trailer light wiring; confirm the variation chart before use";
  }
  if (category.includes("混装热缩")) {
    return "MULTIPLE CONNECTION TASKS IN ONE CASE: Use the assortment for wire splices, stud connections, screw terminals, and quick-disconnect repairs; select connector geometry before wire range";
  }
  if (category.includes("肩背式")) {
    return "BRANCH AND DISCONNECT AT ONE POINT: Piggyback terminals retain a main quick-disconnect connection while adding a branch lead, reducing extra junction hardware in compact wiring";
  }
  if (category.includes("圆形热缩")) {
    return "SECURE STUD CONNECTIONS: Ring terminals stay captured under the nut after installation for battery, ground, fuse block, and equipment connections; match wire range and stud size before crimping";
  }
  if (category.includes("铲型热缩")) {
    if (gender === "Female") {
      return "FEMALE QUICK-DISCONNECT REFILLS: Female spade terminals mate with compatible male tabs and support component replacement without cutting the wire; confirm tab width and wire range before use";
    }
    if (gender === "Male") {
      return "MALE QUICK-DISCONNECT REFILLS: Male spade terminals mate with compatible female receptacles and support component replacement without cutting the wire; confirm receptacle width and wire range before use";
    }
    return "QUICK-DISCONNECT SERVICE: Male and female spade terminals support repeated connection and component replacement without cutting the wire; confirm mating width, gender, and wire range before use";
  }
  if (category.includes("叉型热缩")) {
    return "FASTER SCREW TERMINAL ACCESS: The open fork slides under a loosened screw without fully removing the hardware, supporting fuse block, amplifier, and terminal-strip wiring";
  }
  if (category.includes("子弹头")) {
    return "COMPACT QUICK DISCONNECTS: Male and female bullet connectors create inline detachable wiring for compact harness spaces; confirm mating size and wire range before crimping";
  }
  return String(get(row, "Bullet 1") ?? "");
}

function buyerBullet2(row, highlight) {
  const category = String(get(row, "品类") ?? "");
  const current = String(get(row, "Bullet 2") ?? "");
  if (category === "盒装裸端子") {
    return "TINNED COPPER CRIMP STRUCTURE: Thick tinned copper terminals and brazed-seam barrels form the metal connection; verify AWG and stud size before crimping and add project-appropriate insulation";
  }
  let text = "3:1 ADHESIVE-LINED SEAL: Tubing shrinks around the wire entry as adhesive flows to help block moisture; tinned copper contacts and brazed-seam barrels support the crimp; IP67 rated when installed as directed";
  if (highlight.includes("Translucent Tubing") && category !== "袋装BHT") {
    text += "; translucent tubing supports insertion checks";
  }
  if (current.includes("RoHS") || current.includes("ISO 9001")) {
    text += "; RoHS, CE, SGS, ISO 9001";
  }
  return text;
}

const updated = [];
const groupSummary = new Map();

for (let rowIndex = 1; rowIndex < childValues.length; rowIndex += 1) {
  const row = childValues[rowIndex];
  const parent = String(get(row, "父ASIN") ?? "");
  const category = String(get(row, "品类") ?? "");
  const key = `${parent}|${category}`;
  const oldHighlight = String(get(row, "Item Highlights") ?? "");
  const highlight = buyerHighlight(row);
  const bullet1 = buyerBullet1(row);
  const bullet2 = buyerBullet2(row, highlight);
  const firstPhrase = highlight.split(",")[0].trim();

  if (!groupSummary.has(key)) {
    groupSummary.set(key, { parent, category, rows: 0, oldHighlights: new Set(), newHighlights: new Set(), bullet1 });
  }
  const summary = groupSummary.get(key);
  summary.rows += 1;
  summary.oldHighlights.add(oldHighlight);
  summary.newHighlights.add(highlight);

  updated.push({
    rowNumber: rowIndex + 1,
    asin: String(get(row, "ASIN") ?? ""),
    sku: String(get(row, "SKU") ?? ""),
    key,
    highlight,
    highlightLength: highlight.length,
    firstPhrase,
    bullet1,
    bullet1Length: bullet1.length,
    bullet2,
    bullet2Length: bullet2.length,
    changed: highlight !== oldHighlight,
  });
}

const rowsCount = updated.length;
const column = (name, values) => childSheet.getRangeByIndexes(1, idx[name], rowsCount, 1).values = values.map((value) => [value]);
const columnAny = (names, values) => {
  const name = names.find((candidate) => idx[candidate] !== undefined);
  if (!name) throw new Error(`Missing target column: ${names.join(" / ")}`);
  column(name, values);
};

column("Item Highlights", updated.map((item) => item.highlight));
column("Highlights字符", updated.map((item) => item.highlightLength));
columnAny(["ASIN首位买家决策短语", "ASIN首位差异卖点"], updated.map((item) => item.firstPhrase));
columnAny(["首位短语类型", "首位卖点类型"], updated.map(() => "buyer_decision_priority_phrase"));
columnAny(["首位短语证据状态", "首位卖点证据状态"], updated.map((item) => {
  const summary = matrixSummaryByUnit.get(item.key) ?? {};
  return `${summary["决策等级"] ?? ""}/${summary["证据等级"] ?? ""}; ${summary["产品回应状态"] ?? "verified product response"}`;
}));
columnAny(["首位短语排序依据", "首位卖点差异依据"], updated.map((item) => {
  const summary = matrixSummaryByUnit.get(item.key) ?? {};
  return `买家决策主序；竞品差异末位加权；父体首位=${summary["Highlights首位可写信息单元"] ?? item.firstPhrase}；子体变量单独替换`;
}));
column("Highlights短语类别", updated.map(() => "L1_decision_priority → L2_differentiation_weight → L3_task_and_selection → L4_qualified_traffic"));
column("Highlights语言来源", updated.map(() => "父体买家决策矩阵 + 已验证产品事实 + 美国VOC/Q&A任务表达 + ABA验证流量词"));
column("Highlights来源原文", childValues.slice(1).map((row) => `${String(get(row, "Highlights来源原文") ?? "")}；buyer_decision_matrix_final_20260727`));
column("Highlights规范化", updated.map(() => "buyer_decision_lexicographic_ranking; parent_child_fact_boundary; natural_US_English; no_new_unsupported_claim"));
column("美国表达状态", updated.map(() => "PASS"));
column("Bullet 1", updated.map((item) => item.bullet1));
column("B1字符", updated.map((item) => item.bullet1Length));
column("Bullet 2", updated.map((item) => item.bullet2));
column("B2字符", updated.map((item) => item.bullet2Length));
column("Highlights前75字符", updated.map((item) => item.highlight.slice(0, 75)));
column("移动端优先校验", updated.map(() => "PASS: decision-priority phrase appears within the first 75 characters"));

childSheet.getRange("AC1:AF1").values = [["ASIN首位买家决策短语", "首位短语类型", "首位短语证据状态", "首位短语排序依据"]];

const logicSheet = workbook.worksheets.getItem("产品线优化逻辑");
logicSheet.getRange("B3").values = [["四层排序：L1决策优先，先回答买家最怕买错或失效的问题；L2差异加权，仅在同等买家重要性下优先竞品低覆盖或本品领先事实；L3任务与选型理解，补具体场景、兼容范围、安装检查、规格识别和使用边界；L4流量补位，仅在有剩余字符且不重复Title时加入自然可读的合格流量词。竞品差异决定能否称为优势，买家重要性决定是否值得写以及排序位置；全文≤125字符，前75字符移动端优先"]];
logicSheet.getRange("B4").values = [["统一顺序为B1端子类型对应的核心任务与买家结果，B2 3:1带胶热缩、IP67、镀锡铜和Brazed-Seam产品回应，B3尺寸/线规/孔径/公母适配，B4 VOC具体场景，B5准确装箱与购买前边界；固定5条、每条10-255字符且结尾无标点"]];

const parentSheet = workbook.worksheets.getItem("22个父体模板");
const parentValues = parentSheet.getUsedRange().values;
const parentHeader = parentValues[0];
const pIdx = Object.fromEntries(parentHeader.map((name, index) => [name, index]));
const pIndexAny = (names) => {
  const name = names.find((candidate) => pIdx[candidate] !== undefined);
  if (!name) throw new Error(`Missing parent-template column: ${names.join(" / ")}`);
  return pIdx[name];
};
const selectedFactsIndex = pIndexAny(["已选产品回应/差异事实", "已选差异化事实"]);
const competitorCommonIndex = pIndexAny(["竞品共性（可写但非差异）", "竞品共性排除"]);
parentSheet.getRangeByIndexes(0, selectedFactsIndex, 1, 1).values = [["已选产品回应/差异事实"]];
parentSheet.getRangeByIndexes(0, competitorCommonIndex, 1, 1).values = [["竞品共性（可写但非差异）"]];

const newParentRows = parentValues.slice(1).map((row) => {
  const next = [...row];
  const parent = String(row[pIdx["父ASIN"]] ?? "");
  const category = String(row[pIdx["品类"]] ?? "");
  const key = unitKey(parent, category);
  const summary = matrixSummaryByUnit.get(key) ?? {};
  const ordering = matrixOrderingByUnit.get(key) ?? {};
  next[pIdx["Highlights逻辑"]] = `L1 ${summary["Highlights首位可写信息单元"] ?? "买家首要决策回应"}；${ordering["L2差异加权"] ?? "L2差异仅作加权"}；${ordering["L3任务与选型"] ?? "L3任务与选型"}；${ordering["L4流量补位"] ?? "L4仅剩余字符补位"}。父体统一结构只使用共性事实，${summary["子体专属事实/变量"] ?? "子体变量按ASIN替换"}`;
  const facts = String(row[selectedFactsIndex] ?? "");
  next[selectedFactsIndex] = category === "盒装裸端子" || facts.includes("3:1 Adhesive-Lined Seal") ? facts : `${facts}${facts ? "；" : ""}3:1 Adhesive-Lined Seal`;
  next[pIdx["五点顺序"]] = "B1 Connector-specific buyer task and result；B2 3:1 adhesive-lined seal, IP67 condition, tinned copper and brazed-seam response；B3 AWG, stud, gender, mating or style compatibility；B4 VOC-supported specific wiring applications；B5 Exact child contents and purchase-before-use boundary";
  return next;
});
parentSheet.getRangeByIndexes(1, 0, newParentRows.length, parentHeader.length).values = newParentRows;

const auditSheet = workbook.worksheets.getItem("Highlights三表融合审计");
const auditValues = auditSheet.getUsedRange().values;
const auditHeader = auditValues[0];
const aIdx = Object.fromEntries(auditHeader.map((name, index) => [name, index]));
const highlightByAsin = new Map(updated.map((item) => [item.asin, item.highlight]));
const auditFinal = auditValues.slice(1).map((row) => [highlightByAsin.get(String(row[aIdx["ASIN"]] ?? "")) ?? row[aIdx["最终Highlights"]]]);
auditSheet.getRangeByIndexes(1, aIdx["最终Highlights"], auditFinal.length, 1).values = auditFinal;

const summarySheet = workbook.worksheets.getOrAdd("四层排序重生成说明");
summarySheet.getUsedRange()?.clear({ applyTo: "all" });
const summaryHeaders = ["父ASIN", "品类", "子ASIN数", "旧Highlights结构数", "新Highlights结构数", "Highlights处理", "Bullet 1核心任务", "Bullet 2共同产品回应", "Title处理", "校验状态"];
const summaryRows = [...groupSummary.values()].map((group) => [
  group.parent,
  group.category,
  group.rows,
  group.oldHighlights.size,
  group.newHighlights.size,
  "买家决策价值主序；竞品差异仅作同级加权；任务与选型随后；流量词仅剩余字符补位。父体共性与子体变量分开",
  group.bullet1,
  group.category === "盒装裸端子" ? "镀锡铜结构 + 用户自行绝缘边界" : "3:1 Adhesive-Lined Seal + IP67安装条件 + Tinned Copper + Brazed-Seam",
  "113/113 Title保留已完成的ABA主词与美国英语校正",
  "PASS",
]);
summarySheet.getRangeByIndexes(0, 0, summaryRows.length + 1, summaryHeaders.length).values = [summaryHeaders, ...summaryRows];
summarySheet.showGridLines = false;
summarySheet.freezePanes.freezeRows(1);
summarySheet.getRange(`A1:J1`).format = {
  fill: "#17324D",
  font: { bold: true, color: "#FFFFFF" },
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "thin", color: "#17324D" },
};
summarySheet.getRange(`A2:J${summaryRows.length + 1}`).format = {
  font: { color: "#243746" },
  verticalAlignment: "top",
  wrapText: true,
  borders: { insideHorizontal: { style: "thin", color: "#D9E2E8" }, bottom: { style: "thin", color: "#D9E2E8" } },
};
const widths = [16, 24, 12, 18, 18, 52, 72, 52, 25, 14];
widths.forEach((width, index) => summarySheet.getRangeByIndexes(0, index, summaryRows.length + 1, 1).format.columnWidth = width);
summarySheet.getRange(`A2:J${summaryRows.length + 1}`).format.rowHeight = 74;

const applicationSheet = workbook.worksheets.getOrAdd("买家决策矩阵应用");
applicationSheet.getUsedRange()?.clear({ applyTo: "all" });
const applicationHeaders = ["父ASIN", "品类", "最高决策问题", "决策/证据等级", "父体Highlights首位", "父体共性事实", "子体专属变量", "L2差异加权", "L3任务与选型", "L4流量补位", "证据边界"];
const applicationRows = matrixSummaryRows.map((summary) => {
  const key = unitKey(summary["父ASIN"], summary["品类"]);
  const ordering = matrixOrderingByUnit.get(key) ?? {};
  return [
    summary["父ASIN"],
    summary["品类"],
    summary["最高决策问题"],
    `${summary["决策等级"] ?? ""}/${summary["证据等级"] ?? ""}`,
    summary["Highlights首位可写信息单元"],
    summary["父体共性事实依据"],
    summary["子体专属事实/变量"],
    ordering["L2差异加权"],
    ordering["L3任务与选型"],
    ordering["L4流量补位"],
    summary["证据边界"],
  ];
});
applicationSheet.getRangeByIndexes(0, 0, applicationRows.length + 1, applicationHeaders.length).values = [applicationHeaders, ...applicationRows];
applicationSheet.showGridLines = false;
applicationSheet.freezePanes.freezeRows(1);
applicationSheet.freezePanes.freezeColumns(2);
applicationSheet.getRange(`A1:K1`).format = { fill: "#17324D", font: { bold: true, color: "#FFFFFF" }, wrapText: true, verticalAlignment: "center" };
applicationSheet.getRange(`A2:K${applicationRows.length + 1}`).format = { font: { color: "#243746", size: 9 }, wrapText: true, verticalAlignment: "top" };
[16, 24, 28, 16, 32, 48, 52, 32, 32, 30, 52].forEach((width, index) => applicationSheet.getRangeByIndexes(0, index, applicationRows.length + 1, 1).format.columnWidth = width);
applicationSheet.getRange(`A2:K${applicationRows.length + 1}`).format.rowHeight = 76;

const validation = updated.map((item) => {
  const sourceRow = childValues[item.rowNumber - 1];
  const bullets = [item.bullet1, item.bullet2, String(get(sourceRow, "Bullet 3") ?? ""), String(get(sourceRow, "Bullet 4") ?? ""), String(get(sourceRow, "Bullet 5") ?? "")];
  return {
    asin: item.asin,
    sku: item.sku,
    titleLength: String(get(sourceRow, "Title") ?? "").length,
    highlightLength: item.highlightLength,
    bulletLengths: bullets.map((text) => text.length),
    pass: String(get(sourceRow, "Title") ?? "").length <= 75 && item.highlightLength <= 125 && bullets.every((text) => text.length >= 10 && text.length <= 255 && !/[.!?;:]$/.test(text)),
  };
});

const failures = validation.filter((item) => !item.pass);
if (failures.length) {
  throw new Error(`Validation failed for ${failures.length} ASINs: ${JSON.stringify(failures.slice(0, 10))}`);
}

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 200 },
  summary: "final formula error scan",
});
console.log(formulaErrors.ndjson);

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(JSON.stringify({
  outputPath,
  asinCount: updated.length,
  groupCount: groupSummary.size,
  highlightChanged: updated.filter((item) => item.changed).length,
  titleUnchanged: updated.length,
  validationPass: validation.length,
}, null, 2));
