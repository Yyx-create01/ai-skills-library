import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const sourcePath = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_Listing文案优化_20260724_Highlights逐父体确认版_瓶装圆形确认/热缩接线端子_Listing文案总表_Highlights逐父体确认版_瓶装圆形确认.xlsx";
const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/热缩接线端子_Listing文案优化_20260727_Highlights逐父体确认合并版";
const outputPath = path.join(outputDir, "热缩接线端子_Listing文案总表_Highlights逐父体确认合并版.xlsx");

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));

const highlights = {
  HX1079: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX1080: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX1081: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX2109: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX2110: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX2111: "Add or Remove Wires Without Fully Removing Screws, Fuse Block and Amp Wiring, Brazed-Seam Crimp Barrels, Fork Connectors",
  HX2112: "Fork Size and Wire Range Selection for Fuse Blocks and Amps, Printed Sleeve Markings, Separate Compartments, Fork Connectors",
  HX1259: "Wire Range Selection for Fuse Blocks and Amps, Printed Sleeve Markings, Separate Compartments, Fork Connectors",
  HX1126: "Sturdy Bullet Contacts, Secure Male/Female Fit, Motorcycle Lighting and Car Audio Wiring, Male and Female Wire Connectors",
  HX1591: "Reinforced Case, Removable, Refillable Bins, Quick Disconnects for Motorcycle Lighting and Car Audio, Bullet Wire Connectors",
  HX1369: "Reinforced Case, Removable, Refillable Bins, Four Connector Types, Vehicle Harness Rewiring, Heat Shrink Butt Connectors",
  HX1462: "Reinforced Case, Removable, Refillable Bins, Six Connector Types, Vehicle Harness Rewiring, Heat Shrink Butt Connectors",
  HX1460: "Reinforced Case, Removable, Refillable Bins, Six Connector Types, Vehicle Harness Rewiring, Heat Shrink Butt Connectors",
  HX1461: "Reinforced Case, Removable, Refillable Bins, Six Connector Types, Vehicle Harness Rewiring, Heat Shrink Butt Connectors",
  HX1602: "Bullet Connectors Included, Boat Power and Trailer Light Wiring, Five Connection Styles in One Case, Electrical Connectors",
};

