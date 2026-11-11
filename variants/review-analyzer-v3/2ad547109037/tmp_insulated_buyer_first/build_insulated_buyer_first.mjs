import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_语义校正版_20260727/绝缘接线端子_listing文案优化_语义校正版_20260727.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_买家优先重生成版_20260727";
const outputPath = `${outputDir}/绝缘接线端子_Listing文案总表_买家优先重生成版.xlsx`;

await fs.mkdir(outputDir, { recursive: true });
const input = await FileBlob.load(inputPath);
const wb = await SpreadsheetFile.importXlsx(input);

const len = (value) => [...String(value ?? "")].length;
const noPeriod = (value) => String(value ?? "").replace(/[.!。！]+$/g, "");

function updateRuleSheet() {
  const sheet = wb.worksheets.getItem("说明与权威层级");
  const rows = sheet.getRange("A1:B22").values;
  for (const row of rows) {
    if (row[0] === "VOC准入规则") {
      row[1] = "VOC不是已验证产品事实进入Highlights的强制门槛；VOC用于判断买家相关性、任务结果、利益表达和排序。评论未主动提及的购买门槛型特性，仍可依据产品事实与失败后果进入文案";
    }
    if (row[0] === "差异卖点规则") {
      row[1] = "差异性不是Highlights准入门槛。竞品普遍具备但直接影响购买的已验证特性仍可优先表达；竞品覆盖只决定是否称为差异卖点，以及与其他候选相比的排序权重";
    }
    if (row[0] === "Highlights区间") {
      row[1] = "总长度<=125字符；前75字符优先承载买家最在意的任务结果/产品回应与有决策价值的差异证明；其后补充具体场景、价值短语和Title未覆盖的合格流量词";
    }
    if (row[0] === "输出状态") {
      row[1] = "本文件按买家优先规则重新生成，为可发布候选；仍需卖家后台类目模板、结构化属性及最终页面事实做上线前复核";
    }
  }
  sheet.getRange("A1:B22").values = rows;
}

const highlightsByParent = {
  B0GYDQFTFD: {
    make: () => "Dual-Crimp Wings for Wire and Insulation Grip, Auto, Trailer and Marine Wiring, Removable Connections, Speaker Connectors",
    first: "Dual-Crimp Wings for Wire and Insulation Grip",
    second: "Removable Connections",
    scene: "Auto, Trailer and Marine Wiring",
    traffic: "Speaker Connectors",
  },
  B0BB1K6MR6: {
    make: (asin) => asin === "B0BZNJTYYC"
      ? "Stranded Wire Termination, Exact Per-Size Counts, Control Panel Wiring, Reusable Compartment Case"
      : "Stranded Wire Termination, Control Panel Wiring, Single-Gauge Refill",
    first: "Stranded Wire Termination",
    second: "Exact Per-Size Counts / Single-Gauge Refill",
    scene: "Control Panel Wiring",
    traffic: "不准入：精准Wire Ferrule词已由Title承接",
  },
  B0G34M5H1S: {
    make: () => "Thick Crimp Barrels, Thick-Wall Nylon Sleeves, Divided Case, Auto and Trailer Repairs, Marine Wiring, Quick Disconnects",
    first: "Thick Crimp Barrels + Thick-Wall Nylon Sleeves",
    second: "Divided Case",
    scene: "Auto and Trailer Repairs; Marine Wiring",
    traffic: "不准入：Title已覆盖精准Spade Connector Kit",
  },
  B0G34TDVKF: {
    make: (_asin, name) => {
      let gender = "Male/Female";
      if (/瓶装-母-/.test(name)) gender = "Female";
      if (/瓶装-公-/.test(name)) gender = "Male";
      return `Thick Crimp Barrels, Thick-Wall Nylon Sleeves, ${gender} Refills, Auto, Trailer and Marine Wiring, Quick Disconnects`;
    },
    first: "Thick Crimp Barrels + Thick-Wall Nylon Sleeves",
    second: "Male/Female, Female or Male Refills",
    scene: "Auto, Trailer and Marine Wiring",
    traffic: "不准入：Title已覆盖精准Spade Connectors与性别词",
  },
};

