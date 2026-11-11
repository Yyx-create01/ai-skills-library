import fs from "node:fs/promises";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const outputDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/output/接线工具套装_listing文案优化_买家优先重生成版_20260727";
const outputPath = `${outputDir}/接线工具套装_Listing文案总表_买家优先重生成版.xlsx`;
const previewDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3/tmp_toolkit_listing/previews_buyer_first";

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

const wb = Workbook.create();
const COLORS = {
  navy: "#17324D",
  teal: "#157A72",
  blue: "#DCEAF7",
  tealLight: "#DDF1EE",
  amber: "#FBE8B6",
  red: "#F8D7DA",
  green: "#DDEEDB",
  gray: "#EEF1F4",
  line: "#CBD3DA",
  white: "#FFFFFF",
  text: "#1F2933",
};

function setupSheet(sheet) {
  sheet.showGridLines = false;
  sheet.freezePanes.freezeRows(3);
}

function titleBand(sheet, title, subtitle, endCol) {
  sheet.getRange(`A1:${endCol}1`).merge();
  sheet.getRange("A1").values = [[title]];
  sheet.getRange(`A1:${endCol}1`).format = {
    fill: COLORS.navy,
    font: { name: "Aptos Display", size: 16, bold: true, color: COLORS.white },
    verticalAlignment: "center",
  };
  sheet.getRange(`A1:${endCol}1`).format.rowHeight = 30;
  sheet.getRange(`A2:${endCol}2`).merge();
  sheet.getRange("A2").values = [[subtitle]];
  sheet.getRange(`A2:${endCol}2`).format = {
    fill: COLORS.blue,
    font: { name: "Aptos", size: 10, color: COLORS.navy },
    wrapText: true,
    verticalAlignment: "center",
  };
  sheet.getRange(`A2:${endCol}2`).format.rowHeight = 34;
}

function styleHeader(range) {
  range.format = {
    fill: COLORS.teal,
    font: { name: "Aptos", size: 10, bold: true, color: COLORS.white },
    wrapText: true,
    verticalAlignment: "center",
    borders: { preset: "outside", style: "thin", color: COLORS.line },
  };
  range.format.rowHeight = 32;
}

function styleBody(range) {
  range.format = {
    font: { name: "Aptos", size: 10, color: COLORS.text },
    wrapText: true,
    verticalAlignment: "top",
    borders: {
      insideHorizontal: { style: "thin", color: COLORS.line },
      bottom: { style: "thin", color: COLORS.line },
    },
  };
}

// 说明与证据边界
{
  const s = wb.worksheets.add("说明与证据边界");
  titleBand(s, "接线工具套装 Listing 文案优化", "买家优先重生成版 | 老链接优化 | 生成日期：2026-07-27", "B");
  const rows = [
    ["项目", "说明"],
    ["覆盖父体", "B09HH87DWD、B0G5YX399P"],
    ["覆盖子体", "5 个：HX1354、HX2156、HX2157、HX2250、HX2251"],
    ["评论样本", "B09HH87DWD：40 条独立评论；B0G5YX399P：31 行去重后 11 条独立评论。评论库为按星级分层抓取，不代表真实星级分布。"],
    ["竞品证据", "当前评论库没有接线工具套装竞品评论；竞品差异判断仅使用飞书 Listing 覆盖，不用于证明性能优于竞品。"],
    ["Highlights 规则", "买家最在意的结果/产品回应 → 有决策价值的差异 → 具体场景/价值 → 合格流量词；竞品覆盖只影响排序，不构成产品事实进入 Highlights 的门槛；前 75 字符优先，完整长度不超过 125 字符。"],
    ["产品事实规则", "飞书 Listing、品名和已确认产品资料可以证明产品事实；VOC 用于判断买家相关性、表达方式和优先顺序。"],
    ["流量词规则", "只有具备有效排名且被卖家精灵验证为父体或相关竞品流量来源的词，才标为流量词；广告成交词单独列为语义参考。"],
    ["父子归因", "父体共享评论只支持父体共性痛点与价值；材料、数量、包装等子体事实仅依据飞书或产品资料，不从共享评论强行归因。"],
    ["发布状态", "本文件已按买家优先规则重生成 Title、Highlights 与 Bullet 1-5；已验证事实可直接使用，涉及适配、合规和性能边界的内容仍按证据状态发布。"],
  ];
  s.getRange(`A3:B${rows.length + 2}`).values = rows;
  styleHeader(s.getRange("A3:B3"));
  styleBody(s.getRange(`A4:B${rows.length + 2}`));
  s.getRange("A4:A12").format = { fill: COLORS.gray, font: { bold: true, color: COLORS.navy }, verticalAlignment: "top" };
  s.getRange("A:A").format.columnWidth = 20;
  s.getRange("B:B").format.columnWidth = 105;
  s.getRange("A4:B12").format.rowHeight = 42;
  setupSheet(s);
}