const commonMeta = {
  forkBottle: {
    first: "Add or Remove Wires Without Fully Removing Screws",
    firstType: "behavioral_task_value",
    firstStatus: "VOC-supported task value; not a superiority claim",
    firstBasis: "叉型开口对应无需完全拆下螺丝即可增减导线的任务价值；属于结构价值，不表述为竞品没有。",
    categories: "value_benefit；specific_scenario；differentiated_selling_point；traffic_term",
    sources: "Add or Remove Wires Without Fully Removing Screws <- fork-terminal task logic and VOC behavior chain；Fuse Block and Amp Wiring <- parent/category US review task language；Brazed-Seam Crimp Barrels <- confirmed product fact；Fork Connectors <- parent-family SellerSprite traffic keyword",
    originals: "叉型端子用于螺丝接线、增减导线和检修；评论任务指向fuse block/amp wiring；本品资料确认Brazed-Seam；SellerSprite词为fork connectors",
    normalized: "安装行为压缩为自然美国英语任务短语；场景使用美国电气维修常用表达；工艺与流量词仅做标准大小写和连字符校正",
    usStatus: "source-anchored US task phrase；US wiring application phrase；confirmed US product phrase；validated US search phrase",
    refs: "voc_parent:B09N733YGP|瓶装叉型热缩；competitor_review_pool:253；product_fact:Brazed-Seam；keyword:fork connectors",
  },
  forkBox210: {
    first: "Fork Size and Wire Range Selection for Fuse Blocks and Amps",
    firstType: "selection_support",
    firstStatus: "confirmed product structure + VOC selection pain",
    firstBasis: "回应线规、叉口和螺丝位选错问题；Printed Sleeve Markings与分格收纳为本品已验证事实。",
    categories: "value_benefit；differentiated_selling_point；comparison_relevant_detail；traffic_term",
    sources: "Fork Size and Wire Range Selection for Fuse Blocks and Amps <- VOC selection task；Printed Sleeve Markings <- confirmed product fact；Separate Compartments <- box structure fact；Fork Connectors <- parent-family SellerSprite traffic keyword",
    originals: "VOC集中在wire range/fork size选择；本品套管有规格印字；盒装分格；SellerSprite词为fork connectors",
    normalized: "选择任务、印字和分格结构均压缩为美国买家可直接理解的短语；流量词只做大小写校正",
    usStatus: "source-anchored US selection phrase；confirmed US product phrase；confirmed US storage phrase；validated US search phrase",
    refs: "voc_parent:B09N733YGP|盒装叉型热缩；product_fact:printed markings,separate compartments；keyword:fork connectors",
  },
  forkBox330: {
    first: "Wire Range Selection for Fuse Blocks and Amps",
    firstType: "selection_support",
    firstStatus: "confirmed product structure + VOC selection pain",
    firstBasis: "该子体为固定#10叉口组合，重点保留线规选择、规格印字与分格取用，不重复标题中的固定规格。",
    categories: "value_benefit；differentiated_selling_point；comparison_relevant_detail；traffic_term",
    sources: "Wire Range Selection for Fuse Blocks and Amps <- VOC selection task；Printed Sleeve Markings <- confirmed product fact；Separate Compartments <- box structure fact；Fork Connectors <- parent-family SellerSprite traffic keyword",
    originals: "VOC集中在wire range选择；本品套管有规格印字；盒装分格；SellerSprite词为fork connectors",
    normalized: "选择任务、印字和分格结构均压缩为美国买家可直接理解的短语；流量词只做大小写校正",
    usStatus: "source-anchored US selection phrase；confirmed US product phrase；confirmed US storage phrase；validated US search phrase",
    refs: "voc_parent:B09N733YGP|盒装叉型热缩；product_fact:printed markings,separate compartments；keyword:fork connectors",
  },
  bullet220: {
    first: "Sturdy Bullet Contacts",
    firstType: "comparative_voc_signal",
    firstStatus: "confirmed product fact + comparative VOC signal; not incidence data",
    firstBasis: "本品资料支持端子结构；相较699条竞品评论池，金属薄软、弯曲或开裂及插合失配是更突出的竞品问题，但分层评论样本不用于计算真实发生率。",
    categories: "differentiated_selling_point；value_benefit；specific_scenario；traffic_term",
    sources: "Sturdy Bullet Contacts <- confirmed product fact plus comparative VOC issue pattern；Secure Male/Female Fit <- own-product VOC and competitor fit complaints；Motorcycle Lighting and Car Audio Wiring <- US review task language；Male and Female Wire Connectors <- target-ASIN SellerSprite and ad-transaction evidence",
    originals: "竞品痛点：金属薄软/弯曲/开裂、公母端过紧过松或无法插合；本品相关差评较少；评论场景指向motorcycle lighting和car audio；流量词为male and female wire connectors",
    normalized: "避免better/never loose等比较和绝对承诺；用Sturdy与Secure表达可感知价值；场景及流量词保持美国市场常用词形",
    usStatus: "natural US product phrase；natural US fit phrase；source-anchored US task phrase；validated US search phrase",
    refs: "voc_parent:B0C6PLQCPD|盒装子弹头；competitor_review_pool:699；keyword:B08FT2JX32|male and female wire connectors",
  },
  bullet560: {
    first: "Reinforced Case",
    firstType: "case_structure",
    firstStatus: "confirmed product fact",
    firstBasis: "蓝黄盒结构、可拆料盒和可补充复用均由本品资料确认；不以VOC未提及作为排除条件。",
    categories: "differentiated_selling_point；comparison_relevant_detail；specific_scenario；traffic_term",
    sources: "Reinforced Case <- confirmed product fact；Removable, Refillable Bins <- confirmed product fact；Quick Disconnects for Motorcycle Lighting and Car Audio <- transferred parent VOC task language；Bullet Wire Connectors <- target-ASIN SellerSprite Top30 phrase with valid search rank",
    originals: "本品蓝黄盒为加固箱体、可拆卸料盒且可补充复用；父体评论场景为motorcycle lighting/car audio；SellerSprite原词bullet wire connectors",
    normalized: "收纳结构使用美国工具箱常见短语；场景强调quick disconnect任务；流量词仅标准大小写",
    usStatus: "confirmed US product phrase；confirmed US storage phrase；source-anchored US task phrase；validated US search phrase",
    refs: "product_fact:B0BMFLN9Z6|reinforced removable refillable case；voc_transfer:B0C6PLQCPD；keyword:B0BMFLN9Z6|bullet wire connectors",
  },
  mixed620: {
    first: "Reinforced Case",
    firstType: "case_structure",
    firstStatus: "confirmed product fact + competitor listing comparison",
    firstBasis: "蓝黄工具箱、可拆卸和可补充料盒为已验证产品事实；连接类型数量按该子体BOM区分。",
    categories: "differentiated_selling_point；comparison_relevant_detail；comparison_relevant_detail；specific_scenario；traffic_term",
    sources: "Reinforced Case <- confirmed product fact；Removable, Refillable Bins <- confirmed product fact；Four Connector Types <- child BOM；Vehicle Harness Rewiring <- parent VOC task language；Heat Shrink Butt Connectors <- parent core SellerSprite traffic keyword",
    originals: "本品蓝黄盒加固、料盒可拆可补充；HX1369为四种连接类型；评论场景为vehicle harness rewiring；流量词为heat shrink butt connectors",
    normalized: "箱体、料盒和连接类型使用美国市场常用比较短语；场景和流量词保持已验证词形",
    usStatus: "confirmed US product phrase；confirmed US storage phrase；objective comparison detail；source-anchored US task phrase；validated US search phrase",
    refs: "product_fact:B09KBF7T6R；voc_parent:B0D8BG67G8；competitor_review_pool:1058；keyword:B09KBF7T6R|heat shrink butt connectors",
  },
  mixedSingleColor: {
    first: "Reinforced Case",
    firstType: "case_structure",
    firstStatus: "confirmed product fact + competitor listing comparison",
    firstBasis: "蓝黄工具箱、可拆卸和可补充料盒为已验证产品事实；连接类型数量按单色子体BOM区分。",
    categories: "differentiated_selling_point；comparison_relevant_detail；comparison_relevant_detail；specific_scenario；traffic_term",
    sources: "Reinforced Case <- confirmed product fact；Removable, Refillable Bins <- confirmed product fact；Six Connector Types <- child BOM；Vehicle Harness Rewiring <- parent VOC task language；Heat Shrink Butt Connectors <- parent core SellerSprite traffic keyword",
    originals: "本品蓝黄盒加固、料盒可拆可补充；单色子体为六种连接类型；评论场景为vehicle harness rewiring；流量词为heat shrink butt connectors",
    normalized: "箱体、料盒和连接类型使用美国市场常用比较短语；场景和流量词保持已验证词形",
    usStatus: "confirmed US product phrase；confirmed US storage phrase；objective comparison detail；source-anchored US task phrase；validated US search phrase",
    refs: "product_fact:B09ZXHZDXH/B09ZXFFJ1S/B09ZX7YMJC；voc_parent:B0D8BG67G8；competitor_review_pool:1058；keyword_source:B09KBF7T6R",
  },
  mixed540: {
    first: "Bullet Connectors Included",
    firstType: "assortment_structure",
    firstStatus: "confirmed child contents + transferred VOC",
    firstBasis: "相较常见四类混装，该子体增加子弹头并形成五种连接方式；属于客观组套内容，不写优于所有竞品。",
    categories: "differentiated_selling_point；specific_scenario；value_benefit；traffic_term",
    sources: "Bullet Connectors Included <- confirmed child contents；Boat Power and Trailer Light Wiring <- same-form own and competitor VOC task language；Five Connection Styles in One Case <- confirmed assortment structure；Electrical Connectors <- same-form own-ASIN SellerSprite traffic keyword",
    originals: "该子体包含bullet connectors并覆盖五种连接方式；评论任务指向boat power和trailer light repairs；同形态本品B08JGFGQXL流量词为electrical connectors",
    normalized: "组套内容、场景和一盒多连接方式均压缩为自然美国英语短语；流量词保持原词形",
    usStatus: "confirmed US product phrase；source-anchored US task phrase；objective comparison detail；validated US search phrase",
    refs: "product_fact:B0BZNK59P3；same_form_own_reviews:204；competitor_review_pool:1058；keyword_source:B08JGFGQXL|electrical connectors",
  },
};

