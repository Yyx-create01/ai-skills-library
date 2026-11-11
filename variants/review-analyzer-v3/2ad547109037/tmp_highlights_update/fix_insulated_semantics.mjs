import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs/promises";

const source = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_关键词融合_20260724/绝缘接线端子_listing文案优化_首短语差异校正版_20260724.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/绝缘接线端子_listing文案优化_语义校正版_20260727";
const outputPath = `${outputDir}/绝缘接线端子_listing文案优化_语义校正版_20260727.xlsx`;

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));

function sheetData(name) {
  const sheet = workbook.worksheets.getItem(name);
  const rows = sheet.getUsedRange().values;
  const header = rows[0].map(String);
  const index = Object.fromEntries(header.map((field, col) => [field, col]));
  return { sheet, rows, header, index };
}

function setCell(sheet, rowIndex, colIndex, value) {
  sheet.getCell(rowIndex, colIndex).values = [[value]];
}

function updateRows(name, predicate, updates) {
  const data = sheetData(name);
  let count = 0;
  data.rows.slice(1).forEach((row, offset) => {
    const object = Object.fromEntries(data.header.map((field, col) => [field, row[col]]));
    if (!predicate(object)) return;
    const patch = typeof updates === "function" ? updates(object) : updates;
    for (const [field, value] of Object.entries(patch)) {
      if (data.index[field] === undefined || value === undefined) continue;
      setCell(data.sheet, offset + 1, data.index[field], value);
    }
    count += 1;
  });
  return count;
}

function upsertRow(name, keyField, keyValue, values) {
  const data = sheetData(name);
  const existing = data.rows.slice(1).findIndex((row) => String(row[data.index[keyField]] ?? "").toLowerCase() === String(keyValue).toLowerCase());
  if (existing >= 0) {
    for (const [field, value] of Object.entries(values)) {
      if (data.index[field] === undefined) continue;
      setCell(data.sheet, existing + 1, data.index[field], value);
    }
    return existing + 2;
  }
  const targetRow = data.rows.length;
  if (data.rows.length > 1) {
    data.sheet.getRangeByIndexes(targetRow, 0, 1, data.header.length)
      .copyFrom(data.sheet.getRangeByIndexes(targetRow - 1, 0, 1, data.header.length), "all");
  }
  data.sheet.getRangeByIndexes(targetRow, 0, 1, data.header.length).values = [data.header.map((field) => values[field] ?? null)];
  return targetRow + 1;
}

function splitHighlight(value) {
  return {
    first75: value.slice(0, 75),
    tail: value.slice(75, 125),
  };
}

const openBarrelTitles = {
  HX2154: "Haisstronica 960 PCS Brass Open Barrel Spade Connector Kit, 3 Widths",
  HX2248: "Haisstronica 960 PCS Tinned Brass Open Barrel Spade Connector Kit, 3 Widths",
  HX2246: "Haisstronica 360 PCS Brass Open Barrel Spade Connector Kit, 3 Widths",
  HX2247: "Haisstronica 360 PCS Tinned Brass Open Barrel Spade Connector Kit, 3 Widths",
};

const openBarrelHighlights = {
  HX2154: "Dual-Crimp Wings, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Removable Connections, Speaker Connectors",
  HX2248: "Dual-Crimp Wings, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Removable Connections, Speaker Connectors",
  HX2246: "Dual-Crimp Wings, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Removable Connections, Speaker Connectors",
  HX2247: "Dual-Crimp Wings, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Removable Connections, Speaker Connectors",
};

const boxedNylonTitles = {
  HX2128: "Haisstronica 220 PCS Insulated Spade Connector Kit, Male/Female, AWG 22-10",
  HX2129: "Haisstronica 420 PCS Insulated Spade Connector Kit, Male/Female, AWG 22-10",
  HX2127: "Haisstronica 120 PCS Insulated Spade Connector Kit, Male/Female, AWG 22-10",
};

const boxedNylonHighlight = "Divided Case Assortment, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Component Removal Without Rewiring";

