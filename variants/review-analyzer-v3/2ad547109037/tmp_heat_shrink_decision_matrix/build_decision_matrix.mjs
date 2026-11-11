import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const ROOT = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const INPUTS = {
  vocJson: `${ROOT}/output/热缩接线端子_专项VOC_20260722_深度版/热缩接线端子_父体深度VOC数据.json`,
  alexaJson: `${ROOT}/tmp_heat_shrink_decision_matrix/feishu_alexa_raw.json`,
  listing: `${ROOT}/output/热缩接线端子_listing文案优化_四层排序重生成版_20260727/热缩接线端子_Listing文案总表_四层排序重生成版.xlsx`,
  vocSummary: `${ROOT}/output/热缩接线端子_父体VOC差异化汇总_20260724/22父体热缩接线端子VOC差异化卖点分类总结.xlsx`,
  ownFacts: "C:/Users/Administrator/Desktop/项目文件/自有热缩接线端子_ASIN卖点矩阵_实际来源版.xlsx",
  competitor: `${ROOT}/output/heat-shrink-competitor-selling-points-20260724/热缩接线端子竞品_65个ASIN卖点表.xlsx`,
};
const OUTPUT_DIR = `${ROOT}/output/热缩接线端子_22父体买家决策价值证据矩阵_20260727`;
const OUTPUT_PATH = `${OUTPUT_DIR}/22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx`;
const PREVIEW_DIR = `${ROOT}/tmp_heat_shrink_decision_matrix/previews`;

const voc = JSON.parse(await fs.readFile(INPUTS.vocJson, "utf8"));
const alexaRows = JSON.parse(await fs.readFile(INPUTS.alexaJson, "utf8"));

async function importWorkbook(filePath) {
  return SpreadsheetFile.importXlsx(await FileBlob.load(filePath));
}

const listingWb = await importWorkbook(INPUTS.listing);
const vocSummaryWb = await importWorkbook(INPUTS.vocSummary);
const ownFactsWb = await importWorkbook(INPUTS.ownFacts);
const competitorWb = await importWorkbook(INPUTS.competitor);

function objectsFromSheet(workbook, sheetName) {
  const values = workbook.worksheets.getItem(sheetName).getUsedRange().values;
  const headers = values[0].map((value) => String(value ?? ""));
  return values.slice(1).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]])));
}

const parentTemplateRows = objectsFromSheet(listingWb, "22个父体模板");
const childRows = objectsFromSheet(listingWb, "113个子ASIN最终文案");
const diffRows = objectsFromSheet(listingWb, "Highlights差异化矩阵");
const previousVocRows = objectsFromSheet(vocSummaryWb, "22个父体汇总");
const ownFactRows = objectsFromSheet(ownFactsWb, "ASIN实际卖点矩阵");
const competitorRows = objectsFromSheet(competitorWb, "竞品卖点表");

const unitKey = (parent, category) => `${String(parent ?? "").trim()}|${String(category ?? "").trim()}`;
const parentByUnit = new Map(parentTemplateRows.map((row) => [unitKey(row["父ASIN"], row["品类"]), row]));
const previousByUnit = new Map(previousVocRows.map((row) => [unitKey(row["父ASIN"], row["品类"]), row]));
const childrenByUnit = new Map();
const childToUnit = new Map();
for (const row of childRows) {
  const key = unitKey(row["父ASIN"], row["品类"]);
  if (!childrenByUnit.has(key)) childrenByUnit.set(key, []);
  childrenByUnit.get(key).push(row);
  childToUnit.set(String(row["ASIN"] ?? "").trim(), key);
}

const ownFactByAsin = new Map(ownFactRows.map((row) => [String(row["ASIN"] ?? "").trim(), row]));
const competitorByAsin = new Map(competitorRows.map((row) => [String(row["ASIN"] ?? "").trim(), row]));
const diffByUnit = new Map();
for (const row of diffRows) {
  const key = unitKey(row["父ASIN"], row["品类"]);
  if (!diffByUnit.has(key)) diffByUnit.set(key, []);
  diffByUnit.get(key).push(row);
}

function decodeFeishuText(value) {
  if (value == null) return "";
  const textValue = String(value).trim();
  if (!textValue.startsWith("[")) return textValue;
  try {
    const parsed = JSON.parse(textValue);
    if (!Array.isArray(parsed)) return textValue;
    return parsed.map((item) => item?.text ?? item?.name ?? "").filter(Boolean).join(" ");
  } catch {
    return textValue;
  }
}

const questionPatterns = [
  ["waterproof_boundary", /waterproof|watertight|saltwater|marine|moisture|weather|corrosion|outdoor|water\b/i],
  ["gauge_fit", /wire gauge|awg|stud size|screw size|terminal size|dimensions?|what size|fit.*wire/i],
  ["mating_fit", /male.*female|female.*male|mating|quick disconnect|compatible|fit.*terminal|fit.*tab|receptacle/i],
  ["tool_compatibility", /crimp(?:er|ing)?|tool|die|hand strength/i],
  ["electrical_rating", /amp(?:erage)?|current|voltage|temperature|flame retardant|heat resistant/i],
  ["assortment_mix", /how many|quantity|pieces|assortment|what.*included|colors?|sizes?|male and female/i],
  ["packaging_count", /case|storage|container|bottle|package/i],
  ["instruction_selection", /easy to use|beginner|how.*use|installation|instructions?/i],
  ["core_task_fit", /automotive|boat|trailer|motorcycle|speaker|audio|battery|ground|fuse|switch|relay|wiring|application/i],
];

function classifyQuestion(question) {
  for (const [issueId, regex] of questionPatterns) {
    if (regex.test(question)) return issueId;
  }
  return "other_question";
}

const ownQuestionsByUnit = new Map();
const competitorQuestionsByCategory = new Map();
const qaDetailRows = [];
for (const row of alexaRows) {
  const asin = String(row.ASIN ?? "").trim();
  const questions = Object.entries(row)
    .filter(([key, value]) => /^问题\d+$/.test(key) && String(value ?? "").trim())
    .map(([field, value]) => ({ field, question: String(value).trim() }));
  const ownUnit = childToUnit.get(asin);
  const competitor = competitorByAsin.get(asin);
  for (const item of questions) {
    const issueId = classifyQuestion(item.question);
    if (ownUnit) {
      if (!ownQuestionsByUnit.has(ownUnit)) ownQuestionsByUnit.set(ownUnit, []);
      ownQuestionsByUnit.get(ownUnit).push({ asin, issueId, ...item });
      const [parent, category] = ownUnit.split("|");
      qaDetailRows.push(["本品", parent, category, asin, item.field, item.question, issueId]);
    } else if (competitor) {
      const category = String(competitor["品类"] ?? "").trim();
      if (!competitorQuestionsByCategory.has(category)) competitorQuestionsByCategory.set(category, []);
      competitorQuestionsByCategory.get(category).push({ asin, issueId, ...item });
      qaDetailRows.push(["竞品", "", category, asin, item.field, item.question, issueId]);
    }
  }
}