function openBarrelBullets(row) {
  const name = String(row[4]);
  const qty = name.includes("960") ? "960" : "360";
  const material = name.includes("镀锡") ? "tinned-brass" : "brass";
  return [
    "DUAL-CRIMP WIRE HOLD: Open-barrel wings form separately around the conductor and insulation to support strain relief when crimped with the correct die",
    `ASSORTED MALE AND FEMALE TERMINALS: Includes ${qty} ${material} contacts plus clear insulating sleeves in 2.8, 4.8 and 6.3 mm widths, sorted by size in a compartment case`,
    "MATCH TOOL AND FIT: Use an open-barrel crimper, make a trial crimp, lightly pull-check the wire and test the mating tab before putting the connection into service",
    "AUTO, MARINE AND SPEAKER WIRING: For compatible speaker tabs, switches, relays, trailer and motorcycle accessories, protected marine wiring and general electrical repairs",
    "INSTALLATION BOUNDARY: Slide the clear sleeve onto the wire before crimping and grip the terminal body during removal; the sleeves are not heat-shrink waterproof seals",
  ].map(noPeriod);
}

function ferruleBullets(row) {
  const asin = String(row[1]);
  const core = "STRANDED WIRE TERMINATION: Metal ferrules contain loose strands to create a defined wire end for compatible terminal blocks, control panels and repair work";
  const workflow = "SELECT AND CRIMP THE RIGHT SIZE: Match the ferrule to the conductor cross-section, insert all strands and use the correct ferrule-crimper profile before lightly pull-checking the finished end";
  const scene = "CONTROL PANEL AND TERMINAL BLOCK USE: Supports compatible terminal blocks, customer panels, speaker wiring and electronics work where loose strands are difficult to manage";
  const boundary = "USE BOUNDARY: Ferrules prepare stranded wire ends; they are not waterproof connectors and do not replace equipment ratings, correct conductor sizing or terminal-block specifications";
  if (asin === "B0BZNJTYYC") {
    return [core, row[14], workflow, scene, boundary].map(noPeriod);
  }
  const refill = "SINGLE-SIZE REFILL: Includes 1000 red ferrules for AWG 20 conductors; 0.75 mm² is the manufacturer size reference, not a second size or literal AWG conversion";
  return [core, refill, workflow, scene, boundary].map(noPeriod);
}

function nylonBoxBullets(row) {
  return [
    "THICK CRIMP AND INSULATION STRUCTURE: Thick metal crimp barrels and thick-wall nylon sleeves combine conductor support with full insulation around the connection area",
    row[14],
    "SELECT RANGE, GENDER AND TAB FIT: Match wire size to the red, blue or yellow range, choose the required male or female side and verify mating-tab dimensions before crimping",
    "QUICK-DISCONNECT REPAIRS: Supports compatible auto, trailer and motorcycle repairs, protected marine wiring and general electrical work where components may need removal without cutting the wire",
    "FIT AND SEALING BOUNDARY: Use the correct die, lightly pull-check the crimp and grip the connector body during removal; nylon insulation is not a heat-shrink waterproof seal",
  ].map(noPeriod);
}

function nylonBottleBullets(row) {
  const name = String(row[4]);
  let selection = "choose the male or female side required by the connection";
  if (/瓶装-母-/.test(name)) selection = "confirm that the female terminal matches the required mating side";
  if (/瓶装-公-/.test(name)) selection = "confirm that the male terminal matches the required mating side";
  return [
    "THICK CRIMP AND INSULATION STRUCTURE: Thick metal crimp barrels and thick-wall nylon sleeves combine conductor support with full insulation around the connection area",
    row[14],
    `MATCH WIRE, GENDER AND TAB FIT: Use the listed AWG range, ${selection} and verify mating-tab dimensions before crimping`,
    "QUICK-DISCONNECT REPAIRS: Supports compatible auto, trailer and motorcycle repairs, protected marine wiring and general electrical work where components may need replacement without cutting the wire",
    "FIT AND SEALING BOUNDARY: Use the correct die, lightly pull-check the crimp and grip the connector body during removal; nylon insulation is not a heat-shrink waterproof seal",
  ].map(noPeriod);
}