const bottleSpecs = {
  HX2133: { pcs: 120, color: "Yellow", gender: "M/F", phrase: "Male/Female", awg: "12-10" },
  HX2132: { pcs: 200, color: "Red", gender: "M/F", phrase: "Male/Female", awg: "22-16" },
  HX2135: { pcs: 200, color: "Red", gender: "Female", phrase: "Female", awg: "22-16" },
  HX2134: { pcs: 200, color: "Blue", gender: "Female", phrase: "Female", awg: "16-14" },
  HX2137: { pcs: 200, color: "Blue", gender: "Male", phrase: "Male", awg: "16-14" },
  HX2139: { pcs: 120, color: "Yellow", gender: "Male", phrase: "Male", awg: "12-10" },
  HX2138: { pcs: 200, color: "Red", gender: "Male", phrase: "Male", awg: "22-16" },
  HX2131: { pcs: 200, color: "Blue", gender: "M/F", phrase: "Male/Female", awg: "16-14" },
  HX2136: { pcs: 120, color: "Yellow", gender: "Female", phrase: "Female", awg: "12-10" },
};

const finalUpdates = {};
for (const [sku, title] of Object.entries(openBarrelTitles)) {
  finalUpdates[sku] = {
    title,
    titleKeyword: "open barrel spade connector kit",
    highlight: openBarrelHighlights[sku],
    bullet4: "VEHICLE, MARINE AND GENERAL WIRING: Supports compatible speaker tabs, switches, relays, trailer and motorcycle accessories, protected marine wiring, and general terminal-crimping projects",
    change: "Title增加Brass/Tinned Brass材质区分，三种具体宽度保留在Bullet；Highlights前置汽车/拖车/摩托维修与船舶接线，并保留目标ASIN流量词Speaker Connectors",
  };
}

finalUpdates.HX1551 = {
  highlight: "Manufacturer 0.75 mm² Size Reference, Control Panel Terminations, Contained Stranded Conductors",
  bullet1: "SINGLE-SIZE REFILL: Includes 1000 red ferrules for AWG 20 conductors; 0.75 mm² is the manufacturer size reference, not a literal AWG conversion or second size",
  change: "将0.75 mm²从公制换算改为制造商规格参考，避免把AWG 20错误解释为0.75 mm²字面换算",
};

for (const [sku, title] of Object.entries(boxedNylonTitles)) {
  finalUpdates[sku] = {
    title,
    titleKeyword: "insulated spade connector kit",
    highlight: boxedNylonHighlight,
    bullet4: "VEHICLE, MARINE AND GENERAL WIRING: Supports compatible auto, trailer and motorcycle repairs, protected marine wiring, and general terminal-crimping projects where components may need removal",
    change: "Title补入Insulated与Male/Female；Highlights改为分格盒组套角色、汽车/拖车/摩托维修、船舶接线和可拆维护价值；通用接线与端子压接完整放入Bullet 4",
  };
}

for (const [sku, spec] of Object.entries(bottleSpecs)) {
  const title = `Haisstronica ${spec.pcs} PCS ${spec.color} Insulated Spade Connectors, ${spec.gender}, ${spec.awg} AWG`;
  const highlight = `Single-Size ${spec.phrase} Refills, Auto, Trailer & Motorcycle Repairs, Marine Wiring, Component Replacement Without Rewiring`;
  finalUpdates[sku] = {
    title,
    titleKeyword: "insulated spade connectors",
    highlight,
    bullet4: "VEHICLE, MARINE AND GENERAL WIRING: Supports compatible auto, trailer and motorcycle repairs, protected marine wiring, and general terminal-crimping projects that may need component replacement",
    change: "Title补入Insulated；Highlights改为单规格补货角色、汽车/拖车/摩托维修、船舶接线和部件更换价值，仅按已验证性别变化；通用接线与端子压接完整放入Bullet 4",
  };
}

updateRows("子ASIN最终文案", (row) => finalUpdates[row.SKU] !== undefined, (row) => {
  const update = finalUpdates[row.SKU];
  const patch = {
    "新标题": update.title ?? row["新标题"],
    "标题关键词": update.titleKeyword ?? row["标题关键词"],
    "新亮点": update.highlight ?? row["新亮点"],
    "相对旧版主要变化": update.change ?? row["相对旧版主要变化"],
  };
  patch["标题字符数"] = String(patch["新标题"]).length;
  patch["亮点字符数"] = String(patch["新亮点"]).length;
  if (update.bullet1) {
    patch["Bullet 1"] = update.bullet1;
    patch["B1字符"] = update.bullet1.length;
  }
  if (update.bullet4) {
    patch["Bullet 4"] = update.bullet4;
    patch["B4字符"] = update.bullet4.length;
  }
  return patch;
});