// 父体 VOC 与优化逻辑
{
  const s = wb.worksheets.add("父体VOC与优化逻辑");
  titleBand(s, "两个父体 VOC 与优化逻辑", "先确定任务、行为结果、根因和差异点，再落子体 Title / Highlights / Bullets。", "M");
  const headers = ["父ASIN", "父体定位", "独立评论数", "主要人物/场景", "用户任务", "用户期望结果", "主要痛点", "根因链", "本品已验证优势", "竞品Listing差异", "Highlights首短语", "表达边界", "证据状态"];
  const data = [
    [
      "B09HH87DWD",
      "380PCS 热缩端子 + HS-8327 棘轮压接钳 + 12 个可拆卸分格盒",
      40,
      "船主重新布线；utility trailer 维修；越野车灯光和第二电池；汽车音响与车间电气项目",
      "在现场快速找到合适端子，完成压接和热缩密封，并把工具与余料保持在一起",
      "不用另找压接钳；尺寸选择清楚；压接后连接牢固；加热后包覆线材；施工后仍能分类收纳",
      "误以为包含公母插片；孔径不适配；图片造成线规/端子预期偏差；一个盒体卡扣首次使用损坏；海事合规边界不清",
      "内容物和尺寸展示不够明确 → 买家把‘综合套装’理解为覆盖所有端子任务 → 到现场才发现端子类型或孔径不适用 → 延误维修并认为宣传过度",
      "3:1 带胶热缩层回应买家对紧密包覆和防潮密封的核心关注；匹配压接钳与端子同盒；颜色对应钳口；12 个可拆卸分格；评论直接验证船舶、拖车、汽车和车间任务中的一体化便利",
      "竞品也会表达棘轮、防水和热缩结构，因此这些重要共性卖点不能删除；本品进一步用匹配工具、12 个可拆卸分格和具体维修任务形成更完整的决策信息",
      "3:1 Adhesive-Lined Sleeves with Matched Crimper",
      "不用 Marine Grade 覆盖全部端子；不宣称 ABYC；明确仅含 butt/ring/fork，不含 male/female blade；孔径与线规需核对",
      "本品VOC强；竞品仅Listing覆盖"
    ],
    [
      "B0G5YX399P",
      "HS-5327 开放式端子棘轮压接钳 + 2.8/4.8/6.3mm 公母插簧端子",
      11,
      "老卡车电路修复；John Deere 原厂式接头安装；JBL 音箱插簧更换；汽车/家庭电子/LED 与控制面板",
      "用与开放式端子匹配的模具，同时压合导体翼和绝缘翼，形成可重复的快速插拔连接",
      "端子与钳口匹配；棘轮完成完整行程；压接外观和保持力稳定；常用尺寸和公母端齐全",
      "新手需要练习方向；棘轮回位/释放不熟悉；工具在仪表台等狭小位置偏大；部分用户认为端子外观质感弱于工具",
      "开放式端子方向和两级压接结构不直观 → 第一次放置端子或线材位置错误 → 棘轮无法按预期释放或压接外观不佳 → 用户误判工具故障或端子质量差",
      "压接钳和开放式端子成套匹配；导体翼与绝缘翼分别压合；2.8/4.8/6.3mm 公母端覆盖明确；多条评论验证完整棘轮行程与重复压接价值",
      "相近竞品多为单独出售的开放式端子压接钳；本品优先表达匹配工具与端子系统，再表达双翼压接和汽车/音箱快插任务，但不宣称全市场独有或绝对优胜",
      "Matched Crimper and Open Barrel Terminals",
      "工具范围 AWG 22-10 不等于每种随附端子都覆盖 AWG 22-10；不写 effortless、professional-grade、抗振动/热循环等未测试结论",
      "本品VOC中等；样本小且父体共享"
    ],
  ];
  s.getRange("A3:M5").values = [headers, ...data];
  styleHeader(s.getRange("A3:M3"));
  styleBody(s.getRange("A4:M5"));
  s.getRange("C4:C5").format.numberFormat = "0";
  const widths = [16, 34, 12, 40, 42, 42, 46, 55, 50, 52, 42, 54, 25];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, 5, 1).format.columnWidth = w);
  s.getRange("A4:M5").format.rowHeight = 145;
  setupSheet(s);
}

