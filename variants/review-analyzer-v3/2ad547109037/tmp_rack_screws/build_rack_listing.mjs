import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const project = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const parentAsin = "B0G41ZRVTQ";
const outputDir = `${project}/output/机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260727`;
const outputPath = `${outputDir}/机柜螺丝_B0G41ZRVTQ_Listing文案优化.xlsx`;

const listingRaw = JSON.parse(await fs.readFile(`${project}/data/feishu_listing_raw.json`, "utf8"));
const alexaRaw = JSON.parse(await fs.readFile(`${project}/tmp_heat_shrink_decision_matrix/feishu_alexa_raw.json`, "utf8"));
const browserVoc = JSON.parse(await fs.readFile(`${project}/tmp_rack_screws/browser_voc.json`, "utf8"));

const alexaRows = alexaRaw.filter((row) => String(row["父ASIN"] ?? "").includes(parentAsin));
const childAsins = new Set(alexaRows.map((row) => String(row.ASIN ?? "")));
const listingRows = listingRaw.map((record) => record.fields ?? record).filter((row) => childAsins.has(String(row.ASIN ?? "")));
const alexaByAsin = new Map(alexaRows.map((row) => [String(row.ASIN ?? ""), row]));

function plain(value) {
  if (Array.isArray(value)) return value.map((item) => item?.text ?? item).join("; ");
  return String(value ?? "");
}

function noEndPunctuation(value) {
  return String(value).trim().replace(/[.!?;:]+$/g, "");
}

function parseVariant(row) {
  const productName = plain(row["品名"]);
  const category = plain(row["品类"]);
  const metric = productName.match(/M6-(16|20)mm-(30|60)pcs(黑色|银色)/);
  if (metric) {
    return {
      family: "M6套装",
      thread: "M6",
      length: `${metric[1]}mm`,
      quantity: Number(metric[2]),
      color: metric[3] === "银色" ? "Silver" : "Black",
      packaging: "Organizer Case",
      category,
    };
  }
  const imperial = productName.match(/(10-32|12-24)-(30|60)pcs(黑色|银色)?/);
  if (!imperial) throw new Error(`Unrecognized variant: ${productName}`);
  return {
    family: "英制螺丝",
    thread: imperial[1],
    length: "",
    quantity: Number(imperial[2]),
    color: imperial[3] === "银色" ? "Silver" : "Black",
    packaging: "Bottle",
    category,
  };
}

