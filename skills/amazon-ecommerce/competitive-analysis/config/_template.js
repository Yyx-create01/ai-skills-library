'use strict';
// Generic factory: generated product configs serialize data, never interpolate executable text.
module.exports = function makeConfig({productKey, name, seedKeyword}) {
  if (!/^[a-z][a-z0-9_]{0,63}$/.test(productKey)) throw new Error('Invalid product key');
  const H = require('../engine/helpers');
  const columns = [
    {header:'#',width:4,type:'seq'}, {header:'主图',width:8,type:'image'},
    {header:'品牌',width:12,type:'brand'}, {header:'子ASIN',width:14,type:'asinLink'},
    {header:'变体名称',width:24,render:r=>r.name || r.sku || '-'},
    {header:'价格',width:10,render:r=>H.$P(r.price)},
    {header:'父体月销',width:10,type:'parentUnits'},
    {header:'子体月销',width:10,render:r=>r.units ?? '未知'},
    {header:'子体月销额',width:12,render:r=>H.$P(r.sales)},
    {header:'上架日期',width:12,render:r=>r.date || '-'},
    {header:'BSR',width:14,type:'bsr'},
    {header:'FBA',width:10,render:r=>H.$P(r.fba)},
    {header:'正面摘要',width:20,type:'reviewGood'}, {header:'负面摘要',width:20,type:'reviewBad'},
  ];
  return {
    name, productKey, outputName: name + ' 竞品调研报告', rate: 1,
    reportDesc: '本次导入的竞品样本；范围与日期以来源记录为准',
    data: {allGroupsFile:'all_groups_data_'+productKey+'.json',reviewFile:'review_summaries_'+productKey+'.json',
      asinKeywordsFile:'asin_keywords_'+productKey+'.json',keywordDataFile:'keyword_data_'+productKey+'.json',cacheDir:'img_cache_'+productKey},
    helpers: {classifyGroup:()=> '未分类',classifyType:()=> '未分类'},
    buildColumns:()=>columns,buildEntryScores:H.buildEntryScores,buildSkuPlans:()=>({parents:[],flat:[]}),
    buildCompetitorComparison:groups=>groups.slice(0,5).map(g=>({brand:g.brand,units:g.parentUnits,ratings:g.ratings,
      reviewLevel:'待核实',weakness:'需要原文与实测证据',counter:'按任务验证后决定'})),
    buildTypeRows:()=>[], getNewProductStrategy:()=> '单次快照不能证明起量策略',
    getNewProductInsight:()=> '需要历史趋势与任务证据', newProductFilter:{minUnits:100,maxAgeMonths:12},
    section1:{title:'市场样本概览',intro:'本次导入样本'},section6:{phases:[]},
    keywordSummaryTemplate:kw=>kw.length+'条关键词记录；来源、周期及指标口径需逐项核实',
    seedKeyword: seedKeyword || name, keywordList:[],marketKeywordMeta:{},
  };
};