const sortingUpdates = {};
for (const sku of Object.keys(openBarrelTitles)) {
  sortingUpdates[sku] = {
    first: "Dual-Crimp Wings",
    scene: "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
    benefit: "Removable Connections",
    traffic: "Speaker Connectors",
    source: "用户2026-07-27确认使用场景：汽车/拖车/摩托电气维修、船舶与海事接线、通用电气接线与端子压接；VOC补充speaker wiring、automotive speaker、switch/relay和general electrical repair；SellerSprite目标ASIN流量词Speaker Connectors",
    trafficReason: "目标ASIN B0G5YCSMJQ与B0GYDRFSQ6均将Speaker Connectors识别为主流量词；月搜索量7,327，searchesRank 174,308/175,299，traffic share 1；同父体共享使用",
    fact: "双压接翼和Brass/Tinned Brass由本品资料确认；三类使用场景由用户确认，车辆与通用电气任务另有VOC支持；Marine Wiring仅为适用场景，不代表防水或Marine Grade性能",
    voc: "高：压接结构、车辆维修、speaker/switch/relay连接和可拆维护均有VOC；船舶场景作为用户确认的产品用途准入并保留非防水边界",
    competitor: "竞品8个插簧ASIN中0个明确Double/Dual Crimp，1个明确独立/透明护套；材质属于品类共性，不单独称优势",
    order: "PASS：核心差异→场景→利益→目标ASIN流量词",
  };
}

sortingUpdates.HX1551 = {
  first: "Manufacturer 0.75 mm² Size Reference",
  scene: "Control Panel Terminations",
  benefit: "Contained Stranded Conductors",
  traffic: "不准入",
  source: "制造商规格资料：AWG 20为主规格，0.75 mm²为制造商尺寸参考；US Reviews R3TMEPGK622KNN customer panel installations、R17183UFG02YH3 control panel wiring/terminal blocks",
  trafficReason: "精准Ferrule大词已由Title承接，其余候选为过泛、工具或错形态词；不强塞重复流量词",
  fact: "AWG 20、1000PCS单规格袋装由本品资料确认；0.75 mm²仅作为制造商规格参考，不是AWG 20的字面换算或第二规格",
  voc: "高：端子台与绞线收束为父体VOC核心；单规格补货与制造商规格参考为产品角色和选型信息",
  competitor: "4个Ferrule竞品中3个为单规格产品，多个为1000PCS，且竞品已有AWG/mm²并列标注；首位按高价值选型事实回退，不冒充市场差异",
  order: "PASS：无市场差异时以高价值制造商规格参考回退",
};

for (const sku of Object.keys(boxedNylonTitles)) {
  sortingUpdates[sku] = {
    first: "Divided Case Assortment",
    scene: "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
    benefit: "Component Removal Without Rewiring",
    traffic: "不准入",
    source: "产品事实：三线规公母混装与分格盒；用户2026-07-27确认车辆维修、船舶接线和通用端子压接场景；专项VOC 24条去重评论支持automotive service、trailer wiring、appliance repair和workbench inventory",
    trafficReason: "核心精准词spade connector kit已由Title承接；未发现同时满足父体流量来源、相关性与不重复条件的额外词，不强塞",
    fact: "Male/Female、三线规配比和分格盒由本品资料确认；三类场景由用户确认，车辆与通用维修另有父体VOC；Marine Wiring不升级为防水性能",
    voc: "高：一次备齐、公母选型、车辆/拖车维修、可维护快断和分格作业均有父体证据；船舶场景按已确认用途准入并保留非防水边界",
    competitor: "首位用于定义盒装父体的购买角色并与瓶装单规格补货区隔；不宣称行业唯一，具体数量与配比仍由Bullet 1承担",
    order: "PASS：父体购买角色→稳定场景→可拆维护利益；无合格非重复流量词不强塞",
  };
}