const issueMeta = {
  core_task_fit: { label: "连接方式是否完成目标任务", stage: "购买前/任务匹配", severity: 3, centrality: 3, irreversible: 3, consequence: "连接几何或任务类型选错后，即使规格相近也无法完成目标接线" },
  crimp_retention: { label: "压接后拉脱或夹持不足", stage: "安装/使用", severity: 3, centrality: 3, irreversible: 3, consequence: "导线拉脱、连接发热、返工或更换端子" },
  mating_fit: { label: "公母端插合过紧、过松或不匹配", stage: "购买前/安装", severity: 3, centrality: 3, irreversible: 3, consequence: "无法插合、连接松动，或为插合而修剪绝缘层" },
  gauge_fit: { label: "线规、孔径、叉口或尺寸不匹配", stage: "购买前/安装", severity: 3, centrality: 3, irreversible: 3, consequence: "导线装不进、螺柱套不上或压接后仍不可靠" },
  metal_deformation: { label: "金属偏薄、偏软、弯曲或开裂", stage: "安装/使用", severity: 3, centrality: 3, irreversible: 2, consequence: "压接筒开裂、插片弯曲、接触面积不足或提前失效" },
  waterproof_boundary: { label: "防水密封未形成或使用边界不清", stage: "安装/环境使用", severity: 3, centrality: 3, irreversible: 2, consequence: "水汽进入、腐蚀，或用户需要额外热缩管/液体电工胶补救" },
  durability_heat: { label: "过热、腐蚀或长期耐久失败", stage: "长期使用", severity: 3, centrality: 3, irreversible: 3, consequence: "连接退化、烧毁或必须更换" },
  electrical_rating: { label: "电流、电压、温度等电气边界不清", stage: "购买前/安全", severity: 3, centrality: 3, irreversible: 3, consequence: "错误用于超出能力范围的线路，带来发热或安全风险" },
  insulation_fit: { label: "绝缘套覆盖、尺寸或可视性问题", stage: "安装", severity: 2, centrality: 3, irreversible: 2, consequence: "导线难插入、插口被遮挡、压接无法检查或绝缘破损" },
  tool_compatibility: { label: "压线钳或钳口不兼容", stage: "安装", severity: 2, centrality: 2, irreversible: 2, consequence: "反复压接、压坏套管或无法获得可靠夹持" },
  assortment_mix: { label: "规格、颜色、公母或类型配比不适合任务", stage: "购买前/库存", severity: 2, centrality: 2, irreversible: 2, consequence: "常用规格先耗尽、关键类型不足或买到不需要的组合" },
  packaging_count: { label: "缺件、错数、混仓或收纳问题", stage: "收货/库存", severity: 2, centrality: 1, irreversible: 1, consequence: "无法按计划完成项目，需要重新分拣、补买或退货" },
  housing_breakage: { label: "塑料外壳、绝缘层或收纳盒破损", stage: "收货/安装", severity: 2, centrality: 2, irreversible: 2, consequence: "绝缘失效、端子混仓或安装中报废" },
  instruction_selection: { label: "选型或操作说明不足", stage: "购买前/安装", severity: 2, centrality: 2, irreversible: 2, consequence: "买错规格、使用错误钳口或加热不足/过度" },
  sleeve_retention: { label: "套管滑动或与金属端子脱离", stage: "安装", severity: 2, centrality: 2, irreversible: 2, consequence: "压接位置偏移、绝缘覆盖不足或连接报废" },
  other: { label: "其他明确问题", stage: "不确定", severity: 1, centrality: 1, irreversible: 1, consequence: "需要回到原评论逐条判断，不宜直接提升为主卖点" },
  other_question: { label: "其他购买前疑问", stage: "购买前", severity: 1, centrality: 1, irreversible: 1, consequence: "说明页面仍存在信息缺口，但尚未形成稳定决策问题" },
};

function coreTaskFor(category) {
  if (category.includes("BHT")) return { phrase: "Splice and Seal Wire Repairs", task: "连接两段导线，完成线路延长与断线修复", highlightLead: true };
  if (category.includes("圆形")) return { phrase: "Battery and Ground Stud Connections", task: "把导线固定到电池、接地、保险丝盒或设备螺柱", highlightLead: true };
  if (category.includes("叉型")) return { phrase: "Screw Access Without Full Removal", task: "在不完全拆下螺丝的情况下接入或检修导线", highlightLead: true };
  if (category.includes("肩背式")) return { phrase: "Branch and Disconnect at One Connection", task: "在一个快拆接点保留主连接并增加支路", highlightLead: true };
  if (category.includes("铲型")) return { phrase: "Quick Disconnects for Component Service", task: "反复拆装开关、继电器、扬声器或线束部件而无需剪线", highlightLead: true };
  if (category.includes("子弹头")) return { phrase: "Compact Inline Quick Disconnects", task: "在狭窄线束空间完成可拆卸的直线连接", highlightLead: true };
  if (category.includes("混装")) return { phrase: "Multiple Connection Tasks in One Case", task: "用一套端子覆盖直线对接、螺柱、螺丝和快拆连接", highlightLead: true };
  if (category.includes("裸端子")) return { phrase: "Battery and Stud Connections", task: "完成螺柱与螺丝端点连接，并按项目另行选择绝缘方式", highlightLead: true };
  return { phrase: "Connector Fit for the Intended Wiring Task", task: "匹配连接几何与实际接线任务", highlightLead: true };
}

function issueMap(items = []) {
  return new Map(items.filter((item) => !["insufficient", "no_failure"].includes(item.issue_id)).map((item) => [item.issue_id, item]));
}

function countQuestions(rows, issueId) {
  return rows.filter((row) => row.issueId === issueId).length;
}

function allSelectedFacts(key) {
  const parent = parentByUnit.get(key) ?? {};
  return String(parent["已选产品回应/差异事实"] ?? "").split(/[；;]/).map((item) => item.trim()).filter(Boolean);
}

function featureCounts(row, key) {
  const total = Number(row["子体总数"] ?? (childrenByUnit.get(key) ?? []).length ?? 0);
  const confirmed = Number(row["已确认子体数"] ?? 0);
  return { total, confirmed };
}

function featureAppliesToAll(row, key) {
  const { total, confirmed } = featureCounts(row, key);
  return row["本品全部子体确认"] === true || (total > 0 && confirmed >= total);
}

function selectedDiffFeatures(key) {
  return (diffByUnit.get(key) ?? []).filter((row) => featureAppliesToAll(row, key));
}

function childSpecificFeatures(key) {
  return (diffByUnit.get(key) ?? []).filter((row) => {
    const { confirmed } = featureCounts(row, key);
    return !featureAppliesToAll(row, key) && confirmed > 0 && (row["是否入选"] === true || row["事实来源"]);
  });
}

function diffStatus(row) {
  if (!row) return { label: "未建立差异证据", bonus: 0 };
  const pool = Number(row["竞品池数"] ?? 0);
  const coverage = Number(row["竞品覆盖率"] ?? NaN);
  if (!pool || Number.isNaN(coverage)) return { label: "竞品覆盖未知", bonus: 0 };
  if (pool >= 5 && coverage <= 0.2) return { label: `竞品低覆盖候选 ${Number(row["竞品Listing匹配数"] ?? 0)}/${pool}`, bonus: 2 };
  if (pool < 5 && coverage <= 0.2) return { label: `竞品低覆盖候选（样本有限 ${Number(row["竞品Listing匹配数"] ?? 0)}/${pool}）`, bonus: 1 };
  if (coverage >= 0.5) return { label: `竞品共性 ${Number(row["竞品Listing匹配数"] ?? 0)}/${pool}`, bonus: 0 };
  return { label: `部分差异 ${Number(row["竞品Listing匹配数"] ?? 0)}/${pool}`, bonus: 1 };
}