const skuMeta = {
  HX1079: commonMeta.forkBottle, HX1080: commonMeta.forkBottle, HX1081: commonMeta.forkBottle,
  HX2109: commonMeta.forkBottle, HX2110: commonMeta.forkBottle, HX2111: commonMeta.forkBottle,
  HX2112: commonMeta.forkBox210, HX1259: commonMeta.forkBox330,
  HX1126: commonMeta.bullet220, HX1591: commonMeta.bullet560,
  HX1369: commonMeta.mixed620, HX1462: commonMeta.mixedSingleColor,
  HX1460: commonMeta.mixedSingleColor, HX1461: commonMeta.mixedSingleColor,
  HX1602: commonMeta.mixed540,
};

const traffic = {
  fork: { term: "Fork Connectors", aba: 977336, type: "parent-family SellerSprite traffic keyword + valid search rank", rank: 1, share: 0.29994, source: "B08811DFGZ, B08811WZ2Z, B09DXY4L34, B0FT1ZPH3Q" },
  HX1126: { term: "Male and Female Wire Connectors", aba: 892087, type: "target ASIN SellerSprite traffic keyword + own ad orders + valid search rank", rank: 3, share: 0.110967, source: "B08FT2JX32" },
  HX1591: { term: "Bullet Wire Connectors", aba: 1675771, type: "target ASIN SellerSprite Top30 keyword + valid search rank; traffic share currently 0", rank: 17, share: 0, source: "B0BMFLN9Z6" },
  mixedBlueYellow: { term: "Heat Shrink Butt Connectors", aba: 49894, type: "parent core SellerSprite traffic keyword + valid search rank", rank: 7, share: 0.040424, source: "B09KBF7T6R" },
  HX1602: { term: "Electrical Connectors", aba: 27658, type: "same-form own ASIN SellerSprite traffic keyword + valid search rank; target ASIN not directly verified", rank: 4, share: 0.049664, source: "B08JGFGQXL" },
};