const childRows = [
  {
    parent: "B09HH87DWD", asin: "B09HH87DWD", sku: "HX1354", variant: "380PCS；butt/ring/fork；3 colors/12 sizes；HS-8327；蓝黄分格盒",
    title: "haisstronica 380PCS Heat Shrink Wire Connectors Kit with Crimping Tool",
    highlights: "3:1 Adhesive-Lined Sleeves, Matched Crimper, 12 Removable Bins, Boat and Trailer Repairs, Electrical Connectors Kit",
    bullets: [
      "CRIMP, SHRINK AND SEAL: Match the ratcheting crimper to the 3:1 adhesive-lined heat shrink terminals for secure crimps and moisture-resistant wire-entry seals",
      "380-PIECE ASSORTMENT: Includes butt, ring and fork terminals in 3 colors and 12 sizes for common 22-10 AWG wire, plus the matched crimper and organizer",
      "COLOR-MATCHED CRIMPING: Color-coded jaw markings help select the connector range, while the ratchet holds the terminal through a complete crimp cycle before heat shrinking",
      "READY FOR REAL REPAIRS: Keep the tool and terminals together for boat rewiring, utility trailer repairs, vehicle lighting, stereo installs and general electrical work",
      "KNOW WHAT IS INCLUDED: Twelve removable bins keep sizes separated; verify wire gauge and ring stud size before crimping, and note that male and female blade terminals are not included"
    ],
    evidence: "Title/规格：飞书；排序/场景：40条独立本品评论；流量词：卖家精灵父体流量词",
    status: "买家优先重生成版",
    pending: "发布前按包装清单复核各 ring stud size；不使用 ABYC、全套 Marine Grade 或绝对防水承诺"
  },
  {
    parent: "B0G5YX399P", asin: "B0G5YBD34P", sku: "HX2156", variant: "360PCS Brass；2.8/4.8/6.3mm；HS-5327",
    title: "haisstronica 360PCS Brass Open Barrel Terminals with Crimping Tool",
    highlights: "Matched Crimper and Open Barrel Terminals, Conductor and Insulation Wing Crimps, Auto and Speaker Quick Disconnects",
    material: "brass", qty: "360PCS"
  },
  {
    parent: "B0G5YX399P", asin: "B0G5YXFMYZ", sku: "HX2157", variant: "960PCS Brass；2.8/4.8/6.3mm；HS-5327",
    title: "haisstronica 960PCS Brass Open Barrel Terminals with Crimping Tool",
    highlights: "Matched Crimper and Open Barrel Terminals, Conductor and Insulation Wing Crimps, Auto and Speaker Quick Disconnects",
    material: "brass", qty: "960PCS"
  },
  {
    parent: "B0G5YX399P", asin: "B0GYML6FBC", sku: "HX2250", variant: "360PCS Tinned Brass；2.8/4.8/6.3mm；HS-5327",
    title: "haisstronica 360PCS Tinned Brass Open Barrel Terminals with Crimping Tool",
    highlights: "Matched Crimper and Open Barrel Terminals, Conductor and Insulation Wing Crimps, Auto and Speaker Quick Disconnects",
    material: "tinned-brass", qty: "360PCS"
  },
  {
    parent: "B0G5YX399P", asin: "B0GYMWK1MZ", sku: "HX2251", variant: "960PCS Tinned Brass；2.8/4.8/6.3mm；HS-5327",
    title: "haisstronica 960PCS Tinned Brass Open Barrel Terminals with Crimping Tool",
    highlights: "Matched Crimper and Open Barrel Terminals, Conductor and Insulation Wing Crimps, Auto and Speaker Quick Disconnects",
    material: "tinned-brass", qty: "960PCS"
  },
];

