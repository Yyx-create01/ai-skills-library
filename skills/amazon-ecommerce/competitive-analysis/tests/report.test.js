'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs'), path = require('path'), os = require('os'), vm = require('vm');
const ExcelJS = require('exceljs');
const A = require('../engine/analysis');
const parser = require('../build_data');
const {generateHTML, loadData} = require('../engine/gen_html');
const {buildExcel} = require('../engine/gen_excel');
const {parseRpc,getEndpoint} = require('../mcp_helper');

function row(values) { return {cellCount:values.length,getCell:n=>({value:values[n-1] ?? null})}; }
function group(parent,brand,units,children=[]) {
  return {parent,brand,parentUnits:units,parentRevenue:units*15,title:'Synthetic product',price:15,
    rating:4.2,ratings:20,listingDate:'2026-10-01',children};
}
const groups = [
  group('P000000001','ALPHA',600,[{asin:'C000000001',name:'Synthetic 2 pcs',price:15,units:400,sales:6000,fba:3,date:'2026-10-01'}]),
  group('P000000002','alpha',300,[{asin:'C000000002',name:'Synthetic 3 pcs',price:25,units:100,sales:2500,fba:4,date:'2026-10-01'}]),
  group('P000000003','BETA',70,[{asin:'C000000003',name:'Synthetic product',price:10,units:70,sales:700,fba:3,date:'2026-10-01'}]),
  group('P000000004','GAMMA',30,[{asin:'C000000004',name:'Synthetic product',price:12,units:30,sales:360,fba:3,date:'2026-10-01'}]),
];