function trafficFor(sku) {
  if (sku.startsWith("HX10") || sku.startsWith("HX21") || sku === "HX1259") return traffic.fork;
  if (["HX1369", "HX1462", "HX1460", "HX1461"].includes(sku)) return traffic.mixedBlueYellow;
  return traffic[sku];
}

function getSheetRows(sheetName) {
  const sheet = workbook.worksheets.getItem(sheetName);
  const rows = sheet.getUsedRange().values;
  return { sheet, rows, header: rows[0], index: Object.fromEntries(rows[0].map((name, i) => [name, i])) };
}

function setCell(sheet, rowIndex, colIndex, value) {
  sheet.getRangeByIndexes(rowIndex, colIndex, 1, 1).values = [[value ?? null]];
}

function updateMatchingRows(sheetName, predicate, updates) {
  const { sheet, rows, index } = getSheetRows(sheetName);
  let count = 0;
  rows.slice(1).forEach((row, offset) => {
    const rowIndex = offset + 1;
    if (!predicate(row, index)) return;
    const values = typeof updates === "function" ? updates(row, index) : updates;
    for (const [field, value] of Object.entries(values)) {
      if (!(field in index)) throw new Error(`Missing column ${field} in ${sheetName}`);
      setCell(sheet, rowIndex, index[field], value);
      row[index[field]] = value ?? null;
    }
    count += 1;
  });
  return count;
}

