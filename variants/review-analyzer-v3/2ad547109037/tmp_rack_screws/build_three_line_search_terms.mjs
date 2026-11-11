import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const baseDir = "C:/Users/Administrator/Desktop/项目文件/review-analyzer-v3";
const catalogPath = `${baseDir}/tmp_rack_screws/three_line_search_catalog.json`;
const apiPath = `${baseDir}/tmp_rack_screws/sellersprite_three_lines_traffic_20260730.json`;
const outputRoot = `${baseDir}/output`;
const queryDate = "2026-07-30";

const catalog = JSON.parse(await fs.readFile(catalogPath, "utf8"));
const apiResults = JSON.parse(await fs.readFile(apiPath, "utf8"));
const apiByAsin = new Map(apiResults.map((row) => [row.asin, row]));

const lineConfig = {
  "热缩接线端子": {
    folder: "热缩接线端子_SearchTerms优化_20260731_完整短语校正版",
    file: "热缩接线端子_SearchTerms表_完整短语校正版.xlsx",
  },
  "绝缘接线端子": {
    folder: "绝缘接线端子_SearchTerms优化_20260731_完整短语校正版",
    file: "绝缘接线端子_SearchTerms表_完整短语校正版.xlsx",
  },
  "接线工具套装": {
    folder: "接线工具套装_SearchTerms优化_20260731_完整短语校正版",
    file: "接线工具套装_SearchTerms表_完整短语校正版.xlsx",
  },
};

const singularMap = new Map(Object.entries({
  connectors: "connector", terminals: "terminal", wires: "wire", tools: "tool", kits: "kit", assortments: "assortment",
  accessories: "accessory", crimps: "crimp", crimpers: "crimper", splices: "splice", sleeves: "sleeve", lugs: "lug",
  cables: "cable", batteries: "battery", motorcycles: "motorcycle", boats: "boat", trailers: "trailer", vehicles: "vehicle",
  speakers: "speaker", switches: "switch", repairs: "repair", installations: "installation", ferrules: "ferrule", disconnects: "disconnect",
  rings: "ring", forks: "fork", bullets: "bullet", blades: "blade", barrels: "barrel", pliers: "plier", jaws: "jaw",
}));

const genericProductTokens = new Set([
  "connector", "terminal", "wire", "electrical", "heat", "shrink", "insulated", "nylon", "vinyl", "crimp", "crimper", "tool", "kit",
  "assortment", "spade", "fork", "ring", "butt", "bullet", "piggyback", "ferrule", "open", "barrel", "male", "female", "quick", "disconnect",
  "automotive", "marine", "boat", "trailer", "speaker", "cable", "wiring", "ratchet", "ratcheting", "plier", "jaw", "gauge", "awg", "size",
]);

const baseBrandTokens = new Set([
  "haisstronica", "amazon", "molex", "klein", "iwiss", "knipex", "temco", "sopoby", "nilight", "wirefy", "qibaok", "ticonn", "preciva",
]);