function buildCopy(row) {
  const variant = parseVariant(row);
  const currentTitle = plain(row["标题"]);
  let title;
  let highlight;
  let bullets;
  let description;
  let searchTerms;
  let boundary;
  let differentiator;

  if (variant.family === "M6套装") {
    title = `Screwish M6 x ${variant.length} Rack Screws Kit, Cage Nuts, ${variant.quantity} Sets, ${variant.color}`;
    highlight = variant.quantity === 60
      ? "For Square-Hole and Unthreaded Racks, Clean Threads, Panel-Protecting Washers, Divided Case and Cable Ties"
      : "For Square-Hole and Unthreaded Racks, Clean Threads for Smooth Installation, Panel-Protecting Nylon Washers, Divided Case";
    const finish = variant.color === "Silver" ? "nickel-plated carbon steel" : "black-plated carbon steel";
    bullets = [
      `COMPATIBILITY FIRST: Designed for square-hole and unthreaded rack rails; the included cage nuts create the matching M6 thread and allow slight adjustment during equipment alignment; choose 10-32 or 12-24 for matching pre-threaded rails`,
      `SMOOTH EQUIPMENT MOUNTING: Clean, burr-free screw threads and adjustable cage nuts help switches, patch panels, shelves and other rack gear line up and fasten with fewer interruptions`,
      `PROTECTS EQUIPMENT PANELS: Nylon washers sit beneath the Phillips truss heads to help reduce scratches and surface marks while carbon steel hardware supports secure rack mounting`,
      `SERVER, NETWORK AND A/V RACKS: Use with compatible M6 cage-nut rails when mounting switches, patch panels, servers, power equipment, amplifiers and rack effects; ${finish} helps resist corrosion`,
      variant.quantity === 60
        ? `60-SET ORGANIZER CASE: Includes 60 M6 x ${variant.length} screws, 60 cage nuts, 60 nylon washers and 30 self-locking cable ties in divided compartments for rack hardware and cable management`
        : `30-SET ORGANIZER CASE: Includes 30 M6 x ${variant.length} screws, 30 cage nuts and 30 nylon washers in divided compartments for quick access and fewer loose parts during rack work`,
    ];
    description = `Choose the M6 cage-nut variation for square-hole or unthreaded rack rails. Each set pairs an M6 x ${variant.length} Phillips truss-head screw with a cage nut and nylon washer, providing the internal thread, limited alignment play and panel protection needed when mounting switches, patch panels, servers, shelves and A/V equipment. Clean threads support smoother installation, while ${finish} helps resist corrosion. ${variant.quantity === 60 ? "The divided case includes 60 hardware sets plus 30 self-locking cable ties." : "The divided case keeps 30 hardware sets separated and ready for rack work."}`;
    searchTerms = "network cabinet hardware square hole rack mounting patch panel screws audio rack hardware equipment enclosure fasteners";
    boundary = "Only for M6 cage-nut applications on compatible square-hole or unthreaded rails; do not imply compatibility with 10-32 or 12-24 pre-threaded rails";
    differentiator = "Divided organizer case is a verified product fact and had lower title-level coverage in the observed leading competitors; cable ties apply only to 60-set variants";
  } else {
    title = `Screwish ${variant.thread} Rack Screws with Nylon Washers, ${variant.quantity} Pack, Black`;
    highlight = "For Matching Pre-Threaded Rack Rails, No Cage Nuts Needed, Self-Guiding Pilot Points, Panel-Protecting Nylon Washers";
    const otherThread = variant.thread === "10-32" ? "12-24" : "10-32";
    bullets = [
      `MATCH THE THREADED RAIL: Designed for standard ${variant.thread} pre-threaded round-hole rack rails; no cage nuts are required, and these screws should not be substituted for M6 or ${otherThread} threads`,
      `EASIER STARTS AND CLEAN THREADING: Self-guiding pilot points help align each screw at the rail, while precision threads support smoother installation and help reduce cross-threading risk`,
      `SECURE, PANEL-FRIENDLY MOUNTING: Phillips truss heads provide a broad bearing surface, and the included nylon washers help reduce scratches and marks on equipment panels`,
      `FOR IT AND A/V RACK SERVICE: Keep replacement hardware ready for mounting switches, shelves, wireless gear, patch panels and audio equipment in compatible ${variant.thread} threaded racks`,
      `${variant.quantity}-PACK BLACK ZINC HARDWARE: Includes ${variant.quantity} carbon steel rack screws with nylon washers; black zinc chromate plating helps resist corrosion and wear during cabinet service`,
    ];
    description = `Choose this ${variant.thread} variation only for matching pre-threaded round-hole rack rails. The self-guiding pilot point supports alignment without cage nuts, while clean threads help each screw start and tighten smoothly. Phillips truss heads and nylon washers help secure switches, shelves, patch panels, wireless gear and A/V equipment while reducing marks on the equipment face. The pack includes ${variant.quantity} black zinc-plated carbon steel rack screws with nylon washers.`;
    searchTerms = "threaded rack rail screws network cabinet hardware switch mounting audio rack replacement fasteners rack shelf screws";
    boundary = `Only for matching ${variant.thread} pre-threaded rails; no cage nuts included or required; do not claim universal rack compatibility`;
    differentiator = "Self-guiding pilot point is verified in the current Listing and directly addresses review concerns about starting, binding and cross-threading";
  }

  bullets = bullets.map(noEndPunctuation);
  if (title.length > 75) throw new Error(`Title too long (${title.length}): ${title}`);
  if (highlight.length > 125) throw new Error(`Highlight too long (${highlight.length}): ${highlight}`);
  if (!bullets.every((bullet) => bullet.length >= 10 && bullet.length <= 255 && !/[.!?;:]$/.test(bullet))) {
    throw new Error(`Bullet validation failed for ${row.ASIN}`);
  }
  return { variant, currentTitle, title, highlight, bullets, description, searchTerms, boundary, differentiator };
}

const finalRows = listingRows.map((row) => ({ row, copy: buildCopy(row) })).sort((a, b) => {
  const fa = a.copy.variant.family === "M6套装" ? 0 : 1;
  const fb = b.copy.variant.family === "M6套装" ? 0 : 1;
  return fa - fb || a.copy.variant.thread.localeCompare(b.copy.variant.thread) || a.copy.variant.length.localeCompare(b.copy.variant.length) || a.copy.variant.quantity - b.copy.variant.quantity || a.copy.variant.color.localeCompare(b.copy.variant.color);
});