function appendRows(sheetName, objects) {
  const { sheet, rows, header } = getSheetRows(sheetName);
  const sourceRowIndex = rows.length - 1;
  objects.forEach((object, offset) => {
    const targetRowIndex = rows.length + offset;
    const sourceRange = sheet.getRangeByIndexes(sourceRowIndex, 0, 1, header.length);
    const targetRange = sheet.getRangeByIndexes(targetRowIndex, 0, 1, header.length);
    targetRange.copyFrom(sourceRange, "all");
    targetRange.values = [header.map((field) => object[field] ?? null)];
  });
}

const finalSheetData = getSheetRows("113个子ASIN最终文案");
const titleSnapshot = new Map();
for (const row of finalSheetData.rows.slice(1)) {
  const sku = String(row[finalSheetData.index.SKU] ?? "");
  if (sku in highlights) {
    titleSnapshot.set(sku, {
      title: row[finalSheetData.index.Title],
      bullets: [1, 2, 3, 4, 5].map((n) => row[finalSheetData.index[`Bullet ${n}`]]),
    });
  }
}

const finalCount = updateMatchingRows(
  "113个子ASIN最终文案",
  (row, index) => String(row[index.SKU] ?? "") in highlights,
  (row, index) => {
    const sku = String(row[index.SKU]);
    const text = highlights[sku];
    const meta = skuMeta[sku];
    const kw = trafficFor(sku);
    const updates = {
      "Item Highlights": text,
      "Highlights字符": text.length,
      "ASIN首位差异卖点": meta.first,
      "首位卖点类型": meta.firstType,
      "首位卖点证据状态": meta.firstStatus,
      "首位卖点差异依据": meta.firstBasis,
      "Highlights短语类别": meta.categories,
      "Highlights语言来源": meta.sources,
      "Highlights来源原文": meta.originals,
      "Highlights规范化": meta.normalized,
      "美国表达状态": meta.usStatus,
      "Highlights证据引用": meta.refs,
      "关键词尾段状态": "added_verified_or_disclosed_traffic_term",
      "Highlights前75字符": text.slice(0, 75),
      "移动端优先校验": text.length <= 125 ? "PASS" : "FAIL",
      "Highlights流量词": kw.term,
      "流量词ABA排名": kw.aba,
      "流量词证据类型": kw.type,
      "卖家精灵流量词排名": kw.rank,
      "卖家精灵流量占比": kw.share,
      "卖家精灵来源ASIN": kw.source,
    };
    if (["HX1126", "HX1591"].includes(sku)) updates["同形态竞品评论"] = 699;
    if (["HX1369", "HX1462", "HX1460", "HX1461"].includes(sku)) updates["同形态竞品评论"] = 1058;
    if (sku === "HX1602") {
      updates["父体共享评论"] = 204;
      updates["子体共享评论"] = 204;
    }
    if (sku === "HX1591") updates["规则警告"] = "Bullet Wire Connectors有有效搜索排名并进入目标ASIN卖家精灵Top30，但当前流量占比记录为0，需上线后观察。";
    if (sku === "HX1602") updates["规则警告"] = "Electrical Connectors借用同形态本品B08JGFGQXL的卖家精灵与广告成交证据，目标ASIN尚无直接流量数据。";
    return updates;
  },
);