for (const [sku, spec] of Object.entries(bottleSpecs)) {
  sortingUpdates[sku] = {
    first: `Single-Size ${spec.phrase} Refills`,
    scene: "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
    benefit: "Component Replacement Without Rewiring",
    traffic: "不准入",
    source: "产品事实：按线规、颜色和性别提供单规格瓶装；用户2026-07-27确认车辆维修、船舶接线和通用端子压接场景；本品父体9条去重评论支持automotive、general electrical与low-voltage项目",
    trafficReason: "spade connector(s)与male/female组合已由Title承接；其余候选过泛、重复或与部分性别子体不匹配，不强塞",
    fact: "单规格补货角色、颜色、线规和性别由本品资料确认；三类场景由用户确认，车辆与通用电气任务另有父体VOC；不下放为某一颜色独立需求证据",
    voc: "高：单规格补货、车辆/摩托维修、通用接线、快断维护与压接边界是父体核心；船舶场景保留普通绝缘、非防水边界",
    competitor: "单规格/单性别补货也是同形态类目角色，因此不宣称市场唯一；首位用于清晰区分本父体与盒装混装父体",
    order: "PASS：父体购买角色→稳定场景→部件更换利益；无合格非重复流量词不强塞",
  };
}

updateRows("Highlights最终排序", (row) => sortingUpdates[row.SKU] !== undefined, (row) => {
  const update = sortingUpdates[row.SKU];
  const highlight = finalUpdates[row.SKU]?.highlight ?? row["最终Highlights"];
  const split = splitHighlight(highlight);
  return {
    "首位产品特性短语": update.first,
    "具体场景短语": update.scene,
    "价值/利益短语": update.benefit,
    "流量词": update.traffic,
    "前三类美国市场语言来源": update.source,
    "流量词来源/未准入原因": update.trafficReason,
    "事实准入结论": update.fact,
    "VOC买家价值权重": update.voc,
    "竞品覆盖与差异结论": update.competitor,
    "前75实际字符": split.first75,
    "第76-125实际字符": split.tail,
    "最终Highlights": highlight,
    "字符数": highlight.length,
    "顺序校验": update.order,
  };
});

updateRows("父体优化逻辑", (row) => row["父ASIN"] === "B0GYDQFTFD", {
  "核心用户任务": "在汽车、拖车、摩托车、受保护的船舶线路及通用电气项目中，选择匹配插片宽度和公母端，用open-barrel钳完成导体翼与绝缘翼压接并保留拆装能力",
  "购买驱动力": "插片宽度透明、公母配套、双翼压接、工具匹配、车辆/船舶/通用接线场景、可拆维护与收纳效率",
  "Title逻辑": "Title锁定Open Barrel Spade Connector Kit并直接区分Brass/Tinned Brass；三种具体宽度保留在Bullet 1，Title用3 Widths控制75字符",
  "Highlights逻辑": "Dual-Crimp Wings → Auto/Trailer/Motorcycle Repairs + Marine Wiring → Removable Connections → Speaker Connectors；通用电气接线与端子压接完整放入Bullet 4",
  "关键词分配": "Title承接open barrel spade connector kit；Highlights承接目标ASIN主流量词Speaker Connectors；Bullets覆盖车辆、受保护船舶、通用端子压接及speaker长尾",
});

updateRows("父体优化逻辑", (row) => row["父ASIN"] === "B0BB1K6MR6", {
  "Highlights逻辑": "盒装突出Exact Per-Size Counts与Reusable Compartment Case；AWG 20袋装使用Manufacturer 0.75 mm² Size Reference，明确其不是AWG字面换算或第二规格",
});

updateRows("父体优化逻辑", (row) => row["父ASIN"] === "B0G34M5H1S", {
  "核心用户任务": "按红/蓝/黄线规选择公母端，在汽车、拖车、摩托车、受保护的船舶线路及通用电气项目中完成绝缘端子压接和可维护快断连接",
  "购买驱动力": "精确公母数量矩阵、颜色识别、分格盒一次备齐、车辆/船舶/通用接线场景、快断维护与适配确认",
  "Title逻辑": "Title使用Insulated Spade Connector Kit并保留Male/Female与AWG 22-10，数量按子体替换；不再遗漏公母身份",
  "Highlights逻辑": "Divided Case Assortment → Auto/Trailer/Motorcycle Repairs + Marine Wiring → Component Removal Without Rewiring；通用接线与端子压接完整放入Bullet 4",
  "关键词分配": "Title承接insulated spade connector kit、male/female与AWG；Bullets自然承接quick disconnect wire connectors、automotive electrical connectors；无合格非重复流量词不强塞Highlights",
});