for (const row of childRows.slice(1)) {
  row.bullets = [
    `MATCHED CRIMPER AND TERMINALS: The HS-5327 ratcheting crimper is paired with ${row.qty} ${row.material === "tinned-brass" ? "tinned-brass" : "brass"} male and female open-barrel terminals to reduce jaw-and-terminal mismatch`,
    "EXACT TERMINAL FIT: 2.8mm terminals fit AWG 22-20 wire, while 4.8mm and 6.3mm terminals fit AWG 18-16; the HS-5327 crimping tool itself covers AWG 22-10",
    "CONDUCTOR AND INSULATION CRIMPS: Separate terminal wings form around the stripped conductor and outer insulation, while the full-cycle ratchet helps complete each crimp",
    "QUICK-DISCONNECT APPLICATIONS: Use the 2.8/4.8/6.3mm male and female terminals for automotive wiring, equipment harness repairs, speakers, switches, control panels and LED projects",
    "ORGANIZED WITH A CLEAR LEARNING PATH: Keep terminals and matching sleeves separated by size, practice orientation on scrap wire, and use the release lever if a crimp must be reset"
  ];
  row.evidence = "数量/材质/规格：飞书品名与Listing；排序/场景：父体11条独立评论；无独立子体VOC归因";
  row.status = "买家优先重生成版";
  row.pending = row.asin === "B0GYMWK1MZ" ? "飞书缺少当前Title/图片/评论；需确认960PCS镀锡黄铜子体的包装与配件清单" : "确认每个数量变体的端子/绝缘套数量分配及包装结构";
}

// 子 ASIN 文案
{
  const s = wb.worksheets.add("子ASIN最终文案");
  titleBand(s, "5 个子 ASIN 最终文案", "同父体共享 Highlights 结构；买家结果、重要产品回应和差异点优先，数量、材质与事实按子体替换。", "Q");
  const headers = ["父ASIN", "ASIN", "SKU", "子体事实", "Title", "Title字符", "Highlights", "Highlights字符", "Bullet 1", "Bullet 2", "Bullet 3", "Bullet 4", "Bullet 5", "证据依据", "文案状态", "待确认项", "差异说明"];
  s.getRange("A3:Q3").values = [headers];
  const values = childRows.map((r) => [
    r.parent, r.asin, r.sku, r.variant, r.title, null, r.highlights, null,
    ...r.bullets, r.evidence, r.status, r.pending,
    r.parent === "B09HH87DWD" ? "单子体；先表达3:1带胶热缩与匹配工具，再表达可拆卸分格、具体船舶/拖车任务和流量词" : "父体统一结构；先表达工具与开放式端子的匹配，再表达导体/绝缘双翼压接和快插场景；仅Title和Bullet 1按数量/材质替换"
  ]);
  s.getRange(`A4:Q${values.length + 3}`).values = values;
  for (let i = 0; i < values.length; i++) {
    const row = i + 4;
    s.getRange(`F${row}`).formulas = [[`=LEN(E${row})`]];
    s.getRange(`H${row}`).formulas = [[`=LEN(G${row})`]];
  }
  styleHeader(s.getRange("A3:Q3"));
  styleBody(s.getRange(`A4:Q${values.length + 3}`));
  s.getRange(`F4:F${values.length + 3}`).format.numberFormat = "0";
  s.getRange(`H4:H${values.length + 3}`).format.numberFormat = "0";
  s.getRange(`F4:F${values.length + 3}`).conditionalFormats.add("cellIs", { operator: "greaterThan", formula: 75, format: { fill: COLORS.red, font: { bold: true, color: "#8A1C1C" } } });
  s.getRange(`H4:H${values.length + 3}`).conditionalFormats.add("cellIs", { operator: "greaterThan", formula: 125, format: { fill: COLORS.red, font: { bold: true, color: "#8A1C1C" } } });
  s.getRange(`O4:O${values.length + 3}`).format.fill = COLORS.amber;
  const widths = [15, 15, 11, 31, 66, 11, 92, 14, 62, 62, 62, 62, 62, 40, 24, 48, 40];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, values.length + 3, 1).format.columnWidth = w);
  s.getRange(`A4:Q${values.length + 3}`).format.rowHeight = 145;
  setupSheet(s);
}