function styleTitle(sheet, range, text, subtitle) {
  sheet.showGridLines = false;
  sheet.getRange(range).merge();
  sheet.getRange(range).values = [[text]];
  sheet.getRange(range).format = { fill: "#17324D", font: { bold: true, color: "#FFFFFF", size: 16 }, verticalAlignment: "center" };
  const [start] = range.split(":");
  const row = Number(start.match(/\d+/)[0]);
  const endCol = range.split(":")[1].match(/[A-Z]+/)[0];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).merge();
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).values = [[subtitle]];
  sheet.getRange(`A${row + 1}:${endCol}${row + 1}`).format = { fill: "#E8F0F4", font: { color: "#334E5C", italic: true }, wrapText: true, verticalAlignment: "center" };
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

const workbook = Workbook.create();

const logic = workbook.worksheets.add("父体优化逻辑");
styleTitle(logic, "A1:F1", `B0G41ZRVTQ 机柜螺丝 Listing 优化逻辑`, "证据来源：飞书当前Listing与Alexa问题、本品父体页面8条可见美国评论、主要竞品B09CDT8RP9的Listing与8条可见评论、Amazon搜索结果；评论不是完整评论库，不用于推断真实发生率");
const logicRows = [
  ["层级", "M6 cage-nut套装", "10-32/12-24螺丝", "买家决策原因", "表达边界", "证据状态"],
  ["L1 决策优先", "先确认方孔/无螺纹导轨", "先确认预攻丝螺纹完全匹配", "Q&A持续询问兼容性；评论反复强调fit、thread smoothly、know the size before ordering", "不得写universal或all rack types", "本品评论+Q&A+Listing"],
  ["L2 产品回应", "cage nuts提供M6内螺纹与微调；干净螺纹", "self-guiding pilot point；precision threads", "买家任务是对孔、起牙、拧入且不cross-thread", "不写绝对不滑牙/不剥牙", "本品Listing+评论；竞品评论交叉"],
  ["L3 结果与保护", "尼龙垫圈保护面板；分隔盒减少散件", "尼龙垫圈保护面板；随身补充装", "评论明确提到protect equipment、organized、tool-bag和loose hardware", "不承诺垫圈消除所有划痕", "本品评论+产品事实"],
  ["L4 差异加权", "分隔收纳盒；60套增加30条扎带", "pilot point与不需cage nuts", "搜索结果中主要竞品多卖散装五金，本品盒装结构在标题层覆盖较少", "差异仅按观察到的竞品样本表述，不称唯一", "竞品搜索样本+本品Listing"],
  ["流量词", "Title保留Rack Screws Kit、Cage Nuts、M6", "Title保留Rack Screws、10-32/12-24", "卖家精灵/ABA文件未覆盖该父体", "Highlights不伪造ABA流量词；Search Terms仅为语义草案", "待补SellerSprite/ABA"],
];
logic.getRange(`A4:F${logicRows.length + 3}`).values = logicRows;
styleHeader(logic.getRange("A4:F4"));
styleBody(logic.getRange(`A5:F${logicRows.length + 3}`));
[18, 42, 42, 58, 48, 28].forEach((width, index) => logic.getRangeByIndexes(3, index, logicRows.length, 1).format.columnWidth = width);
logic.getRange(`A5:F${logicRows.length + 3}`).format.rowHeight = 72;
logic.freezePanes.freezeRows(4);