updateRows("父体优化逻辑", (row) => row["父ASIN"] === "B0G34TDVKF", {
  "核心用户任务": "确认线规、颜色、性别与插片尺寸，补充高频规格，并在汽车、拖车、摩托车、受保护的船舶线路和通用电气项目中完成压接与部件更换",
  "购买驱动力": "单规格补货、性别和线规透明、车辆/船舶/通用接线场景、快断维护、瓶装库存及非热缩防水边界",
  "Title逻辑": "同父体统一为Brand + PCS + Color + Insulated Spade Connectors + Gender + AWG；Male/Female在75字符内可缩写为M/F",
  "Highlights逻辑": "Single-Size [Gender] Refills → Auto/Trailer/Motorcycle Repairs + Marine Wiring → Component Replacement Without Rewiring；通用接线与端子压接完整放入Bullet 4",
  "关键词分配": "Title承接insulated spade connectors、颜色、性别与AWG；Bullets承接quick disconnect和automotive场景；不重复Title，不把父体流量词强塞给不匹配性别子体",
});

updateRows("Highlights细场景证据", (row) => row["父ASIN"] === "B0GYDQFTFD", {
  "原宽泛场景": "Vehicle / General Electrical Wiring",
  "细化场景短语": "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
  "美国Review原始锚点": "用户2026-07-27确认三类用途；VOC支持speaker wiring、car audio、vehicle accessories、switches/relays、trailer和small electrical repair",
  "规范化方式": "Highlights优先车辆维修与船舶接线，保留Removable Connections和Speaker Connectors；通用接线与端子压接完整进入Bullet 4",
  "使用边界": "Marine Wiring指受保护的普通接线场景；独立护套不是热缩防水密封，不写Marine Grade或所有接口通用",
});

updateRows("Highlights细场景证据", (row) => row["父ASIN"] === "B0G34M5H1S", {
  "原宽泛场景": "Vehicle / Marine / General Electrical Wiring",
  "细化场景短语": "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
  "美国Review原始锚点": "用户2026-07-27确认三类用途；专项VOC 24条去重评论支持automotive service、trailer wiring、appliance repair和workbench inventory",
  "规范化方式": "Highlights优先车辆维修与船舶接线，并保留Component Removal Without Rewiring；通用接线与端子压接完整进入Bullet 4",
  "使用边界": "仍需确认AWG、mating tab与工具；Marine Wiring不代表防水、Marine Grade或所有船舶接口通用",
});

updateRows("Highlights细场景证据", (row) => row["父ASIN"] === "B0G34TDVKF", {
  "原宽泛场景": "Vehicle / Marine / General Electrical Wiring",
  "细化场景短语": "Auto, Trailer & Motorcycle Repairs; Marine Wiring; General Wiring & Terminal Crimping",
  "美国Review原始锚点": "用户2026-07-27确认三类用途；本品父体9条去重评论支持automotive、general electrical与low-voltage项目；同形态竞品支持automotive electronics和general repairs",
  "规范化方式": "Highlights优先车辆维修与船舶接线，并保留Component Replacement Without Rewiring；通用接线与端子压接完整进入Bullet 4",
  "使用边界": "不声明10A/12V额定、防水、Marine Grade或所有接口兼容；颜色、线规与性别仍按子体确认",
});

updateRows("Highlights候选池证据", (row) => row["候选短语"] === "Dual-Crimp Wings", {
  "最终准入与排序": "准入，排序1：结构性回应核心失败模式",
});

updateRows("Highlights候选池证据", (row) => row["候选短语"] === "0.75 mm² Metric Reference", {
  "候选短语": "Manufacturer 0.75 mm² Size Reference",
  "自有产品事实依据": "制造商资料以AWG 20为主规格，并列0.75 mm²作为制造商尺寸参考；不是字面换算或第二规格",
  "竞品覆盖/差异判断": "竞品已有AWG/mm²并列标注，不能定义为市场差异",
  "VOC决策价值": "用于防止买家把两个标注理解为两个尺寸或把0.75 mm²误认成AWG 20字面换算",
  "最终准入与排序": "准入，排序1：无已验证市场差异时的高价值制造商规格参考",
});

updateRows("Highlights候选池证据", (row) => row["父ASIN"] === "B0G34M5H1S" && row["候选短语"] === "Thickened Barrel-and-Sleeve Construction", {
  "候选短语": "Divided Case Assortment",
  "自有产品事实依据": "三个子体均为三线规公母配对并使用分格盒；具体数量矩阵由各子体Bullet 1确认",
  "竞品覆盖/差异判断": "不宣称行业唯一；用于定义盒装父体购买角色并与瓶装单规格补货区隔",
  "VOC决策价值": "直接回答一次备齐、公母选型与分类取用任务，比生硬组合结构词更容易被买家理解",
  "Title去重检查": "Title写Kit与Male/Female，但未写Divided Case及分格盒组套角色",
  "最终准入与排序": "准入，排序1：父体购买角色；后接稳定场景与可拆维护价值",
});