function cleanPhrase(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function normalizeToken(token) {
  const value = String(token || "").toLowerCase();
  return singularMap.get(value) || value;
}

function tokenize(value) {
  return cleanPhrase(value).split(" ").filter(Boolean).map(normalizeToken);
}

function containsWholePhrase(moduleText, phrase) {
  if (!moduleText || !phrase) return false;
  return ` ${moduleText} `.includes(` ${phrase} `);
}

function byteLength(value) {
  return Buffer.byteLength(String(value || ""), "utf8");
}

function naturalRank(item) {
  const rank = item?.rankPosition;
  if (!rank) return "";
  return `P${rank.page}-${rank.position}`;
}

function adRank(item) {
  const rank = item?.adPosition;
  if (!rank) return "";
  return `P${rank.page}-${rank.position}`;
}

function formatMetric(item) {
  const parts = [];
  if (item.searches != null) parts.push(`搜${Number(item.searches).toLocaleString("en-US")}`);
  if (item.purchases != null) parts.push(`购${Number(item.purchases).toLocaleString("en-US")}`);
  if (item.purchaseRate != null) parts.push(`购买率${(Number(item.purchaseRate) * 100).toFixed(1)}%`);
  if (item.trafficPercentage != null) parts.push(`流量${(Number(item.trafficPercentage) * 100).toFixed(1)}%`);
  const rank = naturalRank(item);
  if (rank) parts.push(`自然${rank}`);
  return parts.join("，");
}

function hasUnsafeMatrixRow(row) {
  const text = `${row.risk || ""} ${row.action || ""}`;
  return Boolean(String(row.risk || "").trim()) || /剔除|排除|不写|禁用|冲突|错误/.test(text);
}

function eligibleMatrixRow(row) {
  return !hasUnsafeMatrixRow(row) && /^(A1|A2|B2)\b/.test(String(row.category || "").trim());
}

function contextualMatrixRow(row, hasFreshApi, hasTop10) {
  if (hasUnsafeMatrixRow(row)) return false;
  const category = String(row.category || "").trim();
  if (/^(A1|A2|B2)\b/.test(category)) return true;
  if (/^B1\b/.test(category) && hasFreshApi) return true;
  if (/^C\b/.test(category) && hasTop10) return true;
  return false;
}

function phraseQualityConflict(phrase) {
  const raw = String(phrase || "").toLowerCase();
  if (/[^\x00-\x7F]/.test(raw)) return "非美国英语词形";
  const tokens = tokenize(raw);
  const blocked = new Set([
    "conector", "conectors", "conectores", "terminales", "termocontraibles", "termocontra", "soldadura", "electricos", "para", "yello",
    "blueheat", "wirefly", "sunletic", "smseace", "kuject", "ktolplao", "elecfun", "yozma", "stakon", "alumiconn",
  ]);
  if (tokens.some((token) => blocked.has(token))) return "拼写、外语或品牌噪声";
  if (tokens.some((token) => bannedToken(token))) return "品牌、商标或ASIN词";
  return "";
}

function excludedReason(item, phrase) {
  const normalized = cleanPhrase(phrase);
  const match = item.historicalExcluded.find((row) => cleanPhrase(row.keyword) === normalized);
  return match?.reason || "";
}

function inferFamily(item) {
  const text = `${item.category} ${item.name} ${item.title}`.toLowerCase();
  if (item.line === "接线工具套装" && /open barrel/.test(text)) return "open_barrel_tool";
  if (item.line === "接线工具套装") return "heat_tool";
  if (/混装|assortment/.test(text)) return "mixed";
  if (/肩背|piggyback/.test(text)) return "piggyback";
  if (/子弹|bullet/.test(text)) return "bullet";
  if (/bht|butt/.test(text)) return "butt";
  if (/管型|ferrule/.test(text)) return "ferrule";
  if (/圆形|ring/.test(text)) return "ring";
  if (/叉型|fork/.test(text)) return "fork";
  if (/铲型|插簧|spade/.test(text)) return "spade";
  return "generic";
}

function phraseFamilies(phrase) {
  const text = cleanPhrase(phrase);
  const families = new Set();
  if (/\b(ring|eyelet|lug)\b/.test(text)) families.add("ring");
  if (/\bfork\b/.test(text)) families.add("fork");
  if (/\b(spade|blade|receptacle|disconnect|flag)\b/.test(text)) families.add("spade");
  if (/\b(butt|splice)\b/.test(text)) families.add("butt");
  if (/\bbullet\b/.test(text)) families.add("bullet");
  if (/\bpiggyback\b/.test(text)) families.add("piggyback");
  if (/\bferrule\b/.test(text)) families.add("ferrule");
  return families;
}

function typeConflict(phrase, item) {
  const candidate = new Set(tokenize(phrase));
  const facts = new Set(tokenize(`${item.name} ${item.category} ${item.title} ${item.highlights} ${item.bullets.join(" ")}`));
  const family = inferFamily(item);
  const candidateFamilies = phraseFamilies(phrase);
  if (family === "fork" && candidate.has("fork") && candidate.has("spade") && !candidate.has("disconnect") && !candidate.has("male") && !candidate.has("female")) {
    candidateFamilies.delete("spade");
  }
  const allowedFamilies = {
    ring: new Set(["ring"]), fork: new Set(["fork"]), spade: new Set(["spade"]), butt: new Set(["butt"]), bullet: new Set(["bullet"]),
    piggyback: new Set(["piggyback", "spade"]), ferrule: new Set(["ferrule"]), open_barrel_tool: new Set(["spade"]),
    heat_tool: new Set(["butt", "ring", "fork"]), generic: new Set(),
  };
  if (family === "mixed") {
    const factFamilies = phraseFamilies(`${item.title} ${item.highlights} ${item.bullets.join(" ")}`);
    if ([...candidateFamilies].some((value) => !factFamilies.has(value))) return "端子类型冲突";
  } else if ([...candidateFamilies].some((value) => !(allowedFamilies[family] || new Set()).has(value))) {
    return "端子类型冲突";
  }
  if (["ring", "fork", "butt", "ferrule"].includes(family) && (candidate.has("male") || candidate.has("female") || candidate.has("disconnect"))) return "公母或快插意图冲突";
  if (/袋装|瓶装/.test(item.category) && ["ring", "fork", "spade", "butt", "bullet", "piggyback"].includes(family) && (candidate.has("kit") || candidate.has("assortment"))) return "单规格补充装不使用Kit或Assortment意图";
  const productText = cleanPhrase(`${item.name} ${item.category} ${item.title} ${item.highlights}`);
  if (/open barrel/.test(cleanPhrase(phrase)) && !/open barrel/.test(productText)) return "连接结构冲突";
  if (/heat shrink/.test(cleanPhrase(phrase)) && item.line === "接线工具套装" && /open barrel/.test(productText)) return "产品体系冲突";
  if ((candidate.has("waterproof") || candidate.has("sealed") || candidate.has("seal")) && item.line !== "热缩接线端子" && !facts.has("waterproof") && !facts.has("sealed") && !facts.has("seal")) return "防水或密封属性未验证";
  if ((candidate.has("heat") || candidate.has("shrink")) && !facts.has("heat") && !facts.has("shrink")) return "热缩属性冲突";
  for (const material of ["nylon", "vinyl", "brass", "tinned", "copper"]) {
    if (candidate.has(material) && !facts.has(material)) return "材质属性冲突";
  }
  const colors = ["red", "blue", "yellow", "white", "black", "silver", "pink", "clear"];
  const candidateColors = colors.filter((color) => candidate.has(color));
  if (candidateColors.some((color) => !facts.has(color))) return "颜色规格冲突";
  if (candidate.has("male") && facts.has("female") && !facts.has("male")) return "公母属性冲突";
  if (candidate.has("female") && facts.has("male") && !facts.has("female")) return "公母属性冲突";
  const candidateNumbers = tokenize(phrase).filter((token) => /^\d+$/.test(token));
  const factNumbers = new Set(tokenize(`${item.name} ${item.title}`).filter((token) => /^\d+$/.test(token)));
  if (candidateNumbers.length && candidateNumbers.some((number) => !factNumbers.has(number))) return "数量或尺寸规格冲突";
  return "";
}

const derivedBrandTokens = new Set(baseBrandTokens);
for (const item of catalog) {
  derivedBrandTokens.add(cleanPhrase(item.brand));
  for (const excluded of item.historicalExcluded) {
    if (/品牌|商标|竞品|ASIN/i.test(excluded.reason)) {
      for (const token of tokenize(excluded.keyword)) {
        if (!genericProductTokens.has(token) && !/^\d+$/.test(token)) derivedBrandTokens.add(token);
      }
    }
  }
}

function bannedToken(token) {
  return derivedBrandTokens.has(token) || /^b0[a-z0-9]{8,}$/.test(token);
}

function makeCandidateMap(item) {
  const map = new Map();
  const apiItems = apiByAsin.get(item.asin)?.result?.data?.items || [];
  const apiMap = new Map(apiItems.map((row, index) => [cleanPhrase(row.keyword), { row, rank: index + 1 }]));
  const topMap = new Map(item.top10.map((keyword, index) => [cleanPhrase(keyword), index + 1]));
  const historyTrafficMap = new Map(item.historicalTraffic.map((row) => [cleanPhrase(row.keyword), row]));

  const add = (keyword, source, score, detail = "") => {
    const phrase = cleanPhrase(keyword);
    if (!phrase || excludedReason(item, phrase)) return;
    if (phraseQualityConflict(keyword)) return;
    const conflict = typeConflict(phrase, item);
    if (conflict) return;
    const current = map.get(phrase) || { phrase, score: 0, sources: [], details: [] };
    current.score += score;
    current.sources.push(source);
    if (detail) current.details.push(detail);
    map.set(phrase, current);
  };

  for (const row of item.historicalMatrix) {
    const api = apiMap.get(cleanPhrase(row.keyword));
    const topRank = topMap.get(cleanPhrase(row.keyword));
    if (!contextualMatrixRow(row, Boolean(api), Boolean(topRank))) continue;
    const history = historyTrafficMap.get(cleanPhrase(row.keyword));
    const classWeight = /^(A1|A2|B2)\b/.test(String(row.category || "")) ? 0 : (/^B1\b/.test(String(row.category || "")) ? -80 : -130);
    const score = Number(row.score || 0) + classWeight + (api ? 360 - api.rank * 5 + Number(api.row.trafficPercentage || 0) * 800 : 0) + (topRank ? 240 - topRank * 10 : 0) + (history ? 140 - Number(history.rank || 30) * 3 : 0);
    add(row.keyword, "历史严格相关性", score, row.category);
  }

  for (const [phrase, topRank] of topMap) {
    const api = apiMap.get(phrase);
    const matrix = item.historicalMatrix.find((row) => cleanPhrase(row.keyword) === phrase && contextualMatrixRow(row, Boolean(api), true));
    if (!api && !matrix) continue;
    add(phrase, "广告Top10", 220 - topRank * 10 + (api ? 180 - api.rank * 4 : 0), `Top${topRank}`);
  }

  for (const [phrase, api] of apiMap) {
    const topRank = topMap.get(phrase);
    const matrix = item.historicalMatrix.find((row) => cleanPhrase(row.keyword) === phrase && contextualMatrixRow(row, true, Boolean(topRank)));
    if (!matrix && (phraseQualityConflict(api.row.keyword) || typeConflict(api.row.keyword, item))) continue;
    add(phrase, "卖家精灵API", 300 - api.rank * 5 + Number(api.row.trafficPercentage || 0) * 800, formatMetric(api.row));
  }

  return [...map.values()].sort((a, b) => b.score - a.score || a.phrase.localeCompare(b.phrase));
}

const ownCandidates = new Map(catalog.map((item) => [item.asin, makeCandidateMap(item)]));
const poolMap = new Map();
for (const item of catalog) {
  const key = `${item.line}|${item.parentAsin}|${item.category}`;
  if (!poolMap.has(key)) poolMap.set(key, []);
  poolMap.get(key).push(...ownCandidates.get(item.asin).map((candidate) => ({ ...candidate, sourceAsin: item.asin })));
}

function buildSearchTerms(item) {
  const frontendModules = [item.title, item.highlights, ...item.bullets, item.description]
    .map(cleanPhrase)
    .filter(Boolean);
  const candidates = [...ownCandidates.get(item.asin)];
  const borrowed = [];
  const apiItems = apiByAsin.get(item.asin)?.result?.data?.items || [];
  if (candidates.length < 6) {
    const key = `${item.line}|${item.parentAsin}|${item.category}`;
    for (const candidate of poolMap.get(key) || []) {
      if (candidate.sourceAsin === item.asin || candidates.some((row) => row.phrase === candidate.phrase)) continue;
      if (typeConflict(candidate.phrase, item) || excludedReason(item, candidate.phrase)) continue;
      candidates.push({ ...candidate, score: candidate.score * 0.55, sources: [...candidate.sources, "同父体同品类借词"] });
      borrowed.push(`${candidate.phrase}←${candidate.sourceAsin}`);
    }
  }
  candidates.sort((a, b) => b.score - a.score || a.phrase.localeCompare(b.phrase));

  const selectedPhrases = [];
  const selectedPhraseSet = new Set();
  const covered = new Set();
  const usedPhrases = [];
  const contributions = [];
  for (const candidate of candidates) {
    const phrase = cleanPhrase(candidate.phrase);
    if (!phrase || selectedPhraseSet.has(phrase)) continue;
    if (frontendModules.some((moduleText) => containsWholePhrase(moduleText, phrase))) {
      covered.add(phrase);
      contributions.push({ phrase, keptPhrases: [], coveredPhrases: [phrase] });
      continue;
    }
    const next = [...selectedPhrases, phrase].join(" ");
    if (byteLength(next) > 249) continue;
    selectedPhrases.push(phrase);
    selectedPhraseSet.add(phrase);
    usedPhrases.push(phrase);
    contributions.push({ phrase, keptPhrases: [phrase], coveredPhrases: [] });
  }

  const finalSearchTerms = selectedPhrases.join(" ");
  const duplicateFree = selectedPhrases.length === selectedPhraseSet.size;
  const bannedFound = selectedPhrases.flatMap(tokenize).filter((token) => bannedToken(token));
  const apiStatus = apiItems.length ? `exact：API返回${apiItems.length}词` : "zero：API返回0词";
  let evidenceStatus = apiItems.length
    ? "API流量词 + 历史严格相关性 + 广告Top10交叉验证"
    : (borrowed.length ? "API零词；使用历史严格相关词并按同父体同品类补充" : "API零词；使用该ASIN历史严格相关词与广告Top10");
  if (!finalSearchTerms && candidates.length) evidenceStatus += "；全部合格完整短语已被前台完整覆盖或受249字节限制，建议后台留空";
  const exclusions = item.historicalExcluded.slice(0, 10).map((row) => `${row.keyword}：${row.reason}`);
  return {
    finalSearchTerms,
    bytes: byteLength(finalSearchTerms),
    frontendCovered: [...covered].slice(0, 40),
    usedPhrases,
    contributions,
    borrowed: borrowed.slice(0, 12),
    apiStatus,
    evidenceStatus,
    validation: duplicateFree && !bannedFound.length && byteLength(finalSearchTerms) <= 249 && (finalSearchTerms || candidates.length) ? (finalSearchTerms ? "PASS" : "PASS-无需补充") : "REVIEW",
    exclusions,
  };
}

const results = catalog.map((item) => ({ ...item, generated: buildSearchTerms(item) }));
const generatedByAsin = new Map(results.map((item) => [item.asin, item.generated]));

const colors = {
  navy: "#17324D",
  teal: "#0E7178",
  tealLight: "#E6F2F2",
  blueLight: "#EAF2F8",
  greenLight: "#E7F4EC",
  yellowLight: "#FFF4D6",
  redLight: "#FDE8E7",
  gray: "#64748B",
  grid: "#D6DEE5",
  white: "#FFFFFF",
};

function titleBand(sheet, range, title, subtitle) {
  sheet.getRange(range).merge();
  sheet.getRange(range.split(":")[0]).values = [[title]];
  sheet.getRange(range).format = { fill: colors.navy, font: { bold: true, color: colors.white, size: 16 }, verticalAlignment: "center" };
  const [start, end] = range.split(":");
  const subtitleRange = `${start.replace(/\d+$/, "2")}:${end.replace(/\d+$/, "2")}`;
  sheet.getRange(subtitleRange).merge();
  sheet.getRange(subtitleRange.split(":")[0]).values = [[subtitle]];
  sheet.getRange(subtitleRange).format = { fill: "#E8F0F4", font: { color: colors.gray, size: 10 }, wrapText: true, verticalAlignment: "center" };
}

function styleHeader(range) {
  range.format = {
    fill: colors.teal,
    font: { bold: true, color: colors.white, size: 10 },
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: colors.grid },
  };
}