const parentUpdates = [
  {
    parent: "B09N733YGP", category: "瓶装叉型热缩",
    values: {
      "Highlights逻辑": "先写叉型端子无需完全拆下螺丝即可增减导线的任务价值，再写Fuse Block and Amp Wiring，Brazed-Seam后置支撑压接结构，末尾放Fork Connectors流量词；前75字符优先，全文≤125。",
      "已选差异化事实": "Fork Opening for Screw Access；Brazed-Seam Crimp Barrels",
      "已选具体场景": "Fuse Block and Amp Wiring",
      "场景证据状态": "available_with_parent_and_category_VOC",
    },
  },
  {
    parent: "B09N733YGP", category: "盒装叉型热缩",
    values: {
      "Highlights逻辑": "先写叉口/线规选择任务，再写Printed Sleeve Markings与Separate Compartments，末尾放Fork Connectors；HX2112保留叉口+线规，HX1259固定#10后只强调线规选择。",
      "已选差异化事实": "Printed Sleeve Markings；Separate Compartments",
      "已选具体场景": "Fuse Blocks and Amps",
      "场景证据状态": "available_with_direct_parent_VOC",
    },
  },
  {
    parent: "B0C6PLQCPD", category: "盒装子弹头",
    values: {
      "Highlights逻辑": "先写Sturdy Bullet Contacts与Secure Male/Female Fit回应竞品金属薄软和插合失配，再写Motorcycle Lighting and Car Audio Wiring，末尾放Male and Female Wire Connectors。",
      "已选差异化事实": "Sturdy Bullet Contacts；Secure Male/Female Fit",
      "已选具体场景": "Motorcycle Lighting；Car Audio Wiring",
      "场景证据状态": "available_with_own_VOC_and_699_competitor_reviews",
    },
  },
  {
    parent: "B0C6PLQCPD", category: "盒装子弹头-蓝黄",
    values: {
      "Highlights逻辑": "先写Reinforced Case与Removable, Refillable Bins，再写Motorcycle Lighting and Car Audio的Quick Disconnect任务，末尾放Bullet Wire Connectors并披露其当前流量占比为0。",
      "已选差异化事实": "Reinforced Case；Removable, Refillable Bins",
      "已选具体场景": "Motorcycle Lighting；Car Audio Wiring",
      "场景证据状态": "transferred_from_parent_VOC_with_confirmed_case_facts",
    },
  },
  {
    parent: "B0D8BG67G8", category: "盒装混装热缩-蓝黄",
    values: {
      "Highlights逻辑": "先写Reinforced Case与Removable, Refillable Bins，再按子体BOM写Four或Six Connector Types，写Vehicle Harness Rewiring场景，末尾放Heat Shrink Butt Connectors。",
      "已选差异化事实": "Reinforced Case；Removable, Refillable Bins；Four/Six Connector Types",
      "已选具体场景": "Vehicle Harness Rewiring",
      "场景证据状态": "available_with_direct_parent_VOC_and_1058_competitor_reviews",
    },
  },
  {
    parent: "B0BZNK59P3", category: "盒装混装热缩",
    values: {
      "Highlights逻辑": "先写Bullet Connectors Included，再写Boat Power and Trailer Light Wiring，随后写Five Connection Styles in One Case，末尾放Electrical Connectors；明确使用204条同形态本品评论转移及1058条竞品评论。",
      "已选差异化事实": "Bullet Connectors Included；Five Connection Styles in One Case",
      "已选具体场景": "Boat Power；Trailer Light Wiring",
      "场景证据状态": "transferred_from_204_same_form_own_reviews_and_1058_competitor_reviews",
    },
  },
];

let parentCount = 0;
for (const item of parentUpdates) {
  parentCount += updateMatchingRows(
    "22个父体模板",
    (row, index) => row[index["父ASIN"]] === item.parent && row[index["品类"]] === item.category,
    item.values,
  );
}