updateRows("Highlights候选池证据", (row) => row["父ASIN"] === "B0G34TDVKF" && row["候选短语"] === "Thickened Barrel-and-Sleeve Construction", {
  "候选短语": "Single-Size [Gender] Refills",
  "自有产品事实依据": "九个子体均按单一线规、颜色和性别瓶装供货；最终短语仅按Male/Female事实替换变量",
  "竞品覆盖/差异判断": "同形态竞品也有单规格/单性别补货，不宣称市场唯一；用于清晰定义父体购买角色",
  "VOC决策价值": "回应买家补充高频消耗规格的任务，避免与盒装混装套装使用同一开头",
  "Title去重检查": "Title含数量、颜色、性别与AWG，但未直接表达补货角色",
  "最终准入与排序": "准入，排序1：父体购买角色；同父体结构统一，仅按性别事实变化",
});

updateRows("Highlights差异卖点证据", (row) => row["候选短语"] === "Thickened Barrel-and-Sleeve Construction", {
  "候选短语": "Thick Crimp Barrels and Thick-Wall Nylon Sleeves",
  "差异结论与表达边界": "自然化为两个客观产品事实；本版不作为Highlights首短语，保留在Bullet 3与证据层，不写Better Quality、绝对耐久或量化拉力",
});

updateRows("Highlights差异卖点证据", (row) => row["候选短语"] === "Secure Crimp Hold", {
  "候选短语": "Correct-Die Crimping",
  "本品事实依据": "正确绝缘端子模具与轻拉检查由VOC流程和使用边界支持；没有量化拉脱测试",
  "竞品覆盖结果": "竞品普遍覆盖secure/strong crimp利益词，不能构成差异",
  "差异结论与表达边界": "不进入Highlights；保留在Bullet 3的工具与pull-check流程，不写Secure Crimp Hold、Permanent Hold或Heavy Duty",
});

updateRows("Highlights差异卖点证据", (row) => row["候选短语"] === "Secure Sleeve Fit + Secure Crimp Hold", {
  "候选短语": "Secure Sleeve Fit + Correct-Die Crimping",
  "本品事实依据": "Secure Sleeve Fit有本品资料和评论支持；正确模具与轻拉检查属于操作边界，不等同于绝对拉脱性能",
  "差异结论与表达边界": "不作为Highlights核心差异；可在Bullet中说明护套配合、正确模具和pull-check，不写绝对故障免疫",
});

updateRows("尼龙铲型统一痛点", (row) => row["痛点编号"] === "P2", {
  "Highlights影响": "Highlights优先表达盒装混装或瓶装补货角色；Thick Crimp Barrels与Thick-Wall Nylon Sleeves保留为客观事实，不再使用生硬的Secure Crimp Hold",
  "Bullets/后续验证动作": "Bullet解释厚壁结构、正确die和轻拉检查；后续建议补金属壁厚与拉脱力数据，未验证前不写绝对保持力",
});

updateRows("反痛点卖点验证池", (row) => row["对应痛点"] === "P2", {
  "候选反痛点短语": "Thick Crimp Barrels + Correct-Die Crimping",
  "最低证明要求": "金属压接筒加厚为已确认产品事实；正确模具与轻拉检查由使用流程支持；量化壁厚和拉脱力待补",
  "当前Highlights结论": "不作为首短语；客观结构与正确压接流程保留在Bullets",
  "验证通过后的表达边界": "有量化测试后再升级拉脱性能表达；当前不写Heavy Duty、Permanent Hold或绝对拉力",
});

updateRows("声明边界账本", (row) => ["B0G34M5H1S", "B0G34TDVKF"].includes(row["父ASIN"]) && String(row["候选声明"] ?? "").includes("Thickened Crimp Barrel"), {
  "候选声明": "Thick Crimp Barrels / Thick-Wall Nylon Sleeves",
  "使用边界/待验证项": "可写客观结构事实与Secure Sleeve Fit；压接牢固需绑定正确模具和轻拉检查，不写Better Quality、Strongest、Crack-Proof、Heavy Duty或量化性能",
});