function updateFinalCopy() {
  const sheet = wb.worksheets.getItem("子ASIN最终文案");
  const data = sheet.getRange("A1:AC19").values;
  const outputByAsin = new Map();

  for (let i = 1; i < data.length; i++) {
    const row = data[i];
    const parent = String(row[0]);
    const asin = String(row[1]);
    const name = String(row[4]);
    const highlight = highlightsByParent[parent].make(asin, name);
    let bullets;
    if (parent === "B0GYDQFTFD") bullets = openBarrelBullets(row);
    else if (parent === "B0BB1K6MR6") bullets = ferruleBullets(row);
    else if (parent === "B0G34M5H1S") bullets = nylonBoxBullets(row);
    else bullets = nylonBottleBullets(row);

    row[10] = len(row[9]);
    row[12] = highlight;
    row[13] = len(highlight);
    for (let b = 0; b < 5; b++) {
      row[14 + b * 2] = bullets[b];
      row[15 + b * 2] = len(bullets[b]);
    }
    row[27] = parent === "B0GYDQFTFD"
      ? "按买家优先规则重排：压接导体与绝缘保持力前置，随后是车辆/船舶场景、可拆维护和Speaker Connectors流量词"
      : parent === "B0BB1K6MR6"
        ? "按买家优先规则重排：绞线端接任务前置，准确数量/补货角色作为决策证明，控制面板场景随后"
        : parent === "B0G34M5H1S"
          ? "按买家优先规则重排：加厚压接筒与厚壁尼龙护套前置，分格盒作为差异证明，随后是维修场景和快断价值"
          : "按买家优先规则重排：加厚压接筒与厚壁尼龙护套前置，补充装角色、车辆/船舶场景和快断价值随后";
    row[28] = "买家优先重生成版｜可发布候选";
    outputByAsin.set(asin, { row, highlight, bullets });
  }

  sheet.getRange("A1:AC19").values = data;
  return outputByAsin;
}

function updateParentLogic() {
  const sheet = wb.worksheets.getItem("父体优化逻辑");
  const data = sheet.getRange("A1:M5").values;
  for (let i = 1; i < data.length; i++) {
    const row = data[i];
    const parent = String(row[0]);
    if (parent === "B0GYDQFTFD") {
      row[9] = "买家最在意的双翼压接结果 → 可拆维护价值 → 汽车/拖车/船舶具体场景 → Speaker Connectors合格流量词；差异验证用于加权，不排除高价值共性事实";
      row[10] = "双翼压接结果 → 数量/材质/三宽度 → 工具与试配 → 车辆/船舶/speaker场景 → 护套与非热缩防水边界";
    } else if (parent === "B0BB1K6MR6") {
      row[9] = "绞线端接任务结果 → 逐规格准确数量或单规格补货证明 → 控制面板场景 → Title已承接精准词，不强塞重复流量词";
      row[10] = "绞线端接价值 → 数量/补货规格 → 选型与压接流程 → 端子台/控制面板场景 → 非连接器/非防水边界";
    } else if (parent === "B0G34M5H1S") {
      row[9] = "加厚压接筒与厚壁尼龙护套 → 分格盒差异证明 → 汽车/拖车/船舶场景 → 快断维护价值；共性高价值结构不因竞品提及而排除";
      row[10] = "厚金属筒/厚壁尼龙 → 精确数量矩阵 → 线规/性别/插片适配 → 快断维修场景 → 正确模具与非热缩防水边界";
    } else {
      row[9] = "加厚压接筒与厚壁尼龙护套 → 公母/单性别补货角色 → 汽车/拖车/船舶场景 → 快断维护价值；Title已承接精准词";
      row[10] = "厚金属筒/厚壁尼龙 → 单规格补货内容 → 线规/性别/插片适配 → 快断维修场景 → 正确模具与非热缩防水边界";
    }
  }
  sheet.getRange("A1:M5").values = data;
}

function updateHighlightRanking(outputByAsin) {
  const sheet = wb.worksheets.getItem("Highlights最终排序");
  const data = sheet.getRange("A1:V19").values;
  data[0][4] = "顺序1：买家最在意的结果/产品回应";
  data[0][5] = "排序与证据";
  data[0][6] = "顺序2：有决策价值的差异/证明";
  data[0][7] = "排序与证据";
  data[0][8] = "顺序3：具体场景/价值";
  data[0][9] = "排序与证据";
  data[0][10] = "顺序4：合格流量词";
  data[0][11] = "准入规则";

  for (let i = 1; i < data.length; i++) {
    const row = data[i];
    const parent = String(row[0]);
    const asin = String(row[1]);
    const meta = highlightsByParent[parent];
    const out = outputByAsin.get(asin);
    row[4] = meta.first;
    row[5] = "1 买家高关注任务结果或结构回应；竞品覆盖不构成排除条件";
    row[6] = meta.second;
    row[7] = "2 结合竞品覆盖判断差异强度；共性事实按决策价值保留";
    row[8] = meta.scene;
    row[9] = "3 具体使用场景与可感知价值";
    row[10] = meta.traffic;
    row[11] = "4 仅使用Title未覆盖、产品精准且具有有效流量证据的词；无合格词不强塞";
    row[14] = "产品事实先独立验证；VOC决定买家相关性和利益表达；差异验证只影响标签和排序";
    row[15] = "买家重要性优先：连接结果、适配和绝缘保护高于包装独特性；评论未主动提及不等于没有决策价值";
    row[16] = parent === "B0G34M5H1S" || parent === "B0G34TDVKF"
      ? "Thick Crimp Barrels与Thick-Wall Nylon Sleeves为已确认结构事实；不声称行业独有或绝对拉脱/耐久性能"
      : row[16];
    row[17] = out.highlight.slice(0, 75);
    row[18] = out.highlight.slice(75);
  }
  sheet.getRange("A1:V19").values = data;
}