function styleBody(range) {
  range.format = {
    font: { color: "#243746", size: 9 },
    verticalAlignment: "top",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: colors.grid },
  };
}

async function buildWorkbook(line, rows) {
  const workbook = Workbook.create();
  const searchSheet = workbook.worksheets.add("Search Terms");
  searchSheet.showGridLines = false;
  titleBand(
    searchSheet,
    "A1:S1",
    `${line} Search Terms 优化表（完整短语校正版）`,
    `SellerSprite MCP traffic_keyword；US站；月份参数使用nearly；查询日期${queryDate}。候选搜索短语整条保留；只有完整短语已被某个前台模块连续覆盖时才排除，部分单词重合不排除；控制在249字节以内。`,
  );
  const headers = [
    "父ASIN", "ASIN", "SKU", "品名", "品类", "Title", "Item Highlights", "用户搜索词Top10", "卖家精灵API流量词", "历史严格相关词",
    "同父体借用词", "前台已完整覆盖短语", "最终Search Terms", "ASCII字符/字节", "API状态", "证据状态", "校验", "排除词与原因", "生成逻辑",
  ];
  searchSheet.getRange("A4:S4").values = [headers];
  const values = rows.map((item) => {
    const apiItems = apiByAsin.get(item.asin)?.result?.data?.items || [];
    const apiText = apiItems.slice(0, 12).map((row) => `${row.keyword}${formatMetric(row) ? `（${formatMetric(row)}）` : ""}`).join("\n");
    const historical = item.historicalMatrix.filter((row) => eligibleMatrixRow(row)).slice(0, 15).map((row) => row.keyword).join("\n");
    return [
      item.parentAsin, item.asin, item.sku, item.name, item.category, item.title, item.highlights, item.top10.join("\n"), apiText, historical,
      item.generated.borrowed.join("\n"), item.generated.frontendCovered.join(" "), item.generated.finalSearchTerms, item.generated.bytes,
      item.generated.apiStatus, item.generated.evidenceStatus, item.generated.validation, item.generated.exclusions.join("\n"),
      `候选短语须通过目标ASIN广告/卖家精灵/历史严格相关性之一；先剔除事实冲突；仅当整条规范化短语已被某个前台模块连续覆盖时排除；部分重合仍整条保留，不拆词、不删词。贡献：${item.generated.usedPhrases.slice(0, 8).join("；")}`,
    ];
  });
  if (values.length) searchSheet.getRangeByIndexes(4, 0, values.length, headers.length).values = values;
  styleHeader(searchSheet.getRange("A4:S4"));
  styleBody(searchSheet.getRange(`A5:S${4 + values.length}`));
  searchSheet.getRange(`M5:M${4 + values.length}`).format.fill = colors.greenLight;
  searchSheet.getRange(`N5:N${4 + values.length}`).format.numberFormat = "0";
  searchSheet.getRange(`O5:P${4 + values.length}`).format.fill = colors.blueLight;
  searchSheet.getRange(`R5:S${4 + values.length}`).format.fill = colors.yellowLight;
  searchSheet.getRange(`Q5:Q${4 + values.length}`).conditionalFormats.add("containsText", { text: "PASS", format: { fill: colors.greenLight, font: { color: "#1E5B3A", bold: true } } });
  searchSheet.getRange(`Q5:Q${4 + values.length}`).conditionalFormats.add("containsText", { text: "REVIEW", format: { fill: colors.redLight, font: { color: "#9B2C2C", bold: true } } });
  searchSheet.freezePanes.freezeRows(4);
  searchSheet.freezePanes.freezeColumns(5);
  const searchWidths = [14, 14, 12, 24, 20, 42, 42, 28, 42, 28, 26, 28, 48, 12, 22, 34, 12, 38, 42];
  searchWidths.forEach((width, index) => { searchSheet.getRangeByIndexes(0, index, 1, 1).format.columnWidth = width; });
  searchSheet.getRange("A1:S1").format.rowHeight = 30;
  searchSheet.getRange("A2:S2").format.rowHeight = 42;
  searchSheet.getRange("A4:S4").format.rowHeight = 36;
  searchSheet.getRange(`A5:S${4 + values.length}`).format.rowHeight = 86;

  const apiSheet = workbook.worksheets.add("卖家精灵API流量词明细");
  apiSheet.showGridLines = false;
  titleBand(apiSheet, "A1:V1", `${line} 卖家精灵API流量词明细`, `完整保留API返回词和0词结果。未进入最终Search Terms不等于无流量，可能因为前台已覆盖、属性冲突、品牌风险，或尚未通过目标ASIN严格相关性验证。`);
  const apiHeaders = [
    "产品线", "父ASIN", "ASIN", "SKU", "品类", "API结果", "关键词", "中文", "月搜索量", "月购买量", "购买率", "流量占比",
    "Badges", "自然排名", "广告排名", "搜索量排名", "商品数", "供需比", "PPC竞价", "历史严格状态", "最终使用完整短语", "准入判断",
  ];
  apiSheet.getRange("A4:V4").values = [apiHeaders];
  const apiRows = [];
  for (const item of rows) {
    const apiItems = apiByAsin.get(item.asin)?.result?.data?.items || [];
    if (!apiItems.length) {
      apiRows.push([line, item.parentAsin, item.asin, item.sku, item.category, "0词", "", "", null, null, null, null, "", "", "", null, null, null, null, "", "", "保留0词结果；按历史严格相关性与同父体同品类边界处理"]);
      continue;
    }
      const generated = generatedByAsin.get(item.asin);
    for (const apiItem of apiItems) {
      const phrase = cleanPhrase(apiItem.keyword);
      const matrix = item.historicalMatrix.find((row) => cleanPhrase(row.keyword) === phrase);
      const excluded = excludedReason(item, phrase);
      const conflict = typeConflict(phrase, item);
      const contribution = generated.contributions.find((row) => cleanPhrase(row.phrase) === phrase);
      const used = contribution?.keptPhrases?.join("；") || "";
      let decision = "证据层保留；未自动写入，需目标ASIN严格相关性验证";
      if (excluded) decision = `剔除：${excluded}`;
      else if (conflict) decision = `剔除：${conflict}`;
      else if (used && generated.finalSearchTerms) decision = "准入：完整短语未被前台完整覆盖，整条写入";
      else if (contribution?.coveredPhrases?.length) decision = "排除：完整短语已被某个前台模块连续覆盖";
      else if (matrix && eligibleMatrixRow(matrix)) decision = "合格但受249字节与候选优先级限制";
      apiRows.push([
        line, item.parentAsin, item.asin, item.sku, item.category, "exact", apiItem.keyword, apiItem.keywordCn || "", apiItem.searches, apiItem.purchases,
        apiItem.purchaseRate, apiItem.trafficPercentage, (apiItem.badges || []).join(", "), naturalRank(apiItem), adRank(apiItem), apiItem.searchesRank,
        apiItem.products, apiItem.supplyDemandRatio, apiItem.bid, matrix ? (eligibleMatrixRow(matrix) ? matrix.category || "严格相关" : `证据层：${matrix.category || matrix.risk || matrix.action}`) : "未进入历史严格矩阵",
        used, decision,
      ]);
    }
  }
  if (apiRows.length) apiSheet.getRangeByIndexes(4, 0, apiRows.length, apiHeaders.length).values = apiRows;
  styleHeader(apiSheet.getRange("A4:V4"));
  styleBody(apiSheet.getRange(`A5:V${4 + apiRows.length}`));
  apiSheet.getRange(`I5:J${4 + apiRows.length}`).format.numberFormat = "#,##0";
  apiSheet.getRange(`K5:L${4 + apiRows.length}`).format.numberFormat = "0.0%";
  apiSheet.getRange(`P5:Q${4 + apiRows.length}`).format.numberFormat = "#,##0";
  apiSheet.getRange(`R5:S${4 + apiRows.length}`).format.numberFormat = "0.00";
  apiSheet.getRange(`V5:V${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "准入", format: { fill: colors.greenLight, font: { color: "#1E5B3A", bold: true } } });
  apiSheet.getRange(`V5:V${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "剔除", format: { fill: colors.redLight, font: { color: "#9B2C2C", bold: true } } });
  apiSheet.getRange(`V5:V${4 + apiRows.length}`).conditionalFormats.add("containsText", { text: "0词", format: { fill: colors.yellowLight, font: { color: "#7A5700", bold: true } } });
  apiSheet.freezePanes.freezeRows(4);
  apiSheet.freezePanes.freezeColumns(5);
  const apiWidths = [16, 14, 14, 12, 20, 10, 34, 18, 12, 12, 11, 11, 22, 12, 12, 14, 12, 11, 11, 30, 22, 42];
  apiWidths.forEach((width, index) => { apiSheet.getRangeByIndexes(0, index, 1, 1).format.columnWidth = width; });
  apiSheet.getRange("A1:V1").format.rowHeight = 30;
  apiSheet.getRange("A2:V2").format.rowHeight = 42;
  apiSheet.getRange("A4:V4").format.rowHeight = 36;
  apiSheet.getRange(`A5:V${4 + apiRows.length}`).format.rowHeight = 34;

  const rulesSheet = workbook.worksheets.add("规则与汇总");
  rulesSheet.showGridLines = false;
  titleBand(rulesSheet, "A1:F1", `${line} Search Terms 规则与数据汇总`, "规则目标是补充合格的完整搜索短语，不追求填满249字符。流量与成交证据决定候选优先级，产品事实、完整短语覆盖和字符预算共同决定最终能否进入。" );
  const withKeywords = rows.filter((item) => (apiByAsin.get(item.asin)?.result?.data?.items || []).length > 0).length;
  const zero = rows.length - withKeywords;
  const pass = rows.filter((item) => item.generated.validation.startsWith("PASS")).length;
  const avgBytes = rows.reduce((sum, item) => sum + item.generated.bytes, 0) / Math.max(rows.length, 1);
  rulesSheet.getRange("A4:F4").values = [["ASIN数", "API有词", "API零词", "PASS", "平均字符/字节", "查询口径"]];
  rulesSheet.getRange("A5:F5").values = [[rows.length, withKeywords, zero, pass, avgBytes, `US / nearly / ${queryDate}`]];
  styleHeader(rulesSheet.getRange("A4:F4"));
  styleBody(rulesSheet.getRange("A5:F5"));
  rulesSheet.getRange("E5").format.numberFormat = "0.0";
  rulesSheet.getRange("A8:B8").values = [["规则层级", "执行说明"]];
  const ruleRows = [
    ["1 产品事实边界", "先核对端子类型、线规、孔径、颜色、公母、数量、材质和套装内容。父体切换产生的错误规格词即使有流量也剔除。"],
    ["2 流量与成交证据", "候选词来自SellerSprite目标ASIN流量词、历史严格相关性矩阵及自身广告Top10。广告词可作为购买语言，但不能仅因有订单就称为流量词。"],
    ["3 完整短语去重", "仅统一大小写、标点和多余空格。只有候选短语整体已在Title、Item Highlights、某一条Bullet或Product Description中连续出现时才排除。"],
    ["4 不按词根判重", "部分单词重合不构成重复。前台有wire connectors时，marine wire connectors仍可整条保留；wire connectors与wiring connectors也按不同短语处理。"],
    ["5 父体借词", "API返回0词或候选不足时，只允许同父体、同品类且通过目标子体属性校验的完整短语进入；不同端子类型、颜色、线规、公母和数量不得互借。"],
    ["6 后台格式", "候选短语使用小写ASCII，以空格连接多条完整短语；不写品牌、竞品商标、ASIN、主观促销词和标点；最长249字节。"],
    ["7 精确短语去重", "候选池中规范化后完全相同的短语只保留一次；不得因为单词重复、单复数、wire/wiring或electric/electrical而删除或改写其他短语。"],
    ["8 字符策略", "按候选优先级把整条短语放入249字节预算；放不下则跳过整条短语，禁止删掉其中单词后再塞入。"],
  ];
  rulesSheet.getRange("A9:B16").values = ruleRows;
  styleHeader(rulesSheet.getRange("A8:B8"));
  styleBody(rulesSheet.getRange("A9:B16"));
  rulesSheet.getRange("A19:B19").values = [["数据来源", "说明"]];
  rulesSheet.getRange("A20:B23").values = [
    ["当前Listing", rows[0]?.sourceWorkbook || ""],
    ["广告Top10", "产品listing优化_各ASIN十大核心用户搜索词.xlsx"],
    ["历史卖家精灵严格矩阵", "各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx"],
    ["卖家精灵API", `SellerSprite MCP traffic_keyword；US；nearly；查询日期${queryDate}`],
  ];
  styleHeader(rulesSheet.getRange("A19:B19"));
  styleBody(rulesSheet.getRange("A20:B23"));
  rulesSheet.getRange("A1:F1").format.rowHeight = 30;
  rulesSheet.getRange("A2:F2").format.rowHeight = 42;
  rulesSheet.getRange("A:A").format.columnWidth = 24;
  rulesSheet.getRange("B:B").format.columnWidth = 96;
  rulesSheet.getRange("C:F").format.columnWidth = 18;
  rulesSheet.getRange("A9:B16").format.rowHeight = 56;
  rulesSheet.getRange("A20:B23").format.rowHeight = 38;
  rulesSheet.freezePanes.freezeRows(4);

  const config = lineConfig[line];
  const outputDir = `${outputRoot}/${config.folder}`;
  const outputPath = `${outputDir}/${config.file}`;
  await fs.mkdir(outputDir, { recursive: true });
  const file = await SpreadsheetFile.exportXlsx(workbook);
  await file.save(outputPath);

  const errors = await workbook.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
    options: { useRegex: true, maxResults: 300 },
    summary: `${line} formula error scan`,
  });
  const keyInspect = await workbook.inspect({
    kind: "table",
    range: `Search Terms!A1:S${Math.min(4 + rows.length, 12)}`,
    include: "values,formulas",
    tableMaxRows: 12,
    tableMaxCols: 19,
    maxChars: 12000,
  });
  await fs.writeFile(`${outputPath}.inspect.json`, JSON.stringify({ errors: errors.ndjson, keyInspect: keyInspect.ndjson }, null, 2), "utf8");
  return { outputPath, rows: rows.length, withKeywords, zero, pass, avgBytes, apiRows: apiRows.length };
}

const summaries = [];
for (const line of Object.keys(lineConfig)) {
  summaries.push(await buildWorkbook(line, results.filter((item) => item.line === line)));
}

await fs.writeFile(`${baseDir}/tmp_rack_screws/three_line_search_terms_generated.json`, JSON.stringify(results.map((item) => ({
  line: item.line,
  parentAsin: item.parentAsin,
  asin: item.asin,
  sku: item.sku,
  category: item.category,
  finalSearchTerms: item.generated.finalSearchTerms,
  bytes: item.generated.bytes,
  apiStatus: item.generated.apiStatus,
  evidenceStatus: item.generated.evidenceStatus,
  validation: item.generated.validation,
  usedPhrases: item.generated.usedPhrases,
})), null, 2), "utf8");

console.log(JSON.stringify({ summaries }, null, 2));