const copySheet = workbook.worksheets.add("12个子ASIN最终文案");
styleTitle(copySheet, "A1:AD1", "B0G41ZRVTQ 12个子ASIN最终Listing文案", "Title ≤75；Highlights ≤125且前75字符优先回答兼容/安装风险；五点固定5条，每条10-255字符；M6与10-32/12-24兼容边界严格分开");
const copyHeaders = ["父ASIN", "ASIN", "品名", "品类", "评分", "评论数", "变体结构", "当前Title", "新Title", "Title字符", "Item Highlights", "Highlights字符", "Highlights前75字符", "Bullet 1", "B1字符", "Bullet 2", "B2字符", "Bullet 3", "B3字符", "Bullet 4", "B4字符", "Bullet 5", "B5字符", "Product Description", "Description字符", "Backend Search Terms语义草案", "关键词状态", "兼容性边界", "差异卖点依据", "发布状态"];
copySheet.getRangeByIndexes(3, 0, 1, copyHeaders.length).values = [copyHeaders];
const copyValues = finalRows.map(({ row, copy }) => [
  parentAsin,
  row.ASIN,
  plain(row["品名"]),
  plain(row["品类"]),
  row["评分"] ?? "",
  Number(row["评论数"] ?? 0),
  `${copy.variant.family} | ${copy.variant.thread}${copy.variant.length ? ` x ${copy.variant.length}` : ""} | ${copy.variant.quantity} | ${copy.variant.color}`,
  copy.currentTitle,
  copy.title,
  null,
  copy.highlight,
  null,
  copy.highlight.slice(0, 75),
  copy.bullets[0], null,
  copy.bullets[1], null,
  copy.bullets[2], null,
  copy.bullets[3], null,
  copy.bullets[4], null,
  copy.description, null,
  copy.searchTerms,
  "semantic_draft_only：该父体未在现有SellerSprite/ABA文件中命中",
  copy.boundary,
  copy.differentiator,
  "ready_candidate；发布前仅需补关键词数据复核Search Terms",
]);
copySheet.getRangeByIndexes(4, 0, copyValues.length, copyHeaders.length).values = copyValues;
for (let row = 5; row < 5 + copyValues.length; row += 1) {
  copySheet.getRange(`J${row}`).formulas = [[`=LEN(I${row})`]];
  copySheet.getRange(`L${row}`).formulas = [[`=LEN(K${row})`]];
  copySheet.getRange(`O${row}`).formulas = [[`=LEN(N${row})`]];
  copySheet.getRange(`Q${row}`).formulas = [[`=LEN(P${row})`]];
  copySheet.getRange(`S${row}`).formulas = [[`=LEN(R${row})`]];
  copySheet.getRange(`U${row}`).formulas = [[`=LEN(T${row})`]];
  copySheet.getRange(`W${row}`).formulas = [[`=LEN(V${row})`]];
  copySheet.getRange(`Y${row}`).formulas = [[`=LEN(X${row})`]];
}
styleHeader(copySheet.getRange("A4:AD4"));
styleBody(copySheet.getRange(`A5:AD${4 + copyValues.length}`));
const copyWidths = [14, 15, 32, 18, 10, 10, 25, 60, 55, 10, 55, 12, 42, 78, 10, 78, 10, 72, 10, 76, 10, 78, 10, 90, 12, 64, 34, 68, 72, 34];
copyWidths.forEach((width, index) => copySheet.getRangeByIndexes(3, index, copyValues.length + 1, 1).format.columnWidth = width);
copySheet.getRange(`A5:AD${4 + copyValues.length}`).format.rowHeight = 128;
copySheet.freezePanes.freezeRows(4);
copySheet.freezePanes.freezeColumns(3);

const evidenceSheet = workbook.worksheets.add("VOC与竞品证据");
styleTitle(evidenceSheet, "A1:J1", "VOC与竞品证据账本", "本品页面可见评论8条、主要竞品页面可见评论8条。只用于识别行为、任务、失败模式与买家语言，不把星级样本解释为真实发生率");
const evidenceHeaders = ["来源层", "ASIN", "Review ID", "星级", "变体", "评论标题", "评论正文", "行为/任务", "决策信号", "来源URL"];
evidenceSheet.getRange("A4:J4").values = [evidenceHeaders];

function parseOwnReview(text, meta) {
  const lines = String(text).split("\n").map((line) => line.trim()).filter(Boolean);
  const ratingIndex = lines.findIndex((line) => line.includes("最高 5 星"));
  const dateIndex = lines.findIndex((line) => line.includes("发布评论"));
  const variationIndex = lines.findIndex((line) => line.startsWith("尺寸:"));
  const start = Math.max(variationIndex + 1, dateIndex + 1);
  const bodyLines = lines.slice(start).filter((line) => !/已确认购买|Vine|试用免费商品|有用|举报|将评论翻译|显示更多|显示更少|CONS:|PROS:/.test(line));
  return {
    id: meta?.id ?? "",
    rating: meta?.rating ?? lines[ratingIndex] ?? "",
    variation: meta?.variation ?? lines[variationIndex] ?? "",
    title: ratingIndex >= 0 ? lines[ratingIndex + 1] ?? "" : "",
    body: bodyLines.join(" ").slice(0, 2200),
  };
}