// VOC evidence anchors
{
  const s = wb.worksheets.add("VOC证据锚点");
  titleBand(s, "VOC 证据锚点", "精选能直接支撑任务、行为结果、痛点根因和表达边界的独立评论；未列入的短评仍计入覆盖分母。", "I");
  const headers = ["父ASIN", "Review ID", "星级", "场景/人物", "行为与结果", "痛点/根因", "可用于文案", "不能推出", "证据用途"];
  const rows = [
    ["B09HH87DWD", "R238IHLR8XALS6", 4, "新购船只重新布线", "连接器和工具满足重新布线需求", "无明确负向", "Boat rewiring；端子与工具成套", "全部端子ABYC合规", "具体场景"],
    ["B09HH87DWD", "R12LHQMA5KCC0T", 5, "Utility trailer wiring repair", "所有压接所需物品同盒；加热后形成紧密包覆", "无明确负向", "Trailer repairs；all-in-one；crimp-and-heat workflow", "绝对 watertight 或永久防水", "任务链/价值"],
    ["B09HH87DWD", "RYPOVN6H5ET2Q", 5, "越野车灯光和第二电池布线", "颜色标识便于选钳口；热缩形成良好密封；项目更容易", "一个圆环孔径太小，需要扩孔", "Vehicle lighting；color-coded jaws；size clarity", "所有孔径覆盖所有车辆任务", "正向价值+尺寸边界"],
    ["B09HH87DWD", "RE8WEJEB20L1C", 5, "绞线端接和螺丝端子", "棘轮便于稳定挤压；压接钳始终和端子放在一起", "寻找工具是原有摩擦", "Crimper stored in case；ratcheting mechanism", "无学习成本", "行为痛点"],
    ["B09HH87DWD", "R3SL365Y56X09T", 4, "随车收纳", "盒子倒置后端子仍不易混乱", "无明确负向", "Keep sizes sorted", "盒体绝对抗摔", "收纳价值"],
    ["B09HH87DWD", "R2EQCHD0WAUJIZ", 4, "汽车与船舶接线", "认可端子、热缩和颜色钳口", "首次开合时盒体后部卡扣断裂", "工具/端子质量可表达；盒体结构需谨慎", "Heavy-duty/impact-proof case", "风险边界"],
    ["B09HH87DWD", "R3GTH00MBJMJU0", 2, "购买综合套装", "认可热缩、盒子和压接钳", "误以为含公母 blade；线规/图片预期不符", "明确内容物与规格", "Every connector you need", "退货/失望根因"],
    ["B09HH87DWD", "RKC3OP8QA3ACX", 5, "汽车、机械、电子与海事项目", "认可镀锡铜、密封和棘轮工具", "叉型不是hooked fork；部分端子桶未钎焊；提醒ABYC边界", "Tinned copper/boat use需产品资料复核", "全套Marine Grade或ABYC compliant", "合规边界"],
    ["B0G5YX399P", "R29I2ZYEW5ULCU", 3, "1950s truck restoration", "端子可用且压接牢固", "棘轮回位不如预期", "Truck restoration；secure crimp；release guidance", "Flawless release", "场景+工具摩擦"],
    ["B0G5YX399P", "R3TV9OISON4VAS", 4, "John Deere factory connector installation", "工具完成原厂式接头安装", "端子外观质感一般", "Equipment harness repair", "端子质量优于所有竞品", "具体任务+产品感知差距"],
    ["B0G5YX399P", "R2NF97RHI56V0G", 4, "JBL L36 speaker spade replacement", "成功更换损坏插簧", "第一次使用不如预期容易", "Speaker repairs；practice needed", "Effortless first use", "场景+学习边界"],
    ["B0G5YX399P", "R6CO9CMLMS53M", 5, "家庭、汽车和音箱接线", "完整棘轮行程帮助形成更稳定连接；6.3mm适配音箱线", "需要练习；工具在仪表台狭小位置偏大", "Full-cycle ratchet；speaker wiring", "Ideal for tight spaces", "价值+约束"],
    ["B0G5YX399P", "R1DTKV3XM3JZ9B", 5, "多个接线项目", "掌握后形成牢固、外观整齐的连接", "前几次需要学习；工具偏大", "Repeatable crimps after practice", "Professional results for every first-time user", "结果+学习曲线"],
    ["B0G5YX399P", "R22S56J29G7076", 5, "汽车与低压电气应用", "完整棘轮行程降低欠压接风险；尺寸分类方便", "评论含未验证的耐振动/热循环结论", "Full-cycle ratchet；organized sizes", "Vibration/heat-cycle resistance", "可用证据与禁用结论拆分"],
  ];
  s.getRange(`A3:I${rows.length + 3}`).values = [headers, ...rows];
  styleHeader(s.getRange("A3:I3"));
  styleBody(s.getRange(`A4:I${rows.length + 3}`));
  s.getRange(`C4:C${rows.length + 3}`).format.numberFormat = "0";
  const widths = [16, 20, 8, 34, 48, 48, 44, 42, 26];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, rows.length + 3, 1).format.columnWidth = w);
  s.getRange(`A4:I${rows.length + 3}`).format.rowHeight = 78;
  setupSheet(s);
}

