'use strict';

// Shared factual report model. No IP, cost, demand or investment claim from a template.
function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
}
function finite(value) { return typeof value === 'number' && Number.isFinite(value); }
function nonnegative(value, field) {
  if (value == null || value === '') return null;
  if (!finite(value) || value < 0) throw new Error('Invalid non-negative number: ' + field);
  return value;
}
function normalizeGroups(input) {
  if (!Array.isArray(input)) throw new Error('allGroups must be an array');
  const parents = new Map(), childParents = new Map();
  for (const source of input) {
    const parent = String(source.parent || source.parentAsin || '').trim().toUpperCase();
    if (!/^[A-Z0-9]{10}$/.test(parent)) throw new Error('Invalid parent ASIN');
    const g = parents.get(parent) || {...source, parent, children: []};
    const sales = nonnegative(source.parentUnits, 'parentUnits');
    const revenue = nonnegative(source.parentRevenue, 'parentRevenue');
    if (parents.has(parent)) {
      if (g.brand && source.brand && g.brand.trim().toLowerCase() !== source.brand.trim().toLowerCase())
        throw new Error('Conflicting brands for parent ' + parent);
      // Repeated parent estimates are not independent sales. Different estimates require an explicit snapshot choice.
      if (g.parentUnits != null && sales != null && g.parentUnits !== sales)
        throw new Error('Conflicting parent sales for ' + parent + '; choose one snapshot');
      if (g.parentRevenue != null && revenue != null && g.parentRevenue !== revenue)
        throw new Error('Conflicting parent revenue for ' + parent + '; choose one snapshot');
    }
    g.parentUnits = g.parentUnits ?? sales;
    g.parentRevenue = g.parentRevenue ?? revenue;
    g.brand = g.brand || source.brand || '';
    const known = new Map(g.children.map(c => [c.asin, c]));
    for (const child of source.children || []) {
      const asin = String(child.asin || '').trim().toUpperCase();
      if (!/^[A-Z0-9]{10}$/.test(asin)) throw new Error('Invalid child ASIN');
      if (childParents.has(asin) && childParents.get(asin) !== parent)
        throw new Error('Child assigned to multiple parents: ' + asin);
      childParents.set(asin, parent);
      const old = known.get(asin);
      if (old) {
        for (const key of ['units', 'sales', 'price', 'fba']) {
          if (old[key] != null && child[key] != null && old[key] !== child[key])
            throw new Error('Conflicting child snapshot: ' + asin + ' ' + key);
        }
        known.set(asin, {...child, ...Object.fromEntries(Object.entries(old).filter(([,v]) => v != null))});
      } else known.set(asin, {...child, asin});
    }
    g.children = [...known.values()];
    parents.set(parent, g);
  }
  const canonicalBrands = new Map();
  for (const group of parents.values()) {
    const brand = String(group.brand || '').trim();
    const key = brand.toLowerCase();
    if (key && !canonicalBrands.has(key)) canonicalBrands.set(key, brand);
    group.brand = canonicalBrands.get(key) || '';
  }
  return [...parents.values()].sort((a,b) => (b.parentUnits ?? -1) - (a.parentUnits ?? -1));
}
function marketMetrics(groups) {
  const brands = new Map();
  let totalUnits = 0, missingSales = 0, unknownBrandUnits = 0;
  for (const g of groups) {
    const units = nonnegative(g.parentUnits, 'parentUnits');
    if (units == null) { missingSales++; continue; }
    totalUnits += units;
    const brand = String(g.brand || '').trim();
    if (!brand) { unknownBrandUnits += units; continue; }
    const key = brand.toLowerCase();
    const record = brands.get(key) || {brand, units: 0, parents: 0};
    record.units += units; record.parents++; brands.set(key, record);
  }
  const sortedBrands = [...brands.values()].sort((a,b) => b.units-a.units);
  const complete = totalUnits > 0 && missingSales === 0 && unknownBrandUnits === 0;
  const ratio = n => complete ? sortedBrands.slice(0,n).reduce((s,b) => s+b.units,0)/totalUnits*100 : null;
  return {totalUnits, missingSales, unknownBrandUnits, brands: sortedBrands, cr3: ratio(3), cr10: ratio(10), complete};
}
function marketConclusion(metrics) {
  if (!metrics.complete) return '样本销量或品牌信息不足，品牌集中度待核实；不能据此判断进入机会。';
  const describe = metrics.cr3 >= 70 ? '样本销量主要集中在头部品牌' : metrics.cr3 >= 40 ? '样本存在一定头部品牌集中' : '样本头部品牌份额较低';
  return describe + '（品牌CR3=' + metrics.cr3.toFixed(1) + '%，CR10=' + metrics.cr10.toFixed(1) + '%）。这是当前竞品样本的描述性分档；全类目覆盖、竞争壁垒与进入风险需另行取证。';
}
function entrySummary() {
  return '暂不计算综合进入评分：供应商报价、广告后经济性、差异化实测、知识产权及准入证据需分别验证；市场集中度不能替代这些门槛。';
}
function buildEntryScores(groups) {
  const m = marketMetrics(groups);
  return [
    ['样本规模', '已观测', 0, groups.length + '个父体；已知父体月销量合计' + m.totalUnits + '件。缺失销量父体' + m.missingSales + '个；不能外推全市场规模。'],
    ['品牌集中度', m.complete ? 'CR3 ' + m.cr3.toFixed(1) + '%' : '待核实', 0, marketConclusion(m)],
    ['供应链可行性', '待验证', 0, '需要同规格有效报价、MOQ、交期与样品结果。'],
    ['利润与广告承受力', '待测算', 0, '使用amazon-product-economics；报告中旧配置数值只作估算情景。'],
    ['差异化需求', '待验证', 0, '复用现有VOC证据、需求验证与产品任务测试，不能凭评论数确认。'],
    ['知识产权与准入', '待核实', 0, '需要目标站点、设计版本与有日期的检索/合规证据，不能推断无专利壁垒。'],
  ];
}
function resolveAsOf(config, data = {}) {
  const value = data.asOfDate || config.asOfDate || new Date().toISOString().slice(0,10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || Number.isNaN(Date.parse(value)) || new Date(value).toISOString().slice(0,10) !== value) throw new Error('Invalid asOfDate; use YYYY-MM-DD');
  return value;
}
function monthsSince(listingDate, asOfDate) {
  const value = String(listingDate || '').trim().replace(/[/.]/g, '-');
  if (!/^\d{4}-\d{1,2}-\d{1,2}$/.test(value)) return null;
  const date = new Date(value + 'T00:00:00Z'), asOf = new Date(asOfDate + 'T00:00:00Z');
  if (!Number.isFinite(date.getTime()) || date > asOf) return null;
  const [year,month,day] = value.split('-').map(Number);
  if (date.getUTCFullYear() !== year || date.getUTCMonth()+1 !== month || date.getUTCDate() !== day) return null;
  return (asOf-date) / (86400000 * 30.4375);
}
function selectNewProducts(groups, filter = {}, asOfDate) {
  return groups.filter(g => {
    const age = monthsSince(g.listingDate, asOfDate);
    return age != null && age <= (filter.maxAgeMonths ?? 12) && (g.parentUnits ?? 0) >= (filter.minUnits ?? 100);
  });
}
function normalizeSkuPlan(plan) {
  const flatById = new Map();
  for (const item of plan.flat || []) {
    if (!item.sku || flatById.has(item.sku)) throw new Error('Missing or duplicate flat SKU');
    flatById.set(item.sku, item);
  }
  const seen = new Set(), flat = [];
  const parents = (plan.parents || []).map(p => ({...p, children: (p.children || []).map(c => {
    if (!c.sku || seen.has(c.sku)) throw new Error('Missing or duplicate SKU in parent plans');
    seen.add(c.sku);
    const item = {...c, ...(flatById.get(c.sku) || {})};
    for (const key of ['price', 'cost', 'fba', 'ship', 'platformFee', 'returnLoss', 'storageFee', 'estSales'])
      nonnegative(item[key], key);
    const required = ['price', 'cost', 'fba', 'ship', 'platformFee', 'returnLoss', 'storageFee'];
    const complete = required.every(k => finite(item[k]));
    item.profit = complete ? item.price - item.cost - item.fba - item.ship - item.platformFee - item.returnLoss - item.storageFee : null;
    item.margin = complete && item.price > 0 ? item.profit/item.price : null;
    item.evidenceStatus = item.evidenceStatus || 'estimated';
    flat.push(item);
    return item;
  })}));
  for (const sku of flatById.keys()) if (!seen.has(sku)) throw new Error('Orphan flat SKU: ' + sku);
  return {parents, flat};
}
function weightedSkuMetrics(flat) {
  if (!flat.length || flat.some(s => !finite(s.estSales) || !finite(s.price) || !finite(s.profit)))
    return {price: null, profit: null, margin: null};
  const units = flat.reduce((n,s) => n+s.estSales,0);
  const revenue = flat.reduce((n,s) => n+s.price*s.estSales,0);
  const profit = flat.reduce((n,s) => n+s.profit*s.estSales,0);
  return {price: units > 0 ? revenue/units : null, profit: units > 0 ? profit/units : null,
    margin: revenue > 0 ? profit/revenue : null};
}
function buildTypeRows(groups) {
  const total = groups.reduce((n,g) => n+(g.parentUnits || 0),0), types = new Map();
  for (const g of groups) {
    const label = g.subType || '未分类';
    const item = types.get(label) || {parents:0,units:0,brands:new Set(),prices:[]};
    item.parents++;item.units += g.parentUnits || 0;
    if (g.brand) item.brands.add(g.brand);
    if (finite(g.price) && g.price>0) item.prices.push(g.price);
    types.set(label,item);
  }
  return [...types].sort((a,b)=>b[1].units-a[1].units).map(([type,d])=>({type,count:d.brands.size,
    brands:[...d.brands].slice(0,3).join(', '),priceRange:d.prices.length ? '$'+Math.min(...d.prices).toFixed(2)+'-$'+Math.max(...d.prices).toFixed(2) : '未知',
    share:total>0 ? (d.units/total*100).toFixed(1)+'%' : '待核实',feature:d.parents+'个样本父体；标题规则分类需复核'}));
}
module.exports = {escapeHtml, normalizeGroups, marketMetrics, marketConclusion, buildEntryScores,
  entrySummary, resolveAsOf, monthsSince, selectNewProducts, normalizeSkuPlan, weightedSkuMetrics,buildTypeRows};