const targetSkus = new Set(Object.keys(highlights));
updateMatchingRows(
  "Highlights三表融合审计",
  (row, index) => targetSkus.has(String(row[index.SKU] ?? "")),
  (row, index) => ({
    "是否入选": false,
    "判断依据": `${row[index["判断依据"]] ?? ""}；已由2026-07-27逐父体确认结构替代`,
    "最终Highlights": highlights[String(row[index.SKU])],
  }),
);

const finalRowsNow = getSheetRows("113个子ASIN最终文案");
const auditRows = [];
for (const row of finalRowsNow.rows.slice(1)) {
  const sku = String(row[finalRowsNow.index.SKU] ?? "");
  if (!targetSkus.has(sku)) continue;
  auditRows.push({
    "父ASIN": row[finalRowsNow.index["父ASIN"]],
    "ASIN": row[finalRowsNow.index["ASIN"]],
    "SKU": sku,
    "品名": row[finalRowsNow.index["品名"]],
    "品类": row[finalRowsNow.index["品类"]],
    "候选ID": "user_confirmed_highlights_bundle_20260727",
    "英文短语": highlights[sku],
    "候选得分": 999,
    "是否入选": true,
    "本品来源": "本品Listing/图片/A+/产品方确认事实 + VOC + SellerSprite/广告词交叉验证",
    "VOC分类": "差异卖点→具体场景→价值/利益→流量词",
    "VOC匹配": true,
    "竞品低覆盖差异准入": false,
    "差异证据强度": "user_confirmed_with_source_checks",
    "VOC匹配代码": "confirmed_parent_review",
    "竞品映射品类": row[finalRowsNow.index["品类"]],
    "竞品池": ["HX1126", "HX1591"].includes(sku) ? 699 : (["HX1369", "HX1462", "HX1460", "HX1461", "HX1602"].includes(sku) ? 1058 : 253),
    "竞品命中": null,
    "竞品覆盖率": null,
    "竞品示例": null,
    "差异证据状态": skuMeta[sku].firstStatus,
    "判断依据": "2026-07-27逐父体确认；标题和五点保持不变；评论库为星级分层样本，不将问题条数解释为真实发生率。",
    "最终Highlights": highlights[sku],
  });
}
appendRows("Highlights三表融合审计", auditRows);

const matrixSelections = [
  { parent: "B09N733YGP", category: "瓶装叉型热缩", ids: new Set(["brazed_seam"]) },
  { parent: "B09N733YGP", category: "盒装叉型热缩", ids: new Set(["size_marking", "separated_compartments"]) },
  { parent: "B0C6PLQCPD", category: "盒装子弹头", ids: new Set([]) },
  { parent: "B0C6PLQCPD", category: "盒装子弹头-蓝黄", ids: new Set(["removable_bins", "refillable_case"]) },
  { parent: "B0D8BG67G8", category: "盒装混装热缩-蓝黄", ids: new Set(["removable_bins", "refillable_case"]) },
  { parent: "B0BZNK59P3", category: "盒装混装热缩", ids: new Set([]) },
];
for (const item of matrixSelections) {
  updateMatchingRows(
    "Highlights差异化矩阵",
    (row, index) => row[index["父ASIN"]] === item.parent && row[index["品类"]] === item.category,
    (row, index) => ({
      "是否入选": item.ids.has(String(row[index["特性ID"]] ?? "")),
      "关键词尾段状态": "confirmed_at_child_asin_level_2026-07-27",
    }),
  );
}