function classifyReview(text) {
  const lower = text.toLowerCase();
  if (lower.includes("dirty") || lower.includes("instructions") || lower.includes("torque")) return ["安装前处理/缺少指导", "到货清洁度与扭矩提示影响安装信心"];
  if (lower.includes("thread") || lower.includes("fit") || lower.includes("cross")) return ["对孔、起牙、拧入并固定设备", "兼容尺寸与顺畅螺纹是首要决策信息"];
  if (lower.includes("washer") || lower.includes("scratch") || lower.includes("finish")) return ["固定设备且保护面板", "尼龙垫圈与表面保护影响购买"];
  if (lower.includes("organ") || lower.includes("storage") || lower.includes("tool-bag") || lower.includes("loose")) return ["现场携带与快速取用五金", "分隔收纳和补充装价值明确"];
  return ["安装或补充机柜五金", "产品按预期完成固定任务"];
}

const ownEvidenceRows = browserVoc.ownReviewTexts.map((text, index) => {
  const parsed = parseOwnReview(text, browserVoc.ownReviewMeta?.[index]);
  const [task, signal] = classifyReview(parsed.body);
  return ["本品父体页面", parentAsin, parsed.id, parsed.rating, parsed.variation, parsed.title, parsed.body, task, signal, `https://www.amazon.com/dp/B0G41QWH5K#customerReviews`];
});
const competitorRows = browserVoc.primaryCompetitor.reviews.map((review) => {
  const lines = String(review.text).split("\n").map((line) => line.trim()).filter(Boolean);
  const ratingIndex = lines.findIndex((line) => line.includes("最高 5 星"));
  const dateIndex = lines.findIndex((line) => line.includes("发布评论"));
  const variationIndex = lines.findIndex((line) => line.startsWith("尺寸:"));
  const body = lines.slice(Math.max(variationIndex + 1, dateIndex + 1)).filter((line) => !/已确认购买|有用|举报|将评论翻译/.test(line)).join(" ").slice(0, 2200);
  const [task, signal] = classifyReview(body);
  return ["主要竞品页面", "B09CDT8RP9", review.id, review.rating, review.variation, ratingIndex >= 0 ? lines[ratingIndex + 1] ?? "" : "", body, task, signal, "https://www.amazon.com/dp/B09CDT8RP9#customerReviews"];
});
const evidenceRows = [...ownEvidenceRows, ...competitorRows];
evidenceSheet.getRangeByIndexes(4, 0, evidenceRows.length, evidenceHeaders.length).values = evidenceRows;
styleHeader(evidenceSheet.getRange("A4:J4"));
styleBody(evidenceSheet.getRange(`A5:J${4 + evidenceRows.length}`));
[18, 16, 20, 14, 26, 34, 90, 42, 52, 52].forEach((width, index) => evidenceSheet.getRangeByIndexes(3, index, evidenceRows.length + 1, 1).format.columnWidth = width);
evidenceSheet.getRange(`A5:J${4 + evidenceRows.length}`).format.rowHeight = 110;
evidenceSheet.freezePanes.freezeRows(4);

const qaSheet = workbook.worksheets.add("Q&A与决策矩阵");
styleTitle(qaSheet, "A1:H1", "Q&A与买家决策矩阵", "Alexa问题用于识别购买前犹豫点。问题频次仅表示12个子体页面的覆盖，不是消费者真实提问率");
const qaHeaders = ["父ASIN", "ASIN", "品类", "问题序号", "原始问题", "决策主题", "Listing回应位置", "边界/动作"];
qaSheet.getRange("A4:H4").values = [qaHeaders];
function qaTheme(question) {
  const q = String(question).toLowerCase();
  if (/compatible|fit|threaded|square-hole|rack types|cage nuts|19mm/.test(q)) return ["兼容性与孔型/螺纹", "Highlights + Bullet 1", "明确M6 cage-nut与10-32/12-24 pre-threaded两条路线"];
  if (/washer|damage|panel/.test(q)) return ["面板保护", "Highlights + Bullet 3", "使用help reduce，不做绝对防刮承诺"];
  if (/box|case|organized|storage/.test(q)) return ["收纳与现场取用", "Highlights + Bullet 5", "仅M6盒装子体可写分隔盒"];
  if (/how many|pieces|pack/.test(q)) return ["准确数量", "Title + Bullet 5", "30/60按子体替换；M6用sets，英制为screws"];
  if (/material|corrosion|burr|cross-thread|torque/.test(q)) return ["材质、螺纹与安装风险", "Bullet 2/4", "不新增扭矩参数；腐蚀表达使用helps resist"];
  if (/cable ties|reusable/.test(q)) return ["附加配件", "Bullet 5", "扎带仅60套M6；不宣称可重复使用"];
  return ["购买前事实确认", "Bullet 5", "按子体事实回答"];
}
const qaRows = [];
for (const row of alexaRows) {
  for (let number = 1; number <= 5; number += 1) {
    const question = row[`问题${number}`];
    if (!question) continue;
    const [theme, placement, action] = qaTheme(question);
    qaRows.push([parentAsin, row.ASIN, plain(row["品类"]), number, question, theme, placement, action]);
  }
}
qaSheet.getRangeByIndexes(4, 0, qaRows.length, qaHeaders.length).values = qaRows;
styleHeader(qaSheet.getRange("A4:H4"));
styleBody(qaSheet.getRange(`A5:H${4 + qaRows.length}`));
[15, 15, 20, 12, 52, 28, 26, 64].forEach((width, index) => qaSheet.getRangeByIndexes(3, index, qaRows.length + 1, 1).format.columnWidth = width);
qaSheet.getRange(`A5:H${4 + qaRows.length}`).format.rowHeight = 56;
qaSheet.freezePanes.freezeRows(4);