test('Header recognition is independent of parent/child and BSR order',()=>{
  const cols=parser.detectColumns(row(['父ASIN','ASIN','Sub Category','Sub BSR','Main BSR','Category','月销量(父体)','子体月销量']));
  assert.deepEqual(cols,{parentAsin:1,asin:2,subCategory:3,subBsr:4,mainBsr:5,categoryPath:6,monthlySales:7,childSales:8});
  assert.throws(()=>parser.detectColumns(row(['ASIN','ASIN码'])),/Duplicate/);
});
test('Optional columns do not access cell zero; malformed ASIN stops',()=>{
  const parsed=parser.parseRow(row(['C000000001']),{asin:1});
  assert.equal(parsed.sku,'');
  assert.throws(()=>parser.parseRow(row(['bad']),{asin:1}),/Invalid child/);
});
test('Shared parents and repeated child rows do not inflate sales',()=>{
  const result=A.normalizeGroups([groups[0],groups[0],groups[1]]);
  assert.equal(result.length,2);assert.equal(result[0].children.length,1);
  assert.equal(A.marketMetrics(result).totalUnits,900);
});
test('Conflicting snapshots and cross-parent children require explicit resolution',()=>{
  assert.throws(()=>A.normalizeGroups([groups[0],{...groups[0],parentUnits:5}]),/Conflicting/);
  assert.throws(()=>A.normalizeGroups([groups[0],{...groups[1],children:groups[0].children}]),/multiple parents/);
});
test('CR3 aggregates brands instead of counting largest parent rows',()=>{
  const m=A.marketMetrics(A.normalizeGroups(groups));
  assert.equal(m.brands.length,3);assert.equal(m.brands[0].units,900);assert.equal(m.cr3,100);
  assert.match(A.marketConclusion(m),/主要集中/);
  assert.doesNotMatch(A.marketConclusion(m),/极度分散|低风险/);
});
test('Unknown brand or sales stays unverified; zero-volume set has no concentration',()=>{
  assert.equal(A.marketMetrics([{parentUnits:2,brand:''}]).cr3,null);
  assert.equal(A.marketMetrics([{parentUnits:null,brand:'x'}]).cr3,null);
  assert.equal(A.marketMetrics([{parentUnits:0,brand:'x'}]).cr3,null);
});
test('New product window uses an explicit as-of date and excludes future listings',()=>{
  const items=[{listingDate:'2026-11-01',parentUnits:200},{listingDate:'2026-12-01',parentUnits:300},{listingDate:'2024-01-01',parentUnits:1000}];
  assert.equal(A.selectNewProducts(items,{minUnits:100,maxAgeMonths:12},'2026-11-18').length,1);
  assert.equal(A.monthsSince('not-a-date','2026-11-18'),null);
  assert.equal(A.monthsSince('2026-02-30','2026-11-18'),null);
  assert.throws(()=>A.resolveAsOf({asOfDate:'2026-02-30'}),/Invalid/);
});
test('Weighted price and margin use volumes and revenue; unknown profit remains unknown',()=>{
  const m=A.weightedSkuMetrics([{price:10,profit:2,estSales:90},{price:100,profit:50,estSales:10}]);
  assert.equal(m.price,19);assert.equal(m.profit,6.8);assert.equal(m.margin,680/1900);
  assert.equal(A.weightedSkuMetrics([{price:1,profit:null,estSales:1}]).profit,null);
});
test('SKU detail model joins computed fields and does not trust stale profit',()=>{
  const p=A.normalizeSkuPlan({parents:[{children:[{sku:'x',price:20,cost:4}]}],flat:[{sku:'x',fba:3,ship:1,platformFee:3,returnLoss:1,storageFee:1,profit:999,estSales:5}]});
  assert.equal(p.parents[0].children[0].fba,3);assert.equal(p.parents[0].children[0].profit,7);
  assert.equal(p.flat[0],p.parents[0].children[0]);
  assert.throws(()=>A.normalizeSkuPlan({parents:[{children:[{sku:'x'},{sku:'x'}]}]}),/duplicate/);
});
test('MCP parser accepts JSON and SSE, rejects tool/HTTP errors without echoing body',()=>{
  const rpc={jsonrpc:'2.0',id:'1',result:{content:[{type:'text',text:'{"items":[]}'}]}};
  assert.deepEqual(parseRpc(JSON.stringify(rpc),200,'1'),{items:[]});
  assert.deepEqual(parseRpc(':keepalive\n\ndata: '+JSON.stringify(rpc)+'\n\n',200,'1'),{items:[]});
  assert.throws(()=>parseRpc('PRIVATE_BODY',401,'1'),e=>e.message==='MCP HTTP 401');
  assert.throws(()=>parseRpc(JSON.stringify({id:'1',result:{isError:true}}),200,'1'),/failure/);
  assert.throws(()=>parseRpc(JSON.stringify({id:'2',result:{}}),200,'1'),/mismatched/);
  assert.throws(()=>getEndpoint({}),/Missing/);
  assert.throws(()=>getEndpoint({SELLERSPRITE_MCP_URL:'http://localhost',SELLERSPRITE_SECRET_KEY:'dummy'}),/HTTPS/);
});
test('Missing optional sources are visible and unknown FBA is never estimated by price',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'competitive-offline-'));
  const factory=require('../config/_template');const cfg=factory({productKey:'test',name:'Test'});
  fs.writeFileSync(path.join(dir,cfg.data.allGroupsFile),JSON.stringify([{...groups[0],children:[{...groups[0].children[0],fba:null}]}]));
  const data=loadData(cfg,dir);assert.equal(data.allGroups[0].children[0].fba,null);
  assert.equal(data.dataStatuses.reviewFile,'missing');assert.equal(data.dataStatuses.keywordDataFile,'missing');
});
test('Generated reports for every existing config share real computed profit and valid client code',async()=>{
  const out=process.env.REPORT_TEST_OUTPUT || path.join(os.tmpdir(),'competitive-report-tests');fs.mkdirSync(out,{recursive:true});
  for (const key of ['ear_clamp_pliers','hose_clamp_pliers','nylon_spade_connectors']) {
    const cfg=require('../config/'+key);
    const data={allGroups:structuredClone(groups),reviewSummaries:{},asinKeywords:{},keywordData:[],asOfDate:'2026-11-18',dataStatuses:{reviewFile:'missing',keywordDataFile:'failed',bsr:'not_run'}};
    const html=generateHTML(cfg,data,{});
    assert.doesNotMatch(html,/综合进入性评分 7\.3|高进入性 · 低风险|启动资金约|Unexpected|NaN|Infinity/);
    assert.match(html,/品牌CR3=100\.0%/);assert.match(html,/keywordDataFile=failed/);
    const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert.equal(scripts.length,1);
    new vm.Script(scripts[0][1]);
    // Exercise real generated filtering with an intentionally tiny DOM surface.
    const rows=groups.map(g=>({dataset:{parent:g.parent,brand:g.brand,price:'15',parentunits:String(g.parentUnits),childunits:'100',sales:'1500',date:'2026-10-01'},style:{}}));
    const context={window:{addEventListener(){}},document:{querySelectorAll:sel=>sel.includes('tbody')?rows:[],querySelector:()=>null,getElementById:()=>null},Map,Set,Array,Number};
    vm.runInNewContext(scripts[0][1],context);context.window.filterByBrand('ALPHA');
    assert.equal(rows[0].style.display,'');assert.equal(rows[1].style.display,'none');context.window.resetFilters();assert.ok(rows.every(r=>r.style.display===''));
    const htmlPath=path.join(out,key+'.html');fs.writeFileSync(htmlPath,html);
    const xlsxPath=path.join(out,key+'.xlsx');await buildExcel(cfg,data,{},xlsxPath);
    const workbook=new ExcelJS.Workbook();await workbook.xlsx.readFile(xlsxPath);
    const ws=workbook.getWorksheet('7-建议组套与利润模型') || workbook.worksheets.find(w=>w.name.startsWith('7-'));
    const model=A.normalizeSkuPlan(cfg.buildSkuPlans());
    assert.equal(Number(ws.getCell(3,13).value),Number(model.flat[0].fba.toFixed(2)));
    assert.equal(Number(ws.getCell(3,18).value),Number(model.flat[0].profit.toFixed(2)));
    assert.equal(ws.getCell(3,21).value,'待测算');assert.ok(workbook.getWorksheet('8-来源与口径'));
  }
});
test('Generic empty model and untrusted product text produce a usable escaped report',()=>{
  const cfg=require('../config/_template')({productKey:'test',name:'Test'});
  const data={allGroups:[{...groups[0],brand:'<img src=x onerror="alert(1)">'}],reviewSummaries:{},asinKeywords:{},keywordData:[],asOfDate:'2026-11-18'};
  const html=generateHTML(cfg,data,{});assert.doesNotMatch(html,/<img src=x/);assert.match(html,/&lt;img/);
  assert.doesNotMatch(html,/NaN|Infinity/);
  const empty=generateHTML(cfg,{...data,allGroups:[]},{});assert.doesNotMatch(empty,/NaN|Infinity/);
});
test('Unknown keyword bid and purchase rate render without fake zeros or crashes',async()=>{
  const cfg=require('../config/_template')({productKey:'test',name:'Test'});
  const data={allGroups:structuredClone(groups),reviewSummaries:{},asinKeywords:{},asOfDate:'2026-11-18',
    keywordData:[{keyword:'synthetic keyword',searches:null,purchases:null,purchaseRate:null,bid:null,abaRank:null,spr:null,cpr:null,competition:'待验证',topBrands:'-'}]};
  const html=generateHTML(cfg,data,{});assert.doesNotMatch(html,/NaN|Infinity/);assert.match(html,/待核实/);
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'keyword-null-')),out=path.join(dir,'report.xlsx');
  await buildExcel(cfg,data,{},out);
  const wb=new ExcelJS.Workbook();await wb.xlsx.readFile(out);
  assert.equal(wb.worksheets.find(w=>w.name.startsWith('3-')).getCell(3,7).value,'待核实');
});
test('New config names are safely serialized; shell metacharacters are not code',()=>{
  const {createMinimalConfig,parseArgs}=require('../run_all');
  assert.throws(()=>createMinimalConfig('../bad','x','y'),/Invalid/);
  const cfg=require('../config/_template')({productKey:'safe_test',name:"A ' quote $(literal)"});
  assert.equal(cfg.name,"A ' quote $(literal)");
  assert.throws(()=>parseArgs(['--unknown']),/Unknown/);
});
test('Offline CLI parses reordered Excel into a separate data directory and renders both formats',async()=>{
  const {execFileSync}=require('child_process');
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'competitive-cli-'));
  const app=path.join(temp,'app'),src=path.resolve(__dirname,'..');
  fs.cpSync(src,app,{recursive:true,filter:p=>!p.split(path.sep).some(s=>s==='node_modules'||s==='__pycache__')});
  const input=path.join(temp,'source data.xlsx'),dataDir=path.join(temp,'business data'),outDir=path.join(temp,'reports');
  const wb=new ExcelJS.Workbook(),ws=wb.addWorksheet('source');
  ws.addRows([['父ASIN','ASIN','品牌','月销量','子体月销量','价格','上架日期'],
    ['P000000001','C000000001','Synthetic',200,150,20,'2026-10-01']]);
  await wb.xlsx.writeFile(input);
  const env={...process.env,NODE_PATH:path.join(src,'node_modules')};
  execFileSync(process.execPath,[path.join(app,'run_all.js'),'--src',input,'--product','offline_fixture',
    '--name',"Synthetic ' $(literal)",'--data-dir',dataDir,'--out-dir',outDir,'--as-of','2026-11-18',
    '--skip-keywords','--skip-reviews','--skip-images'],{env,stdio:'pipe',timeout:30000});
  const parsed=JSON.parse(fs.readFileSync(path.join(dataDir,'all_groups_data_offline_fixture.json'),'utf8'));
  assert.equal(parsed[0].parent,'P000000001');assert.equal(parsed[0].children[0].asin,'C000000001');
  assert.ok(fs.readdirSync(outDir).some(x=>x.endsWith('.xlsx')));assert.ok(fs.readdirSync(outDir).some(x=>x.endsWith('.html')));
  const status=JSON.parse(fs.readFileSync(path.join(dataDir,'pipeline_status_offline_fixture.json'),'utf8'));
  assert.equal(status.reviewFile,'missing');assert.equal(status.keywordDataFile,'missing');
});