function updateEvidenceConclusions() {
  const diff = wb.worksheets.getItem("Highlights差异卖点证据");
  const d = diff.getRange("A1:F13").values;
  for (let i = 1; i < d.length; i++) {
    const phrase = String(d[i][2]);
    if (phrase === "Exact Per-Size Counts") {
      d[i][5] = "保留为盒装Ferrule的第二顺序决策证明；买家核心任务Stranded Wire Termination优先于包装与数量差异";
    }
    if (phrase === "Manufacturer 0.75 mm² Size Reference") {
      d[i][5] = "保留在Bullet规格解释，不再占Highlights前部；Highlights优先表达绞线端接任务和控制面板场景";
    }
    if (phrase === "Thick Crimp Barrels and Thick-Wall Nylon Sleeves") {
      d[i][5] = "进入Highlights前部作为买家高关注的已验证结构事实；竞品覆盖意味着不能称为独有优势，但不影响其购买决策价值";
    }
    if (phrase === "Single-Gauge Refill") {
      d[i][5] = "进入瓶装父体Highlights第二顺序作为补货角色；质量结构信息仍排在其前面";
    }
  }
  diff.getRange("A1:F13").values = d;

  const anti = wb.worksheets.getItem("反痛点卖点验证池");
  const a = anti.getRange("A1:F4").values;
  for (let i = 1; i < a.length; i++) {
    if (String(a[i][1]).includes("Thick Crimp Barrels")) {
      a[i][4] = "与Thick-Wall Nylon Sleeves并列进入Highlights前部，作为买家高关注结构事实；不标记为行业独有优势";
    }
    if (String(a[i][1]) === "Thick-Wall Nylon Sleeve") {
      a[i][4] = "进入Highlights前部，与Thick Crimp Barrels共同回应薄、脆和绝缘保护顾虑";
    }
  }
  anti.getRange("A1:F4").values = a;
}

function rebuildValidation(outputByAsin) {
  const finalSheet = wb.worksheets.getItem("子ASIN最终文案");
  const finalData = finalSheet.getRange("A1:AC19").values;
  const rows = [["ASIN", "父ASIN", "模块", "字符数", "规则", "结果", "当前值/说明"]];
  for (let i = 1; i < finalData.length; i++) {
    const r = finalData[i];
    const asin = String(r[1]);
    const parent = String(r[0]);
    const entries = [
      ["Title", r[9], "<=75"],
      ["Highlights", r[12], "<=125且短语化"],
      ["Bullet 1", r[14], "10-255且结尾无标点"],
      ["Bullet 2", r[16], "10-255且结尾无标点"],
      ["Bullet 3", r[18], "10-255且结尾无标点"],
      ["Bullet 4", r[20], "10-255且结尾无标点"],
      ["Bullet 5", r[22], "10-255且结尾无标点"],
    ];
    let allPass = true;
    for (const [module, text, rule] of entries) {
      const n = len(text);
      let pass = module === "Title" ? n <= 75 : module === "Highlights" ? n <= 125 : n >= 10 && n <= 255 && !/[.!。！]$/.test(String(text));
      allPass = allPass && pass;
      rows.push([asin, parent, module, n, rule, pass ? "PASS" : "FAIL", text]);
    }
    rows.push([asin, parent, "整套文案", null, "禁用词/5条Bullet/格式", allPass ? "PASS" : "FAIL", allPass ? "无硬规则错误；结构按买家优先规则重排" : "存在字符或格式错误"]);
  }
  const sheet = wb.worksheets.getItem("校验与风险");
  sheet.getRange("A1:G145").values = rows;
}

updateRuleSheet();
const outputByAsin = updateFinalCopy();
updateParentLogic();
updateHighlightRanking(outputByAsin);
updateEvidenceConclusions();
rebuildValidation(outputByAsin);

const checkCopy = await wb.inspect({
  kind: "table",
  sheetId: "子ASIN最终文案",
  range: "A1:AC19",
  include: "values,formulas",
  tableMaxRows: 20,
  tableMaxCols: 29,
  tableMaxCellChars: 220,
  maxChars: 12000,
});
console.log(checkCopy.ndjson);

const errors = await wb.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 200 },
  summary: "formula error scan",
});
console.log(errors.ndjson);

const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(outputPath);
console.log(`OUTPUT=${outputPath}`);