const boundarySheet = workbook.worksheets.add("Claim与关键词边界");
styleTitle(boundarySheet, "A1:G1", "Claim、差异与关键词边界", "用于发布前审核：产品事实可以写；VOC决定排序和利益表达；竞品样本决定是否能称差异；没有ABA/SellerSprite数据时不把普通短语标记为流量词");
const boundaryRows = [
  ["信息", "M6套装", "10-32/12-24", "准入", "Claims写法", "禁止写法", "依据"],
  ["适用导轨", "方孔或无螺纹导轨，使用cage nuts", "匹配螺纹的预攻丝圆孔导轨", "必须写且排第一", "For Square-Hole and Unthreaded Racks / For Matching Pre-Threaded Rack Rails", "Universal Fit / Works with All Rack Types", "Listing+Q&A+评论"],
  ["安装回应", "干净无毛刺螺纹；cage nut微调", "Self-Guiding Pilot Point；precision threads", "必须写", "Clean Threads for Smooth Installation / Self-Guiding Pilot Points", "Never Cross-Threads / Guaranteed Easy Install", "Listing+评论"],
  ["面板保护", "尼龙垫圈", "尼龙垫圈", "高价值共性", "Help reduce scratches and surface marks", "Scratch-Proof", "Listing+本品/竞品评论"],
  ["收纳", "分隔盒；60套有30条扎带", "瓶装，无cage nuts", "仅对应子体", "Divided Organizer Case / 30 Self-Locking Cable Ties", "Reusable Cable Ties / Organizer Case for bottle variants", "Listing+评论"],
  ["耐腐蚀", "黑色plating或银色nickel plating", "Black zinc chromate plating", "Bullets后部", "Helps resist corrosion and wear", "Rust-Free / Corrosion-Proof", "当前Listing事实"],
  ["到货清洁度", "一条评论称金属件偏脏", "无直接本品负向样本", "不进入正向文案", "建议产品端增加出货清洁检查", "Clean-Room Ready", "本品评论R1WTOFYMT4O0Z3"],
  ["扭矩/说明", "评论称无说明且需自行判断扭矩", "Q&A也询问最大扭矩", "不新增未证实参数", "建议图片/A+增加孔型选择与基础安装步骤", "Specific Torque Claim", "评论+Q&A"],
  ["流量词", "现有文件无SellerSprite/ABA命中", "现有文件无SellerSprite/ABA命中", "Title使用准确品类词；Highlights不补流量词", "Search Terms列仅semantic_draft_only", "把普通Amazon标题词称为ABA流量词", "关键词文件检索结果"],
];
boundarySheet.getRange(`A4:G${boundaryRows.length + 3}`).values = boundaryRows;
styleHeader(boundarySheet.getRange("A4:G4"));
styleBody(boundarySheet.getRange(`A5:G${boundaryRows.length + 3}`));
[22, 38, 38, 24, 52, 48, 34].forEach((width, index) => boundarySheet.getRangeByIndexes(3, index, boundaryRows.length, 1).format.columnWidth = width);
boundarySheet.getRange(`A5:G${boundaryRows.length + 3}`).format.rowHeight = 66;
boundarySheet.freezePanes.freezeRows(4);

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(JSON.stringify({ outputPath, parentAsin, asinCount: finalRows.length, ownReviews: ownEvidenceRows.length, competitorReviews: competitorRows.length, qaCount: qaRows.length }, null, 2));