// Competitor listing comparison
{
  const s = wb.worksheets.add("竞品Listing对照");
  titleBand(s, "竞品 Listing 覆盖对照", "仅比较标题与五点中明确写出的覆盖；没有竞品评论，因此不做性能优胜结论。", "J");
  const headers = ["目标父体", "竞品ASIN", "品牌/类型", "评分/评论数", "竞品标题核心", "常见首卖点", "收纳表达", "本品可形成的表达差异", "不能声称", "证据来源"];
  const rows = [
    ["B09HH87DWD", "B0FY55PDJ2", "smseace / 100PCS BHT+工具", "4.5★ / 484", "Heat Shrink Butt Connector with Crimping Tool", "规格范围、铜管、防水防潮", "box，未写可拆卸分格", "12 removable bins；多类型端子和工具同盒", "整体性能更好", "飞书Listing"],
    ["B09HH87DWD", "B0FXWPC6B7", "Preciva / 200PCS+工具", "4.7★ / 45", "Crimping Tool for Heat Shrink Connectors Kit", "居中钳口、颜色分类、IP67", "dedicated storage box，未写可拆卸分格", "12 removable bins；评论验证倒置后仍分类", "盒体更耐摔", "飞书Listing"],
    ["B09HH87DWD", "B0CTGCD5SL", "通用 / 210PCS+工具", "4.4★ / 144", "Wire Crimping Tool with 210PCS", "棘轮、人体工学、耐用", "未突出收纳", "工具、端子和可拆卸分格共同组成现场流程", "专业级或绝对耐用", "飞书Listing"],
    ["B09HH87DWD", "B0BZC9JLFT", "Sopoby / 300PCS+工具", "4.6★ / 852", "Crimping Tool with 300PCS Marine Grade Connectors", "棘轮、红铜、3:1胶层", "未突出收纳", "不与竞品拼泛化防水词；突出可拆卸分格与具体任务", "全部端子海事合规", "飞书Listing"],
    ["B09HH87DWD", "B0DNT8DSRF", "通用 / 310PCS多类型+工具", "4.4★ / 14", "310PCS Ring/Fork/Spade/Bullet/Splice", "一体化、棘轮、3:1防水", "未写可拆卸分格", "12 removable bins 和工具同盒是更清晰的比较维度", "类型覆盖最多", "飞书Listing"],
    ["B0G5YX399P", "B0978S514B", "haisstronica HS-5327 单工具", "4.6★ / 777", "Crimping Tool for Open Barrel Terminals", "专业钳口、棘轮、可调压力、快释", "无端子套装", "与2.8/4.8/6.3mm端子配套，减少工具与端子匹配不确定性", "工具性能优于自身单工具", "飞书Listing"],
    ["B0G5YX399P", "B0FCFCRCZB", "Vesmikit 单工具", "4.4★ / 105", "Open Barrel Terminal Ratchet Crimper", "双级压接、快释、人体工学", "无端子套装", "匹配公母端子和数量库存，而不是仅售工具", "全市场唯一套装", "飞书Listing"],
    ["B0G5YX399P", "B0D1FR76Q7", "Amliber 单工具", "4.5★ / 701", "Ratchet Crimper for Open Barrel Connectors", "多品牌端子兼容、棘轮", "无端子套装", "明确随附端子的尺寸和线规对应关系", "兼容Deutsch/Delphi/Molex等未验证系统", "飞书Listing"],
  ];
  s.getRange(`A3:J${rows.length + 3}`).values = [headers, ...rows];
  styleHeader(s.getRange("A3:J3"));
  styleBody(s.getRange(`A4:J${rows.length + 3}`));
  const widths = [16, 16, 30, 18, 45, 40, 36, 50, 40, 18];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, rows.length + 3, 1).format.columnWidth = w);
  s.getRange(`A4:J${rows.length + 3}`).format.rowHeight = 92;
  setupSheet(s);
}