function escapeRegex(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function matchesFeatureTerm(haystack, term) {
  const normalized = String(term).toLowerCase();
  if (/^[a-z0-9]+$/i.test(normalized)) {
    return new RegExp(`\\b${escapeRegex(normalized)}\\b`, "i").test(haystack);
  }
  return haystack.includes(normalized);
}

function findFeature(key, terms) {
  const candidates = selectedDiffFeatures(key).map((row) => {
    const haystack = `${row["特性ID"] ?? ""} ${row["候选特性"] ?? ""} ${row["英文短语"] ?? ""}`.toLowerCase();
    const termIndex = terms.findIndex((term) => matchesFeatureTerm(haystack, term));
    return { row, termIndex };
  }).filter((item) => item.termIndex >= 0);
  return candidates.sort((a, b) => {
    if (a.termIndex !== b.termIndex) return a.termIndex - b.termIndex;
    const aStatus = diffStatus(a.row);
    const bStatus = diffStatus(b.row);
    return bStatus.bonus - aStatus.bonus;
  })[0]?.row ?? null;
}

function allChildrenUseMaleFemalePairs(key) {
  const children = childrenByUnit.get(key) ?? [];
  return children.length > 0 && children.every((row) => /\b(?:male\s*\/\s*female|male\s+and\s+female|female\s*\/\s*male)\b/i.test(String(row["Title"] ?? "")));
}

function metaForIssue(issueId, category) {
  const base = issueMeta[issueId] ?? issueMeta.other;
  if (issueId !== "mating_fit") return { ...base };
  if (category.includes("BHT")) return { ...base, label: "导线与直通端子内径或线规不匹配", consequence: "导线无法插入铜管、插入过松或压接后无法获得可靠夹持" };
  if (category.includes("圆形")) return { ...base, label: "螺柱、孔径或安装空间不匹配", consequence: "孔径套不上螺柱、外径干涉或安装后无法可靠固定" };
  if (category.includes("叉型")) return { ...base, label: "叉口与螺丝或接线柱不匹配", consequence: "叉口无法滑入螺丝下方，或安装后接触面积不足" };
  if (category.includes("混装")) return { ...base, label: "连接器与目标配合件不匹配", consequence: "套装有对应类型但尺寸或连接几何不适合实际设备" };
  if (category.includes("裸端子")) return { ...base, label: "孔径、叉口或安装空间不匹配", consequence: "端子无法装到目标螺柱或螺丝端点" };
  return { ...base };
}

function responseFor(issueId, key, category) {
  const facts = allSelectedFacts(key);
  const core = coreTaskFor(category);
  let feature = null;
  let phrase = "";
  let status = "产品事实不足";
  let boundary = "";
  if (issueId === "core_task_fit") {
    phrase = core.phrase;
    status = "连接器结构与任务定义已确认";
    boundary = "只能说明该连接方式的任务价值，不能替代AWG、孔径、公母和配合尺寸核对";
  } else if (issueId === "crimp_retention") {
    feature = findFeature(key, ["brazed", "barrel", "铜管", "copper barrel"]);
    phrase = String(feature?.["英文短语"] ?? facts.find((fact) => /Brazed|Barrel|Copper/i.test(fact)) ?? "Brazed-Seam Crimp Barrels");
    status = feature ? "结构事实已确认，性能回应为部分支持" : "结构事实可写，缺少独立拉力测试";
    boundary = "Brazed-Seam或铜管结构不能单独证明不会拉脱；抗拉脱需正确钳口、压接检查和拉力验证";
  } else if (issueId === "mating_fit") {
    if (category.includes("BHT")) {
      phrase = "Exact AWG and Barrel Size Selection";
      status = "逐子体线规和铜管尺寸需核对";
      boundary = "BHT直通端子没有公母插合结构；不得使用Mating Dimensions、Male/Female Fit或Quick Disconnect表达";
    } else if (category.includes("圆形")) {
      phrase = "Exact Stud and Ring Dimensions";
      status = "逐子体孔径与结构可验证";
      boundary = "环形端子没有公母插合关系；应核对孔径、外径、线规和安装空间";
    } else if (category.includes("叉型")) {
      phrase = "Exact Fork Opening and Screw Size";
      status = "逐子体叉口和螺丝适配可验证";
      boundary = "叉型端子没有公母插合关系；应核对叉口宽度、螺丝和线规";
    } else if (category.includes("肩背式")) {
      phrase = "3-Way Quick-Disconnect Geometry";
      status = "三路结构已确认，配合松紧需测试";
      boundary = "三路分支功能不等于与所有插片通用；仍需核对插片宽度和公母配合";
    } else if (category.includes("铲型") || category.includes("子弹头")) {
      const pairedAcrossParent = allChildrenUseMaleFemalePairs(key);
      feature = pairedAcrossParent ? findFeature(key, ["male", "female", "quick", "fit", "mating"]) : null;
      phrase = pairedAcrossParent
        ? String(feature?.["英文短语"] ?? (category.includes("子弹头") ? "Male and Female Bullet Connectors" : "Male and Female Quick Disconnects"))
        : "Exact Male/Female Connector Selection";
      status = pairedAcrossParent ? "全子体公母配对结构已确认，配合松紧需测试" : "子体性别结构不同，需逐ASIN核对";
      boundary = pairedAcrossParent
        ? "没有配合尺寸或插拔测试时，不使用Secure Fit、Tight Fit或Universal Fit"
        : "父体含公端、母端或公母配对子体；不得把Male and Female扩大到每个子体";
    } else {
      phrase = "Exact Mating Dimensions";
      status = "需要按连接器类型核对尺寸";
      boundary = "不得把公母快拆表达转移到没有公母插合结构的端子";
    }
  } else if (issueId === "gauge_fit") {
    phrase = category.includes("BHT") ? "Exact AWG and Barrel Size Selection" : category.includes("圆形") ? "Exact AWG and Stud Size Selection" : category.includes("叉型") ? "Exact AWG and Fork Size Selection" : "Exact AWG and Mating Size Selection";
    status = "逐子体规格可验证";
    boundary = "标题已经写明的AWG、孔径、颜色或性别不在Highlights机械重复；优先放变体表、尺寸图或Bullet边界";
  } else if (issueId === "metal_deformation") {
    feature = findFeature(key, ["0.7 mm", "0.8 mm", "1.0 mm", "thick", "sturdy", "brazed", "tinned copper"]);
    phrase = String(feature?.["英文短语"] ?? "Tinned Copper Contacts");
    status = feature ? "父体共性结构事实已确认" : "仅有材质事实，缺少父体共用的厚度或比较证据";
    boundary = "没有同口径竞品实测时不使用Thicker、Stronger或Heavy-Duty比较词";
  } else if (issueId === "waterproof_boundary" || issueId === "durability_heat") {
    feature = findFeature(key, ["3:1", "adhesive", "ip67", "seal"]);
    phrase = String(feature?.["英文短语"] ?? facts.find((fact) => /3:1|Adhesive|IP67|Seal/i.test(fact)) ?? "3:1 Adhesive-Lined Seal");
    status = category.includes("裸端子") ? "不适用：裸端子不带热缩密封" : "3:1、胶层和IP67事实已确认";
    boundary = category.includes("裸端子") ? "不得把热缩系列事实转移到裸端子" : "IP67必须保留按说明安装条件；不扩展为所有环境永久防水";
  } else if (issueId === "insulation_fit") {
    feature = findFeature(key, ["translucent", "visual", "3:1", "sleeve"]);
    phrase = String(feature?.["英文短语"] ?? facts.find((fact) => /Translucent|3:1|Sleeve/i.test(fact)) ?? "Translucent Tubing for Installation Checks");
    status = feature ? "产品事实已确认" : "需逐子体验证套管透明度和覆盖长度";
    boundary = "可视检查只说明能够观察插入/压接位置，不保证压接一定合格";
  } else if (issueId === "assortment_mix") {
    feature = findFeature(key, ["multiple connector", "removable", "refillable", "compartment", "assortment"]);
    phrase = String(feature?.["英文短语"] ?? (category.includes("混装") ? "Multiple Connector Types" : "Exact Variation Contents"));
    status = feature ? "组套或收纳结构已确认" : "需要以逐子体装箱表为准";
    boundary = "评论样本不能证明最佳数量配比；只能证明任务覆盖、缺数和常用规格先耗尽等信号";
  } else if (issueId === "packaging_count" || issueId === "housing_breakage") {
    feature = findFeature(key, ["reinforced", "removable", "refillable", "case", "bin"]);
    phrase = String(feature?.["英文短语"] ?? (category.includes("蓝黄") ? "Reinforced Case with Removable Bins" : "Exact Piece Count and Organized Storage"));
    status = feature ? "包装结构已确认" : "数量需QC，普通包装不构成强差异";
    boundary = "普通盒装或瓶装不能因为有容器就称为竞品差异；缺数问题也不能仅靠文案解决";
  } else if (issueId === "tool_compatibility") {
    phrase = "Compatible Crimper and Die Selection";
    status = "使用边界信息";
    boundary = "不承诺兼容所有压线钳；优先放Bullet、说明图和安装步骤";
  } else if (issueId === "instruction_selection") {
    phrase = "Wire Gauge and Connector Selection Guide";
    status = "页面信息回应";
    boundary = "属于选型与安装防错信息，不冒充产品独有卖点";
  } else if (issueId === "electrical_rating") {
    phrase = "Verified Electrical Limits Required";
    status = "待工程参数验证";
    boundary = "没有逐子体电气参数时，不进入Highlights，不根据评论推测电流、电压或温度能力";
  } else if (issueId === "sleeve_retention") {
    phrase = "3:1 Adhesive-Lined Tubing";
    status = "产品事实对固定和密封有辅助回应";
    boundary = "不能直接宣称套管永不滑动；需制造和安装验证";
  } else {
    phrase = "No Highlight Phrase Until Root Cause Is Confirmed";
    status = "证据不足";
    boundary = "返回原评论确认根因后再决定产品或表达回应";
  }
  return { phrase, status, boundary, feature, diff: diffStatus(feature) };
}

function placementFor(issueId, category, response) {
  if (issueId === "core_task_fit") return coreTaskFor(category).highlightLead ? "Highlights前部候选" : "Title/Bullet 1优先，Highlights后置";
  if (issueId === "crimp_retention") return "Bullet 1-2重点解释；无拉力测试不作绝对首短语";
  if (issueId === "gauge_fit") return "Title/变体表/尺寸图优先；不重复Title";
  if (issueId === "mating_fit") {
    if (category.includes("BHT")) return "Title/变体表/尺寸图优先；不使用公母插合表达";
    if (category.includes("圆形") || category.includes("叉型") || category.includes("混装") || category.includes("裸端子")) return "Title/变体表/尺寸图优先；不使用公母快拆表达";
    if (category.includes("肩背式")) return "Highlights中部选型边界；首位优先三路分支任务";
    if (response.status.includes("子体性别结构不同")) return "Title/变体表优先；按子体替换公端、母端或公母配对";
    return /需测试/.test(response.status) ? "Highlights前部可写结构，不写Secure Fit" : "Highlights前部候选";
  }
  if (issueId === "metal_deformation") return /mm|客观结构/.test(`${response.phrase} ${response.status}`) ? "Highlights前部候选" : "Highlights后部或Bullet";
  if (issueId === "waterproof_boundary") return category.includes("裸端子") ? "不进入Highlights" : "Highlights前部候选";
  if (issueId === "assortment_mix") return category.includes("混装") ? "Highlights前部候选" : "Highlights后部/装箱说明";
  if (["packaging_count", "housing_breakage"].includes(issueId)) return category.includes("蓝黄") ? "Highlights第二信息单元" : "Bullet/图片/运营QC";
  if (["tool_compatibility", "instruction_selection", "electrical_rating"].includes(issueId)) return "Bullet/图片/使用边界";
  if (issueId === "insulation_fit") return response.status.includes("已确认") ? "Highlights中部候选" : "Bullet/待验证";
  if (issueId === "durability_heat") return "Bullet 2/安装边界，不作寿命承诺";
  return "Highlights后部或Bullet";
}

function evidenceLevel(candidate) {
  const breadth = [candidate.directCount > 0, candidate.transferCount > 0, candidate.competitorCount > 0, candidate.ownQa + candidate.competitorQa > 0, Boolean(candidate.response.phrase)].filter(Boolean).length;
  if (candidate.directEvidence >= 8 || (candidate.directEvidence >= 3 && breadth >= 3)) return "A";
  if ((candidate.directCount > 0 || candidate.transferCount > 0) && breadth >= 2) return "B";
  if (candidate.competitorCount > 0 || candidate.ownQa + candidate.competitorQa > 0 || candidate.response.phrase) return "C";
  return "D";
}

function decisionTier(meta) {
  if (meta.severity === 3 && meta.centrality >= 2 && meta.irreversible >= 2) return "P0";
  if ((meta.severity >= 2 && meta.centrality >= 2) || meta.irreversible >= 2) return "P1";
  return "P2";
}

function recurrenceGrade(candidate) {
  if (candidate.issueId === "core_task_fit") {
    if (candidate.taskSupport >= 10) return 3;
    if (candidate.taskSupport >= 3 || candidate.ownQa + candidate.competitorQa >= 3) return 2;
    return candidate.taskSupport > 0 || candidate.ownQa + candidate.competitorQa > 0 ? 1 : 0;
  }
  const behaviorEvidence = candidate.directEvidence + candidate.transferEvidence + candidate.competitorEvidence;
  if (candidate.failedCount >= 5 || behaviorEvidence >= 10) return 3;
  if (candidate.failedCount >= 2 || behaviorEvidence >= 3) return 2;
  if (candidate.directCount + candidate.transferCount + candidate.competitorCount > 0 || candidate.ownQa + candidate.competitorQa > 0) return 1;
  return 0;
}

function tierCode(tier) {
  return tier === "P0" ? 1 : tier === "P1" ? 2 : 3;
}

function sortTuple(candidate) {
  const breadth = [candidate.directCount > 0, candidate.transferCount > 0, candidate.competitorCount > 0, candidate.ownQa + candidate.competitorQa > 0, Boolean(candidate.response.phrase)].filter(Boolean).length;
  return [tierCode(candidate.tier), -candidate.meta.severity, -candidate.meta.centrality, -candidate.meta.irreversible, -candidate.recurrence, -breadth, -candidate.response.diff.bonus];
}

function compareTuple(a, b) {
  const aa = sortTuple(a);
  const bb = sortTuple(b);
  for (let index = 0; index < aa.length; index += 1) {
    if (aa[index] !== bb[index]) return aa[index] - bb[index];
  }
  return a.issueId.localeCompare(b.issueId);
}

function evidenceSourceForAnalysis(analysis) {
  const isDirect = analysis.analysis_status === "direct_deep_voc" && Number(analysis.scope_counts?.direct ?? 0) > 0;
  const direct = isDirect ? issueMap(analysis.issues ?? []) : new Map();
  const transferItems = isDirect
    ? (analysis.parent_shared_reference?.issues ?? [])
    : ((analysis.issues ?? []).length ? analysis.issues : (analysis.parent_shared_reference?.issues ?? []));
  const transfer = issueMap(transferItems);
  const competitor = issueMap(analysis.competitor_reference?.issues ?? []);
  return { direct, transfer, competitor };
}

function taskAndSceneSummary(analysis) {
  const directAvailable = analysis.analysis_status === "direct_deep_voc" && (analysis.tasks ?? []).length;
  const tasks = directAvailable ? analysis.tasks : (analysis.parent_shared_reference?.tasks ?? analysis.tasks ?? []);
  const scenes = directAvailable ? analysis.scenes : (analysis.parent_shared_reference?.scenes ?? analysis.scenes ?? []);
  const topTasks = [...tasks].sort((a, b) => Number(b.count ?? 0) - Number(a.count ?? 0)).slice(0, 3);
  const topScenes = [...scenes].sort((a, b) => Number(b.count ?? 0) - Number(a.count ?? 0)).slice(0, 3);
  return {
    tasks,
    scenes,
    topTasks: topTasks.map((item) => `${item.label}(${item.count})`).join("；"),
    topScenes: topScenes.map((item) => `${item.label}(${item.count})`).join("；"),
    taskSupport: topTasks.reduce((sum, item) => sum + Number(item.count ?? 0), 0),
  };
}

function examplesFor(candidate, analysis) {
  if (candidate.issueId === "core_task_fit") {
    const summary = taskAndSceneSummary(analysis);
    const items = [...summary.tasks, ...summary.scenes];
    const examples = items.flatMap((item) => item.examples ?? []).slice(0, 3);
    return examples;
  }
  const items = [];
  if (candidate.directItem) items.push(...(candidate.directItem.examples ?? []));
  if (candidate.transferItem) items.push(...(candidate.transferItem.examples ?? []));
  if (candidate.competitorItem) items.push(...(candidate.competitorItem.examples ?? []));
  const seen = new Set();
  return items.filter((item) => {
    const key = `${item.review_id}|${item.asin}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  }).slice(0, 3);
}

const detailCandidates = [];
const candidatesByUnit = new Map();
const reviewEvidenceRows = [];

for (const analysis of voc.analyses) {
  const key = unitKey(analysis.parent_asin, analysis.category);
  const sources = evidenceSourceForAnalysis(analysis);
  const ownQaRows = ownQuestionsByUnit.get(key) ?? [];
  const competitorQaRows = competitorQuestionsByCategory.get(analysis.category) ?? [];
  const ids = new Set(["core_task_fit", ...sources.direct.keys(), ...sources.transfer.keys(), ...sources.competitor.keys(), ...ownQaRows.map((row) => row.issueId), ...competitorQaRows.map((row) => row.issueId)]);
  const unitCandidates = [];
  for (const issueId of ids) {
    const meta = metaForIssue(issueId, analysis.category);
    const directItem = sources.direct.get(issueId);
    const transferItem = sources.transfer.get(issueId);
    const competitorItem = sources.competitor.get(issueId);
    const response = responseFor(issueId, key, analysis.category);
    const directCount = Number(directItem?.count ?? 0);
    const transferCount = Number(transferItem?.count ?? 0);
    const competitorCount = Number(competitorItem?.count ?? 0);
    const directEvidence = Number(directItem?.direct_evidence_count ?? 0);
    const transferEvidence = Number(transferItem?.direct_evidence_count ?? 0);
    const competitorEvidence = Number(competitorItem?.direct_evidence_count ?? 0);
    const failedCount = Number(directItem?.failed_task_count ?? 0) + Number(transferItem?.failed_task_count ?? 0) + Number(competitorItem?.failed_task_count ?? 0);
    const ownQa = countQuestions(ownQaRows, issueId);
    const competitorQa = countQuestions(competitorQaRows, issueId);
    const taskSupport = issueId === "core_task_fit" ? taskAndSceneSummary(analysis).taskSupport : 0;
    const candidate = {
      key,
      parent: analysis.parent_asin,
      category: analysis.category,
      analysisStatus: analysis.analysis_status,
      issueId,
      meta,
      directItem,
      transferItem,
      competitorItem,
      directCount,
      transferCount,
      competitorCount,
      directEvidence,
      transferEvidence,
      competitorEvidence,
      failedCount,
      ownQa,
      competitorQa,
      taskSupport,
      response,
      placement: placementFor(issueId, analysis.category, response),
      tier: decisionTier(meta),
    };
    candidate.evidenceLevel = evidenceLevel(candidate);
    candidate.recurrence = recurrenceGrade(candidate);
    unitCandidates.push(candidate);
    detailCandidates.push(candidate);
    for (const example of examplesFor(candidate, analysis)) {
      reviewEvidenceRows.push([
        analysis.parent_asin,
        analysis.category,
        candidate.issueId,
        meta.label,
        directItem?.examples?.includes(example) ? "本父体直接评论" : transferItem?.examples?.includes(example) ? "同父体/同结构迁移" : competitorItem?.examples?.includes(example) ? "竞品评论" : "任务/场景证据",
        example.review_id ?? "",
        example.asin ?? "",
        Number(example.rating ?? 0) || "",
        example.quote ?? "",
        example.action ?? "",
        example.result ?? "",
        example.root_cause_chain ?? "",
      ]);
    }
  }
  unitCandidates.sort(compareTuple);
  candidatesByUnit.set(key, unitCandidates);
}

function isFrontEligible(candidate) {
  return candidate.placement.includes("Highlights前部") && !candidate.response.status.includes("待工程") && !candidate.response.status.includes("证据不足");
}

function topDiffFeature(key) {
  return selectedDiffFeatures(key)
    .map((row) => ({ row, status: diffStatus(row) }))
    .filter((item) => item.status.bonus > 0)
    .sort((a, b) => b.status.bonus - a.status.bonus || Number(a.row["竞品覆盖率"] ?? 1) - Number(b.row["竞品覆盖率"] ?? 1))[0] ?? null;
}

function mostCommonTraffic(rows) {
  const counts = new Map();
  for (const row of rows) {
    const phrase = String(row["Highlights流量词"] ?? "").trim();
    if (!phrase) continue;
    const aba = Number(row["流量词ABA排名"] ?? 0);
    const key = `${phrase}|${aba}`;
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  const best = [...counts.entries()].sort((a, b) => b[1] - a[1] || Number(a[0].split("|")[1] || Infinity) - Number(b[0].split("|")[1] || Infinity))[0];
  if (!best) return "无已验证且不重复Title的父体流量词";
  const [phrase, aba] = best[0].split("|");
  return `${phrase}（ABA ${aba || "未记录"}）`;
}

function sharedFeatureSummary(key) {
  const phrases = selectedDiffFeatures(key)
    .filter((row) => row["事实来源"] || Number(row["已确认子体数"] ?? 0) > 0)
    .map((row) => String(row["英文短语"] ?? row["候选特性"] ?? "").trim())
    .filter(Boolean);
  return [...new Set(phrases)].join("；") || "未建立父体全子体共性事实";
}

function childVariableSummary(key, children) {
  const items = childSpecificFeatures(key).map((row) => {
    const { confirmed, total } = featureCounts(row, key);
    const phrase = String(row["英文短语"] ?? row["候选特性"] ?? "").trim();
    return `${phrase}（${confirmed}/${total}子体）`;
  });
  const dimensionGroups = new Map();
  for (const child of children) {
    const highlight = String(child["Item Highlights"] ?? "");
    const match = highlight.match(/\b(?:0\.5|0\.7|0\.8|1\.0)\s*mm\s+(?:Ring Tongues|Copper Barrels?)\b/i);
    if (!match) continue;
    const sku = String(child["SKU"] ?? child["ASIN"] ?? "未标识子体").trim();
    const phrase = match[0];
    if (!dimensionGroups.has(phrase)) dimensionGroups.set(phrase, []);
    dimensionGroups.get(phrase).push(sku);
  }
  for (const [phrase, skus] of dimensionGroups) {
    items.push(`${phrase}（${skus.join("/")}）`);
  }
  const genderGroups = new Map();
  for (const child of children) {
    const title = String(child["Title"] ?? "");
    const match = title.match(/(?:,\s*)(Male\s*\/\s*Female|Female\s*\/\s*Male|Female|Male)(?:\s*,|\s*$)/i);
    if (!match) continue;
    const normalized = /\//.test(match[1]) ? "Male/Female" : match[1][0].toUpperCase() + match[1].slice(1).toLowerCase();
    const sku = String(child["SKU"] ?? child["ASIN"] ?? "未标识子体").trim();
    if (!genderGroups.has(normalized)) genderGroups.set(normalized, []);
    genderGroups.get(normalized).push(sku);
  }
  if (genderGroups.size > 1) {
    for (const [gender, skus] of genderGroups) items.push(`${gender}（${skus.join("/")}）`);
  }
  return [...new Set(items)].join("；") || "无已确认子体专属事实";
}

const summaryRows = [];
const orderingRows = [];
for (const analysis of voc.analyses) {
  const key = unitKey(analysis.parent_asin, analysis.category);
  const candidates = candidatesByUnit.get(key) ?? [];
  const topOverall = candidates[0];
  const lead = candidates.find(isFrontEligible) ?? topOverall;
  const second = candidates.find((candidate) => candidate !== lead && isFrontEligible(candidate));
  const parent = parentByUnit.get(key) ?? {};
  const previous = previousByUnit.get(key) ?? {};
  const children = childrenByUnit.get(key) ?? [];
  const currentFirstPhrases = [...new Set(children.map((row) => String(row["Item Highlights"] ?? "").split(",")[0].trim()).filter(Boolean))];
  const taskScene = taskAndSceneSummary(analysis);
  const sharedFacts = sharedFeatureSummary(key);
  const childVariables = childVariableSummary(key, children);
  const topThree = candidates.slice(0, 3).map((candidate, index) => `${index + 1}.${candidate.meta.label}[${candidate.tier}/${candidate.evidenceLevel}]`).join("；");
  const diffFeature = topDiffFeature(key);
  const reasonLeadDiffers = lead?.issueId !== topOverall?.issueId
    ? `最高问题“${topOverall?.meta.label}”的产品回应为“${topOverall?.response.status}”，更适合${topOverall?.placement}；Highlights首位改用可验证且不夸大的“${lead?.response.phrase}”`
    : "最高决策问题与首位可写信息单元一致";
  const evidenceBoundary = String(previous["证据边界"] ?? parent["禁用声明"] ?? "");
  summaryRows.push([
    analysis.parent_asin,
    analysis.category,
    analysis.analysis_status,
    children.length,
    Number(analysis.scope_counts?.direct ?? 0),
    Number(analysis.scope_counts?.parent_shared ?? 0),
    Number(analysis.scope_counts?.family_competitor ?? 0),
    (ownQuestionsByUnit.get(key) ?? []).length,
    (competitorQuestionsByCategory.get(analysis.category) ?? []).length,
    taskScene.topTasks,
    taskScene.topScenes,
    topThree,
    topOverall?.meta.label ?? "",
    topOverall?.tier ?? "",
    topOverall?.evidenceLevel ?? "",
    lead?.response.phrase ?? "",
    lead?.meta.label ?? "",
    lead?.response.status ?? "",
    sharedFacts,
    childVariables,
    lead?.response.diff.label ?? "",
    reasonLeadDiffers,
    currentFirstPhrases.join("；"),
    evidenceBoundary,
  ]);
  const selectionNeed = candidates.find((candidate) => ["gauge_fit", "mating_fit", "instruction_selection"].includes(candidate.issueId));
  orderingRows.push([
    analysis.parent_asin,
    analysis.category,
    `L1 ${lead?.response.phrase ?? ""}`,
    `${lead?.meta.label ?? ""}；${lead?.tier ?? ""}/${lead?.evidenceLevel ?? ""}；${lead?.response.status ?? ""}`,
    sharedFacts,
    childVariables,
    diffFeature ? `L2 ${diffFeature.row["英文短语"]}` : second ? `L2 ${second.response.phrase}` : "L2 无足够差异证据，不补弱卖点",
    diffFeature ? diffFeature.status.label : second?.response.diff.label ?? "未建立差异证据",
    selectionNeed ? `L3 ${selectionNeed.response.phrase}` : `L3 ${coreTaskFor(analysis.category).task}`,
    taskScene.topScenes || String(parent["已选具体场景"] ?? "无稳定具体场景"),
    `L4 ${mostCommonTraffic(children)}`,
    `前75字符先表达“${lead?.response.phrase ?? ""}”及其直接决策价值；最高问题若只能部分回应，转入Bullet解释，不用绝对性能词`,
    String(parent["禁用声明"] ?? ""),
  ]);
}

const productResponseRows = [];
for (const analysis of voc.analyses) {
  const key = unitKey(analysis.parent_asin, analysis.category);
  const children = childrenByUnit.get(key) ?? [];
  const ownFactEvidence = children.map((row) => ownFactByAsin.get(String(row["ASIN"] ?? "").trim())).filter(Boolean);
  for (const row of diffByUnit.get(key) ?? []) {
    if (!(row["本品全部子体确认"] === true || row["是否入选"] === true || row["事实来源"])) continue;
    const status = diffStatus(row);
    const appliesToAll = featureAppliesToAll(row, key);
    const { confirmed, total } = featureCounts(row, key);
    productResponseRows.push([
      analysis.parent_asin,
      analysis.category,
      row["特性ID"] ?? "",
      row["候选特性"] ?? "",
      row["英文短语"] ?? "",
      appliesToAll ? "全部子体确认" : `确认${confirmed}/${total || children.length}`,
      row["事实来源"] ?? "",
      row["来源原文"] ?? "",
      Number(row["竞品Listing匹配数"] ?? 0),
      Number(row["竞品池数"] ?? 0),
      row["竞品覆盖率"] ?? "",
      status.label,
      appliesToAll ? (row["差异卖点准入"] === true ? "父体级差异加权候选" : "父体级可写事实/共性信息") : "仅对应子体可写，不进入父体首位",
      row["判断边界"] ?? "",
      ownFactEvidence.length ? `${ownFactEvidence.length}/${children.length}子ASIN在实际来源矩阵有记录` : "未匹配实际来源矩阵",
    ]);
  }
}

const detailRows = detailCandidates.map((candidate) => {
  const examples = examplesFor(candidate, voc.analyses.find((analysis) => unitKey(analysis.parent_asin, analysis.category) === candidate.key));
  const reviewIds = examples.map((item) => item.review_id).filter(Boolean).join("；");
  const quotes = examples.map((item) => item.quote).filter(Boolean).join(" | ");
  const roots = examples.map((item) => item.root_cause_chain).filter(Boolean).join(" | ");
  return [
    candidate.parent,
    candidate.category,
    candidate.analysisStatus,
    candidate.issueId,
    candidate.meta.label,
    candidate.meta.stage,
    candidate.meta.consequence,
    candidate.meta.severity,
    candidate.meta.centrality,
    candidate.meta.irreversible,
    candidate.directCount,
    candidate.directEvidence,
    candidate.transferCount,
    candidate.transferEvidence,
    candidate.competitorCount,
    candidate.competitorEvidence,
    candidate.failedCount,
    candidate.taskSupport,
    candidate.ownQa,
    candidate.competitorQa,
    null,
    null,
    null,
    null,
    null,
    candidate.response.diff.bonus,
    null,
    null,
    candidate.response.phrase,
    candidate.response.status,
    candidate.response.diff.label,
    candidate.placement,
    candidate.response.boundary,
    reviewIds,
    quotes,
    roots,
  ];
});

const workbook = Workbook.create();
workbook.comments.setSelf({ displayName: "User" });

function addTitle(sheet, title, subtitle, endColumn) {
  sheet.showGridLines = false;
  sheet.getRange(`A1:${endColumn}1`).merge();
  sheet.getRange("A1").values = [[title]];
  sheet.getRange(`A2:${endColumn}2`).merge();
  sheet.getRange("A2").values = [[subtitle]];
  sheet.getRange(`A1:${endColumn}1`).format = {
    fill: "#17324D",
    font: { bold: true, color: "#FFFFFF", size: 16 },
    verticalAlignment: "center",
  };
  sheet.getRange(`A2:${endColumn}2`).format = {
    fill: "#E9F0F5",
    font: { color: "#334E68", size: 10 },
    wrapText: true,
    verticalAlignment: "center",
  };
  sheet.getRange("1:1").format.rowHeight = 28;
  sheet.getRange("2:2").format.rowHeight = 42;
}

function styleTableSheet(sheet, headerRange, dataRange, tableRange, tableName, freezeColumns = 2) {
  sheet.getRange(headerRange).format = {
    fill: "#2F5D7C",
    font: { bold: true, color: "#FFFFFF", size: 10 },
    wrapText: true,
    verticalAlignment: "center",
  };
  sheet.getRange(headerRange).format.rowHeight = 34;
  if (dataRange) {
    sheet.getRange(dataRange).format = {
      font: { color: "#243B53", size: 9 },
      verticalAlignment: "top",
      wrapText: true,
    };
  }
  const table = sheet.tables.add(tableRange, true, tableName);
  table.style = "TableStyleMedium2";
  table.showBandedRows = true;
  sheet.freezePanes.freezeRows(4);
  if (freezeColumns) sheet.freezePanes.freezeColumns(freezeColumns);
}

const methodSheet = workbook.worksheets.add("方法与口径");
addTitle(methodSheet, "热缩接线端子买家决策价值判断方法", "本工作簿将买家重要性作为主序，竞品差异只作为最后加权项。父体首位仅采用全子体确认事实，子体专属参数与用途单列。评论库为按星级分层样本，数量不解释真实故障率或市场发生率。", "H");
methodSheet.getRange("A4:H4").values = [["层级", "判断问题", "输入字段", "排序位置", "能证明什么", "不能证明什么", "Highlights用途", "示例"]];
methodSheet.getRange("A5:H8").values = [
  ["L1 决策价值", "买错或失效后是否导致任务无法完成", "严重度、任务核心度、不可逆性、行为结果", "主序", "为什么买家在意", "产品一定能解决", "决定是否值得写以及前后位置", "装不上、拉脱、进水、插合失败"],
  ["L2 差异加权", "同等重要性下，本品是否有可验证且竞品低覆盖的回应", "产品事实、竞品Listing覆盖", "最后一位加权", "能否称为相对优势", "需求本身更重要", "在同级候选中前移", "可拆补充料盒、明确厚度"],
  ["L3 任务与选型", "买家如何确认场景、规格和安装边界", "场景、任务、Q&A、规格事实", "决策信息之后", "减少买错和误用", "流量大小或真实需求占比", "补充具体任务和防错信息", "Battery Ground Stud Wiring"],
  ["L4 流量补位", "是否有ABA/卖家精灵验证且未被Title覆盖", "父体流量词、ABA排名", "最后", "自然语言覆盖方向", "买家决策优先级", "仅剩余字符允许时加入", "Electrical Connectors and Terminals"],
];
methodSheet.getRange("A10:H10").values = [["排序字段", "取值", "解释", "是否受评论数量直接驱动", "是否允许竞品加权", "工作簿实现", "注意", "结论"]];
methodSheet.getRange("A11:H17").values = [
  ["决策等级", "P0/P1/P2", "P0为不可用、核心失效或安全边界；P1为效率、耐久和使用信心；P2为辅助便利", "否", "否", "由严重度、核心度和不可逆性公式生成", "评论少不代表不重要", "先分层"],
  ["严重度", "1-3", "结果从轻微不便到任务失败/潜在安全问题", "否", "否", "人工依据行为结果编码", "不按情绪词强弱", "主序1"],
  ["任务核心度", "1-3", "是否直接决定连接任务能否完成", "否", "否", "按端子任务与失败链编码", "包装便利通常低于连接可靠性", "主序2"],
  ["不可逆性", "1-3", "是否导致退货、报废、返工或长期失效", "否", "否", "按行为结果编码", "可补救问题与不可用问题分开", "主序3"],
  ["行为重复度", "0-3", "按失败任务数、行为证据数或核心任务支持数分档，不直接使用评论占比", "是，但仅分档", "否", "公式从行为结果和任务证据生成", "避免Q&A数量压过真实失败行为", "主序4"],
  ["证据广度", "0-5源", "直接评论、迁移评论、竞品评论、Q&A、产品事实", "仅判断可信度", "否", "公式统计来源数量", "不把分层样本计数当市场占比", "主序5"],
  ["差异加权", "0-2", "竞品低覆盖且本品事实确认时加权", "否", "是", "仅放在排序键最后一位", "不会把低价值差异推到高价值问题之前", "最后破同分"],
];
methodSheet.getRange("A19:H19").values = [["数据源", "用途", "记录量/范围", "证据层", "本次使用位置", "禁止推断", "文件", "状态"]];
methodSheet.getRange("A20:H25").values = [
  ["逐评论深度VOC JSON", "直接/迁移/竞品问题、任务、场景和原话", "22父体单元", "评论行为证据", "总览、明细、原话", "真实差评率、故障率、市场占比", INPUTS.vocJson, "已使用"],
  ["飞书Alexa问题表", "购买前疑问与信息缺口", `${alexaRows.length}条记录；本品113个ASIN均匹配`, "Q&A预购证据", "Q&A明细、证据广度", "问题出现次数等同需求量", INPUTS.alexaJson, "已使用"],
  ["自有产品实际来源矩阵", "Listing/副图/A+验证产品事实", `${ownFactRows.length}个ASIN记录`, "产品事实", "产品回应事实", "仅凭Listing证明买家重要性", INPUTS.ownFacts, "已使用"],
  ["竞品65 ASIN卖点表", "竞品Listing覆盖与表达对照", `${competitorRows.length}个竞品ASIN`, "差异验证", "产品回应与竞品差异", "未写即没有、评论频次即市场份额", INPUTS.competitor, "已使用"],
  ["113子ASIN Listing总表", "当前Title、Highlights、关键词与已确认事实", `${childRows.length}个子ASIN`, "当前文案与变量", "首位短语审计、流量补位", "当前文案反向证明自身正确", INPUTS.listing, "已使用"],
  ["父体VOC差异化总结", "继承既有父体证据边界与Review ID", `${previousVocRows.length}个父体单元`, "证据底稿", "边界核对", "继承旧排序结论", INPUTS.vocSummary, "已使用"],
];
styleTableSheet(methodSheet, "A4:H4", "A5:H25", "A4:H25", "MethodTable", 1);
methodSheet.getRange("A1:H25").format.columnWidth = 18;
methodSheet.getRange("A:A").format.columnWidth = 16;
methodSheet.getRange("B:B").format.columnWidth = 28;
methodSheet.getRange("C:C").format.columnWidth = 30;
methodSheet.getRange("D:F").format.columnWidth = 18;
methodSheet.getRange("G:G").format.columnWidth = 45;
methodSheet.getRange("H:H").format.columnWidth = 16;

const summarySheet = workbook.worksheets.add("22父体决策总览");
addTitle(summarySheet, "22父体买家决策价值总览", "“最高决策问题”来自行为失败与任务后果；“Highlights首位可写信息单元”还必须通过父体共性事实、非重复Title和非绝对承诺三道门。子体专属事实保留，但不得扩大为父体共性。", "X");
const summaryHeaders = ["父ASIN", "品类", "分析状态", "子ASIN数", "直接评论", "迁移/共享评论", "竞品评论", "本品Q&A数", "竞品Q&A数", "Top任务", "Top场景", "前三决策问题", "最高决策问题", "决策等级", "证据等级", "Highlights首位可写信息单元", "对应决策问题", "产品回应状态", "父体共性事实依据", "子体专属事实/变量", "竞品差异状态", "为何采用/为何不直接写最高问题", "当前首短语", "证据边界"];
summarySheet.getRangeByIndexes(3, 0, 1, summaryHeaders.length).values = [summaryHeaders];
summarySheet.getRangeByIndexes(4, 0, summaryRows.length, summaryHeaders.length).values = summaryRows;
styleTableSheet(summarySheet, "A4:X4", `A5:X${4 + summaryRows.length}`, `A4:X${4 + summaryRows.length}`, "ParentDecisionSummary", 2);
summarySheet.getRange("A:A").format.columnWidth = 14;
summarySheet.getRange("B:B").format.columnWidth = 22;
summarySheet.getRange("C:C").format.columnWidth = 22;
summarySheet.getRange("D:I").format.columnWidth = 11;
summarySheet.getRange("J:L").format.columnWidth = 34;
summarySheet.getRange("M:O").format.columnWidth = 18;
summarySheet.getRange("P:R").format.columnWidth = 30;
summarySheet.getRange("S:U").format.columnWidth = 38;
summarySheet.getRange("V:X").format.columnWidth = 42;
summarySheet.getRange(`N5:N${4 + summaryRows.length}`).conditionalFormats.add("containsText", { text: "P0", format: { fill: "#FDE8E7", font: { color: "#B42318", bold: true } } });
summarySheet.getRange(`N5:N${4 + summaryRows.length}`).conditionalFormats.add("containsText", { text: "P1", format: { fill: "#FFF3D6", font: { color: "#9A6700", bold: true } } });
summarySheet.getRange(`O5:O${4 + summaryRows.length}`).conditionalFormats.add("containsText", { text: "A", format: { fill: "#E4F5E9", font: { color: "#147D3F", bold: true } } });

const detailSheet = workbook.worksheets.add("决策问题证据明细");
addTitle(detailSheet, "买家决策问题证据明细", "排序键采用词典序：P0/P1/P2 → 严重度 → 任务核心度 → 不可逆性 → 行为重复度 → 证据广度 → 差异加权。差异加权位于最后，无法越级。", "AJ");
const detailHeaders = ["父ASIN", "品类", "分析状态", "问题ID", "买家决策问题", "发生阶段", "行为结果", "严重度", "任务核心度", "不可逆性", "本父体评论数", "本父体行为证据数", "迁移评论数", "迁移行为证据数", "竞品评论数", "竞品行为证据数", "失败任务数", "任务/场景支持数", "本品Q&A数", "竞品Q&A数", "行为重复度", "证据广度", "证据等级", "决策等级", "基础排序键", "差异加权", "最终排序键", "父体内排序", "产品回应/候选短语", "产品回应证据状态", "竞品差异状态", "建议投放位置", "声明边界", "Review ID", "原话锚点", "根因链"];
detailSheet.getRangeByIndexes(3, 0, 1, detailHeaders.length).values = [detailHeaders];
detailSheet.getRangeByIndexes(4, 0, detailRows.length, detailHeaders.length).values = detailRows;
const detailEnd = 4 + detailRows.length;
for (let row = 5; row <= detailEnd; row += 1) {
  detailSheet.getRange(`U${row}`).formulas = [[`=IF(D${row}="core_task_fit",IF(R${row}>=10,3,IF(OR(R${row}>=3,S${row}+T${row}>=3),2,IF(OR(R${row}>0,S${row}+T${row}>0),1,0))),IF(OR(Q${row}>=5,L${row}+N${row}+P${row}>=10),3,IF(OR(Q${row}>=2,L${row}+N${row}+P${row}>=3),2,IF(OR(K${row}+M${row}+O${row}>0,S${row}+T${row}>0),1,0))))`]];
  detailSheet.getRange(`V${row}`).formulas = [[`=IF(K${row}>0,1,0)+IF(M${row}>0,1,0)+IF(O${row}>0,1,0)+IF(R${row}+S${row}+T${row}>0,1,0)+IF(AC${row}<>"",1,0)`]];
  detailSheet.getRange(`W${row}`).formulas = [[`=IF(OR(L${row}>=8,AND(L${row}>=3,V${row}>=3)),"A",IF(AND(OR(K${row}>0,M${row}>0),V${row}>=2),"B",IF(OR(O${row}>0,S${row}+T${row}>0,AC${row}<>""),"C","D")))`]];
  detailSheet.getRange(`X${row}`).formulas = [[`=IF(AND(H${row}=3,I${row}>=2,J${row}>=2),"P0",IF(OR(AND(H${row}>=2,I${row}>=2),J${row}>=2),"P1","P2"))`]];
  detailSheet.getRange(`Y${row}`).formulas = [[`=IF(X${row}="P0",1,IF(X${row}="P1",2,3))*10000000+(3-H${row})*100000+(3-I${row})*10000+(3-J${row})*1000+(3-U${row})*100+(5-V${row})*10`]];
  detailSheet.getRange(`AA${row}`).formulas = [[`=Y${row}*10+(2-Z${row})`]];
  detailSheet.getRange(`AB${row}`).formulas = [[`=1+COUNTIFS($A$5:$A$${detailEnd},A${row},$B$5:$B$${detailEnd},B${row},$AA$5:$AA$${detailEnd},"<"&AA${row})`]];
}
styleTableSheet(detailSheet, "A4:AJ4", `A5:AJ${detailEnd}`, `A4:AJ${detailEnd}`, "DecisionEvidenceDetail", 2);
detailSheet.getRange("A:A").format.columnWidth = 14;
detailSheet.getRange("B:B").format.columnWidth = 22;
detailSheet.getRange("C:F").format.columnWidth = 18;
detailSheet.getRange("G:G").format.columnWidth = 34;
detailSheet.getRange("H:J").format.columnWidth = 11;
detailSheet.getRange("K:V").format.columnWidth = 11;
detailSheet.getRange("W:AB").format.columnWidth = 12;
detailSheet.getRange("AC:AG").format.columnWidth = 30;
detailSheet.getRange("AH:AJ").format.columnWidth = 42;
detailSheet.getRange(`H5:J${detailEnd}`).format.numberFormat = "0";
detailSheet.getRange(`K5:V${detailEnd}`).format.numberFormat = "0";
detailSheet.getRange(`Z5:AB${detailEnd}`).format.numberFormat = "0";
detailSheet.getRange(`X5:X${detailEnd}`).conditionalFormats.add("containsText", { text: "P0", format: { fill: "#FDE8E7", font: { color: "#B42318", bold: true } } });
detailSheet.getRange(`X5:X${detailEnd}`).conditionalFormats.add("containsText", { text: "P1", format: { fill: "#FFF3D6", font: { color: "#9A6700", bold: true } } });
detailSheet.getRange(`W5:W${detailEnd}`).conditionalFormats.add("containsText", { text: "A", format: { fill: "#E4F5E9", font: { color: "#147D3F", bold: true } } });

const orderingSheet = workbook.worksheets.add("Highlights排序建议");
addTitle(orderingSheet, "22父体Highlights信息单元排序建议", "这里只确定信息单元和证据次序，不把它视为最终发布文案。父体共性事实可进入统一结构；子体专属变量只能在对应ASIN替换。正式重写仍需校验Title重复和125字符。", "M");
const orderingHeaders = ["父ASIN", "品类", "L1决策价值", "L1证据说明", "父体共性准入事实", "子体专属变量", "L2差异加权", "L2竞品状态", "L3任务与选型", "具体场景证据", "L4流量补位", "前75字符原则", "禁用声明"];
orderingSheet.getRangeByIndexes(3, 0, 1, orderingHeaders.length).values = [orderingHeaders];
orderingSheet.getRangeByIndexes(4, 0, orderingRows.length, orderingHeaders.length).values = orderingRows;
styleTableSheet(orderingSheet, "A4:M4", `A5:M${4 + orderingRows.length}`, `A4:M${4 + orderingRows.length}`, "HighlightOrderTable", 2);
orderingSheet.getRange("A:A").format.columnWidth = 14;
orderingSheet.getRange("B:B").format.columnWidth = 22;
orderingSheet.getRange("C:H").format.columnWidth = 32;
orderingSheet.getRange("I:L").format.columnWidth = 36;
orderingSheet.getRange("M:M").format.columnWidth = 48;

const evidenceSheet = workbook.worksheets.add("VOC原话证据");
addTitle(evidenceSheet, "VOC原话与行为根因锚点", "每个父体决策候选最多保留3条代表性原话。证据类型明确区分本父体直接评论、同父体/同结构迁移、竞品评论和任务/场景证据。", "L");
const evidenceHeaders = ["父ASIN", "品类", "问题ID", "决策问题", "证据类型", "review_id", "ASIN", "星级", "原话", "行为", "结果", "根因链"];
evidenceSheet.getRangeByIndexes(3, 0, 1, evidenceHeaders.length).values = [evidenceHeaders];
evidenceSheet.getRangeByIndexes(4, 0, reviewEvidenceRows.length, evidenceHeaders.length).values = reviewEvidenceRows;
styleTableSheet(evidenceSheet, "A4:L4", `A5:L${4 + reviewEvidenceRows.length}`, `A4:L${4 + reviewEvidenceRows.length}`, "VocQuoteEvidence", 2);
evidenceSheet.getRange("A:A").format.columnWidth = 14;
evidenceSheet.getRange("B:E").format.columnWidth = 22;
evidenceSheet.getRange("F:H").format.columnWidth = 14;
evidenceSheet.getRange("I:L").format.columnWidth = 45;
evidenceSheet.getRange(`H5:H${4 + reviewEvidenceRows.length}`).format.numberFormat = "0.0";

const qaSheet = workbook.worksheets.add("Q&A预购疑问");
addTitle(qaSheet, "飞书Alexa购买前疑问", "Q&A用于识别买家购买前不确定性，不用于证明需求规模。分类为规则匹配，原问题完整保留，便于人工复核。", "G");
const qaHeaders = ["来源", "父ASIN", "品类", "ASIN", "字段", "问题原文", "对应决策问题ID"];
qaSheet.getRangeByIndexes(3, 0, 1, qaHeaders.length).values = [qaHeaders];
qaSheet.getRangeByIndexes(4, 0, qaDetailRows.length, qaHeaders.length).values = qaDetailRows;
styleTableSheet(qaSheet, "A4:G4", `A5:G${4 + qaDetailRows.length}`, `A4:G${4 + qaDetailRows.length}`, "QaEvidenceTable", 3);
qaSheet.getRange("A:E").format.columnWidth = 18;
qaSheet.getRange("F:F").format.columnWidth = 54;
qaSheet.getRange("G:G").format.columnWidth = 24;

const responseSheet = workbook.worksheets.add("产品回应与竞品差异");
addTitle(responseSheet, "产品回应事实与竞品差异状态", "产品事实回答“能不能写”；VOC回答“买家为什么在意”；竞品覆盖回答“能不能称为优势”。竞品池为0或样本很小时，只能标记未知或有限证据。", "O");
const responseHeaders = ["父ASIN", "品类", "特性ID", "候选特性", "英文短语", "子体事实状态", "事实来源", "来源原文", "竞品命中", "竞品池", "竞品覆盖率", "差异状态", "Highlights准入", "判断边界", "实际来源矩阵覆盖"];
responseSheet.getRangeByIndexes(3, 0, 1, responseHeaders.length).values = [responseHeaders];
responseSheet.getRangeByIndexes(4, 0, productResponseRows.length, responseHeaders.length).values = productResponseRows;
styleTableSheet(responseSheet, "A4:O4", `A5:O${4 + productResponseRows.length}`, `A4:O${4 + productResponseRows.length}`, "ProductResponseTable", 2);
responseSheet.getRange("A:B").format.columnWidth = 20;
responseSheet.getRange("C:F").format.columnWidth = 24;
responseSheet.getRange("G:H").format.columnWidth = 42;
responseSheet.getRange("I:L").format.columnWidth = 14;
responseSheet.getRange("M:O").format.columnWidth = 34;
responseSheet.getRange(`K5:K${4 + productResponseRows.length}`).format.numberFormat = "0.0%";

for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange();
  used.format.verticalAlignment = "top";
}

await fs.mkdir(OUTPUT_DIR, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(OUTPUT_PATH);

console.log(JSON.stringify({
  output: OUTPUT_PATH,
  units: summaryRows.length,
  decisionRows: detailRows.length,
  evidenceRows: reviewEvidenceRows.length,
  qaRows: qaDetailRows.length,
  responseRows: productResponseRows.length,
  verification: "run verify_decision_matrix.mjs after export",
}, null, 2));
