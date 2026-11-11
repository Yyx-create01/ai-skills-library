import fs from "node:fs/promises";

const source = "C:/Users/Administrator/Desktop/项目文件/卖家精灵_ASIN流量词_原始数据.json";
const data = JSON.parse(await fs.readFile(source, "utf8"));
const wanted = new Set(["bullet wire connectors", "male and female wire connectors", "electrical connectors"]);

function walk(node, ancestors = [], path = []) {
  if (!node || typeof node !== "object") return;
  if (!Array.isArray(node) && wanted.has(node.keyword)) {
    const context = ancestors.slice(-5).map((x) => {
      if (Array.isArray(x)) return { type: "array", length: x.length };
      return Object.fromEntries(Object.entries(x).filter(([k, v]) => typeof v !== "object" && /asin|parent|sku|name|title/i.test(k)).slice(0, 10));
    });
    console.log(JSON.stringify({ keyword: node.keyword, searchesRank: node.searchesRank, trafficPercentage: node.trafficPercentage, path: path.slice(-5), context }, null, 2));
  }
  for (const [key, value] of Object.entries(node)) {
    if (value && typeof value === "object") walk(value, [...ancestors, node], [...path, key]);
  }
}

walk(data);