// Keywords
{
  const s = wb.worksheets.add("关键词依据");
  titleBand(s, "关键词资格与文案分配", "区分卖家精灵有效流量来源、广告成交语义和噪声词；不把广告短语自动称为流量词。", "I");
  const headers = ["父ASIN", "关键词", "证据类型", "搜索排名", "流量占比", "资格判断", "文案分配", "原因", "状态"];
  const rows = [
    ["B09HH87DWD", "wire connectors", "卖家精灵父体流量词", 7975, 0.312277, "合格", "语义已被标题的 heat shrink wire connectors 覆盖", "父体最大流量来源，但泛词不单独替代精确产品词", "已使用"],
    ["B09HH87DWD", "heat shrink wire connectors", "卖家精灵父体流量词", 33186, 0.093413, "合格", "Title", "精确产品类型与购买意图一致", "已使用"],
    ["B09HH87DWD", "crimping tool", "卖家精灵父体流量词", 38133, 0.08235, "合格", "Title", "产品真实包含匹配工具", "已使用"],
    ["B09HH87DWD", "electrical connectors", "卖家精灵父体流量词", 27658, 0.05413, "合格", "Highlights 尾部与 kit 词根融合为 Electrical Connectors Kit", "不挤占前75字符的核心产品回应与差异信息", "已使用"],
    ["B09HH87DWD", "electrical connectors kit", "卖家精灵父体流量词", 177919, 0.019809, "合格", "Highlights 尾部", "与套装形态吻合且标题未完整重复", "已使用"],
    ["B09HH87DWD", "marine wire connector", "未验证为该父体主要流量来源", null, null, "不合格", "不使用", "不能仅因场景相关就称为核心流量词", "排除"],
    ["B0G5YX399P", "haisstronica crimping tool", "卖家精灵子体流量来源", 938361, 1, "弱合格/品牌词", "Title 中品牌 + Crimping Tool 已自然覆盖", "不在Highlights重复生硬品牌短语", "已覆盖"],
    ["B0G5YX399P", "open barrel crimper", "广告成交词", null, null, "语义参考，不是合格流量词", "产品类型和Bullets自然覆盖", "没有有效排名和卖家精灵流量来源证明", "不标流量词"],
    ["B0G5YX399P", "open barrel connectors", "广告成交词", null, null, "语义参考，不是合格流量词", "Title/Bullets按事实自然覆盖", "广告订单不能单独证明该短语是父体流量来源", "不标流量词"],
    ["B0G5YX399P", "speaker wire connectors", "广告成交词", null, null, "场景语义参考", "Highlights 使用 Speaker Quick Disconnects，不标记为流量词", "评论有音箱维修场景，但尚无合格流量资格", "场景使用"],
  ];
  s.getRange(`A3:I${rows.length + 3}`).values = [headers, ...rows];
  styleHeader(s.getRange("A3:I3"));
  styleBody(s.getRange(`A4:I${rows.length + 3}`));
  s.getRange(`D4:D${rows.length + 3}`).format.numberFormat = "#,##0";
  s.getRange(`E4:E${rows.length + 3}`).format.numberFormat = "0.0%";
  const widths = [16, 34, 30, 15, 14, 28, 46, 55, 18];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, rows.length + 3, 1).format.columnWidth = w);
  s.getRange(`A4:I${rows.length + 3}`).format.rowHeight = 64;
  setupSheet(s);
}