upsertRow("Highlights候选池证据", "候选短语", "Speaker Connectors", {
  "父ASIN": "B0GYDQFTFD",
  "适用范围": "全部4个子体",
  "候选短语": "Speaker Connectors",
  "自有产品事实依据": "产品用于兼容speaker tabs与car stereo连接；目标ASIN B0G5YCSMJQ/B0GYDRFSQ6 SellerSprite均直接识别该词",
  "竞品覆盖/差异判断": "属于精准流量语言，不作为差异卖点；放在Highlights末尾",
  "VOC决策价值": "本品与同款VOC均明确出现speaker wiring、automotive speakers和car audio任务",
  "Title去重检查": "Title未包含speaker词根",
  "最终准入与排序": "准入，排序4：目标ASIN主流量词；月搜索量7,327，searchesRank 174,308/175,299，traffic share 1",
});

upsertRow("卖家精灵ABA", "关键词", "speaker connectors", {
  "品类组": "open_barrel_spade",
  "种子词": "open barrel terminals",
  "关键词": "speaker connectors",
  "月搜索量": 7327,
  "月购买量": 216,
  "购买率": 0.0295,
  "ABA排名": 174308,
  "商品数": 27602,
  "供需比": 0.27,
  "建议竞价": 0.88,
  "竞价下限": 0.66,
  "竞价上限": 1.1,
  "标题密度": 0,
});

const replacementPairs = [
  ["0.75 mm² Metric Reference", "Manufacturer 0.75 mm² Size Reference"],
  ["0.75 mm² is the metric conversion reference, not a second size", "0.75 mm² is the manufacturer size reference, not a literal AWG conversion or second size"],
  ["用户确认AWG 20为主规格，0.75 mm²为公制换算", "制造商资料以AWG 20为主规格，0.75 mm²为制造商尺寸参考，并非字面换算"],
  ["用户确认公制换算", "制造商规格资料"],
  ["0.75 mm²换算说明", "制造商0.75 mm²规格参考说明"],
  ["AWG 20、0.75 mm²换算", "AWG 20与制造商0.75 mm²规格参考"],
];

for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange();
  const values = used.values;
  let changed = false;
  const next = values.map((row) => row.map((value) => {
    if (typeof value !== "string") return value;
    let output = value;
    for (const [from, to] of replacementPairs) output = output.split(from).join(to);
    if (output !== value) changed = true;
    return output;
  }));
  if (changed) used.values = next;
}

const finalData = sheetData("子ASIN最终文案");
const finalByAsin = new Map(finalData.rows.slice(1).map((row) => {
  const object = Object.fromEntries(finalData.header.map((field, col) => [field, row[col]]));
  return [String(object.ASIN), object];
}));

updateRows("校验与风险", () => true, (row) => {
  const item = finalByAsin.get(String(row.ASIN));
  if (!item) return {};
  const module = String(row["模块"] ?? "");
  if (module === "Title") {
    const value = String(item["新标题"] ?? "");
    return { "结果": value.length <= 75 ? "PASS" : "FAIL", "当前值/说明": value };
  }
  if (module === "Highlights") {
    const value = String(item["新亮点"] ?? "");
    const pass = value.length <= 125 && !/[.!?]$/.test(value);
    return { "结果": pass ? "PASS" : "FAIL", "当前值/说明": value };
  }
  const bulletMatch = module.match(/^Bullet ([1-5])$/);
  if (bulletMatch) {
    const value = String(item[`Bullet ${bulletMatch[1]}`] ?? "");
    const pass = value.length >= 10 && value.length <= 255 && !/[.!?]$/.test(value);
    return { "结果": pass ? "PASS" : "FAIL", "当前值/说明": value };
  }
  if (module === "整套文案") {
    const fields = ["新标题", "新亮点", "Bullet 1", "Bullet 2", "Bullet 3", "Bullet 4", "Bullet 5"];
    const combined = fields.map((field) => String(item[field] ?? "")).join(" ").toLowerCase();
    const forbidden = ["99.99%", "marine grade", "vibration-proof", "universal secure crimp"];
    const hit = forbidden.find((term) => combined.includes(term));
    return { "结果": hit ? "FAIL" : "PASS", "当前值/说明": hit ? `命中禁用词：${hit}` : "无硬规则错误" };
  }
  return {};
});

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});

console.log(JSON.stringify({ outputPath, formulaErrors: errors.ndjson }, null, 2));