appendRows("逐父体确认记录", [
  {
    "确认日期": "2026-07-27", "父ASIN": "B09N733YGP", "品类": "瓶装叉型热缩", "子ASIN数": 6,
    "最终Highlights": highlights.HX1079, "字符数": highlights.HX1079.length, "前75字符": highlights.HX1079.slice(0, 75),
    "证据边界": "叉型开口任务价值与Fuse Block/Amp场景来自父体及同类VOC；Brazed-Seam为已确认产品事实；Fork Connectors有父体SellerSprite与有效搜索排名。",
  },
  {
    "确认日期": "2026-07-27", "父ASIN": "B09N733YGP", "品类": "盒装叉型热缩", "子ASIN数": 2,
    "最终Highlights": `HX2112: ${highlights.HX2112} | HX1259: ${highlights.HX1259}`, "字符数": "124 / 110", "前75字符": `${highlights.HX2112.slice(0, 75)} | ${highlights.HX1259.slice(0, 75)}`,
    "证据边界": "两子体按真实组套差异拆分；Printed Sleeve Markings和Separate Compartments为本品事实，选择痛点来自直接VOC。",
  },
  {
    "确认日期": "2026-07-27", "父ASIN": "B0C6PLQCPD", "品类": "盒装子弹头", "子ASIN数": 1,
    "最终Highlights": highlights.HX1126, "字符数": highlights.HX1126.length, "前75字符": highlights.HX1126.slice(0, 75),
    "证据边界": "Sturdy/Secure不写绝对或比较承诺；结合本品事实、115条父体评论和699条竞品评论问题模式，评论样本不作为真实发生率。",
  },
  {
    "确认日期": "2026-07-27", "父ASIN": "B0C6PLQCPD", "品类": "盒装子弹头-蓝黄", "子ASIN数": 1,
    "最终Highlights": highlights.HX1591, "字符数": highlights.HX1591.length, "前75字符": highlights.HX1591.slice(0, 75),
    "证据边界": "箱体和可拆可补充料盒为本品事实；场景从父体VOC转移；Bullet Wire Connectors有有效搜索排名但当前SellerSprite流量占比为0，需观察。",
  },
  {
    "确认日期": "2026-07-27", "父ASIN": "B0D8BG67G8", "品类": "盒装混装热缩-蓝黄", "子ASIN数": 4,
    "最终Highlights": `HX1369: ${highlights.HX1369} | HX1462/HX1460/HX1461: ${highlights.HX1462}`, "字符数": "120 / 119", "前75字符": `${highlights.HX1369.slice(0, 75)} | ${highlights.HX1462.slice(0, 75)}`,
    "证据边界": "四类/六类连接方式按子体BOM区分；箱体结构为本品事实；场景来自直接VOC；竞品评论统一修正为1058条。",
  },
  {
    "确认日期": "2026-07-27", "父ASIN": "B0BZNK59P3", "品类": "盒装混装热缩", "子ASIN数": 1,
    "最终Highlights": highlights.HX1602, "字符数": highlights.HX1602.length, "前75字符": highlights.HX1602.slice(0, 75),
    "证据边界": "无目标父体直接评论；使用204条同形态本品评论和1058条竞品评论转移；Electrical Connectors借用同形态本品B08JGFGQXL流量证据。",
  },
]);

const verificationRows = getSheetRows("113个子ASIN最终文案");
const verified = [];
for (const row of verificationRows.rows.slice(1)) {
  const sku = String(row[verificationRows.index.SKU] ?? "");
  if (!targetSkus.has(sku)) continue;
  const before = titleSnapshot.get(sku);
  const afterBullets = [1, 2, 3, 4, 5].map((n) => row[verificationRows.index[`Bullet ${n}`]]);
  if (row[verificationRows.index.Title] !== before.title || JSON.stringify(afterBullets) !== JSON.stringify(before.bullets)) {
    throw new Error(`Title or bullets changed unexpectedly for ${sku}`);
  }
  const text = row[verificationRows.index["Item Highlights"]];
  if (text !== highlights[sku] || text.length > 125 || row[verificationRows.index["Highlights字符"]] !== text.length) {
    throw new Error(`Highlights verification failed for ${sku}`);
  }
  verified.push({ sku, chars: text.length, traffic: row[verificationRows.index["Highlights流量词"]] });
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

console.log(JSON.stringify({ outputPath, finalCount, parentCount, verified, formulaErrors: errors.ndjson }, null, 2));