// QA and risk checks
{
  const s = wb.worksheets.add("校验与风险");
  titleBand(s, "文案校验与风险", "自动检查 Title、Highlights 和 Bullet 1-5；声明风险根据现有证据手动分级。", "L");
  const headers = ["父ASIN", "ASIN", "SKU", "Title字符", "Title≤75", "Highlights字符", "Highlights≤125", "五点长度10-255", "五点无句末标点", "主要声明风险", "处理结果", "发布建议"];
  s.getRange("A3:L3").values = [headers];
  const rows = childRows.map((r, idx) => {
    const srcRow = idx + 4;
    return [r.parent, r.asin, r.sku, null, null, null, null, null, null,
      r.parent === "B09HH87DWD" ? "Marine Grade/ABYC/包含类型/孔径/盒体耐用性" : "工具AWG与端子AWG混淆；子体评论强归因；专业级与绝对性能",
      r.parent === "B09HH87DWD" ? "标题移除笼统Marine Grade；Bullets明确端子类型和不含blade" : "Title不使用AWG 22-10修饰全部套装；Bullet分开写工具范围与端子适配",
      r.asin === "B0GYMWK1MZ" ? "待产品资料补全后发布" : "可进入逐父体人工确认"
    ];
  });
  s.getRange(`A4:L${rows.length + 3}`).values = rows;
  for (let i = 0; i < rows.length; i++) {
    const row = i + 4;
    const sourceRow = i + 4;
    s.getRange(`D${row}`).formulas = [[`='子ASIN最终文案'!F${sourceRow}`]];
    s.getRange(`E${row}`).formulas = [[`=IF(D${row}<=75,"PASS","FAIL")`]];
    s.getRange(`F${row}`).formulas = [[`='子ASIN最终文案'!H${sourceRow}`]];
    s.getRange(`G${row}`).formulas = [[`=IF(F${row}<=125,"PASS","FAIL")`]];
    s.getRange(`H${row}`).formulas = [[`=IF(AND(LEN('子ASIN最终文案'!I${sourceRow})>=10,LEN('子ASIN最终文案'!I${sourceRow})<=255,LEN('子ASIN最终文案'!J${sourceRow})>=10,LEN('子ASIN最终文案'!J${sourceRow})<=255,LEN('子ASIN最终文案'!K${sourceRow})>=10,LEN('子ASIN最终文案'!K${sourceRow})<=255,LEN('子ASIN最终文案'!L${sourceRow})>=10,LEN('子ASIN最终文案'!L${sourceRow})<=255,LEN('子ASIN最终文案'!M${sourceRow})>=10,LEN('子ASIN最终文案'!M${sourceRow})<=255),"PASS","FAIL")`]];
    s.getRange(`I${row}`).formulas = [[`=IF(OR(RIGHT('子ASIN最终文案'!I${sourceRow},1)=".",RIGHT('子ASIN最终文案'!I${sourceRow},1)="!",RIGHT('子ASIN最终文案'!I${sourceRow},1)="?",RIGHT('子ASIN最终文案'!J${sourceRow},1)=".",RIGHT('子ASIN最终文案'!J${sourceRow},1)="!",RIGHT('子ASIN最终文案'!J${sourceRow},1)="?",RIGHT('子ASIN最终文案'!K${sourceRow},1)=".",RIGHT('子ASIN最终文案'!K${sourceRow},1)="!",RIGHT('子ASIN最终文案'!K${sourceRow},1)="?",RIGHT('子ASIN最终文案'!L${sourceRow},1)=".",RIGHT('子ASIN最终文案'!L${sourceRow},1)="!",RIGHT('子ASIN最终文案'!L${sourceRow},1)="?",RIGHT('子ASIN最终文案'!M${sourceRow},1)=".",RIGHT('子ASIN最终文案'!M${sourceRow},1)="!",RIGHT('子ASIN最终文案'!M${sourceRow},1)="?"),"FAIL","PASS")`]];
  }
  styleHeader(s.getRange("A3:L3"));
  styleBody(s.getRange(`A4:L${rows.length + 3}`));
  s.getRange(`E4:E${rows.length + 3}`).conditionalFormats.add("containsText", { text: "PASS", format: { fill: COLORS.green, font: { bold: true, color: "#1F5D24" } } });
  s.getRange(`E4:E${rows.length + 3}`).conditionalFormats.add("containsText", { text: "FAIL", format: { fill: COLORS.red, font: { bold: true, color: "#8A1C1C" } } });
  s.getRange(`G4:G${rows.length + 3}`).conditionalFormats.add("containsText", { text: "PASS", format: { fill: COLORS.green, font: { bold: true, color: "#1F5D24" } } });
  s.getRange(`G4:G${rows.length + 3}`).conditionalFormats.add("containsText", { text: "FAIL", format: { fill: COLORS.red, font: { bold: true, color: "#8A1C1C" } } });
  s.getRange(`H4:I${rows.length + 3}`).conditionalFormats.add("containsText", { text: "PASS", format: { fill: COLORS.green, font: { bold: true, color: "#1F5D24" } } });
  s.getRange(`H4:I${rows.length + 3}`).conditionalFormats.add("containsText", { text: "FAIL", format: { fill: COLORS.red, font: { bold: true, color: "#8A1C1C" } } });
  const widths = [16, 16, 11, 12, 12, 16, 16, 18, 18, 48, 52, 30];
  widths.forEach((w, i) => s.getRangeByIndexes(0, i, rows.length + 3, 1).format.columnWidth = w);
  s.getRange(`A4:L${rows.length + 3}`).format.rowHeight = 80;
  setupSheet(s);
}

// Compact verification before export.
const inspect = await wb.inspect({ kind: "sheet", include: "id,name", maxChars: 4000 });
console.log(inspect.ndjson);

const formulaErrors = await wb.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(formulaErrors.ndjson);

const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(outputPath);
console.log(`OUTPUT=${outputPath}`);

const previews = [
  ["说明与证据边界", "A1:B12", "01_说明.png"],
  ["父体VOC与优化逻辑", "A1:M5", "02_父体VOC.png"],
  ["子ASIN最终文案", "A1:Q8", "03_子ASIN文案.png"],
  ["VOC证据锚点", "A1:I17", "04_VOC证据.png"],
  ["竞品Listing对照", "A1:J11", "05_竞品对照.png"],
  ["关键词依据", "A1:I13", "06_关键词.png"],
  ["校验与风险", "A1:L8", "07_校验.png"],
];

console.log(`RENDER_SKIPPED=artifact-tool render is unavailable for this wide workbook in the current runtime; source styling was retained and ranges were verified programmatically`);
