"""Regenerate the standalone reader from catalog.json; no network or dependencies."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
TEMPLATE=r'''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>亚马逊运营 · 统一知识库</title>
<style>
:root{--paper:#f4f5ef;--ink:#203d36;--muted:#64766c;--line:#d7dfd3;--orange:#bf673e}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.65 system-ui,"Microsoft YaHei",sans-serif}header{padding:30px 4vw 24px;background:#e6ecdf;border-bottom:1px solid var(--line)}.eyebrow{font-size:12px;letter-spacing:2px;color:var(--orange);font-weight:700}h1{font-size:32px;margin:6px 0}header p{margin:8px 0;max-width:940px}.stats{display:flex;gap:12px;flex-wrap:wrap;margin-top:18px}.stat{padding:8px 15px;background:#f9faf5;border-radius:6px}.stat b{font-size:23px;margin-right:6px}main{padding:24px 4vw}.filters{display:grid;grid-template-columns:2.1fr repeat(3,1fr);gap:10px;position:sticky;top:0;z-index:2;background:var(--paper);padding:10px 0}input,select,button{font:inherit;padding:10px 12px;border:1px solid #acbfb1;border-radius:5px;background:#fff;color:var(--ink)}input:focus,select:focus{outline:2px solid var(--orange)}.hint{color:var(--muted);font-size:13px}.result-count{margin:13px 0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}.card{background:#fff;border:1px solid var(--line);border-radius:7px;padding:19px;display:flex;flex-direction:column;align-items:start;min-height:235px}.meta{font-size:12px;color:var(--muted)}.card h2{font-size:18px;line-height:1.5;margin:9px 0}.card p{font-size:14px;margin:7px 0;color:#496357;white-space:pre-line}.tag{font-size:11px;padding:2px 6px;border:1px solid var(--line);border-radius:3px;display:inline-block;margin:3px 4px 3px 0}.card button{margin-top:auto;background:var(--ink);color:#fff;cursor:pointer;font-size:13px}.scope{padding:10px 13px;background:#faf1e7;border-left:3px solid var(--orange);margin:17px 0}dialog{width:min(1000px,95vw);max-height:91vh;border:1px solid var(--line);border-radius:9px;padding:25px;background:var(--paper)}dialog::backdrop{background:#152f28aa}.close{float:right;cursor:pointer}.detail-text{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.85 system-ui,"Microsoft YaHei",sans-serif;background:#fff;padding:22px;border-radius:5px}.details-meta{margin:12px 0;font-size:13px}a{color:#9c4c2b}footer{padding:30px 4vw;color:var(--muted);font-size:12px}@media(max-width:760px){.filters{grid-template-columns:1fr 1fr;position:static}.filters input{grid-column:1/-1}h1{font-size:26px}.grid{grid-template-columns:1fr}}
.filters>*{min-width:0;width:100%}.card{min-width:0;overflow-wrap:anywhere}.grid{grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr))}input,select{max-width:100%}
</style>
<header><div class="eyebrow">AMAZON OPERATIONS / KNOWLEDGE DESK</div><h1>亚马逊运营 · 统一知识库</h1><p>按经营任务找知识、读方法、选工具。保留 Hanna、Zach、Apollo 与书籍来源，条目打开即可阅读全文。</p><div id="stats" class="stats"></div></header>
<main><div class="filters"><input id="query" aria-label="搜索知识" placeholder="搜索：低曝光、ACoS、否词、卖点、选品…"><select id="scenario" aria-label="运营场景"><option value="">全部运营场景</option></select><select id="kind" aria-label="资料类型"><option value="">全部资料类型</option></select><select id="source" aria-label="知识来源"><option value="">全部知识来源</option></select></div><div class="hint">多个关键词用空格连接。按场景导航可关联不同来源；方法关联不代表可以直接替换。原文相对链接请通过“查看来源文件”打开。</div><div class="scope">知识、安装与验证分开记录。四组旧书籍方法已移除；真实业务案例仅在本机私有版出现。目录不会执行广告操作。</div><div id="result-count" class="result-count" aria-live="polite"></div><div id="results" class="grid"></div></main>
<dialog id="detail"><button id="close" class="close">关闭</button><div class="eyebrow" id="detail-kind"></div><h2 id="detail-title"></h2><div id="detail-meta" class="details-meta"></div><p><a id="detail-source" target="_blank" rel="noopener">查看来源文件 ↗</a></p><pre id="detail-content" class="detail-text"></pre><div id="related"></div></dialog>
<footer>更新：2026-11-24 · 资料按原来源约束使用。原视频、完整转写、账号密钥和真实业务数据不在GitHub交付范围内。</footer>
<script id="catalog-data" type="application/json">__DATA__</script>
<script>
'use strict';
const catalog=JSON.parse(document.getElementById('catalog-data').textContent),records=catalog.records;
const types={'method-card':'核心方法卡','amazon-skill':'正式亚马逊 Skill','unregistered-skill':'新增待登记入口','knowledge-resource':'精华 / 术语 / 来源','article-implementation-notes':'文章与实现核对','local-case-file':'本地业务文件（仅盘点）'};
const $=s=>document.getElementById(s),esc=s=>String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const aliases={'否词':['否词','否定','negative'],'低曝光':['低曝光','曝光不足','low-impression'],'自然单':['自然单','自然增量','organic'],'卖点':['卖点','功效','利益','benefit'],'广告位':['广告位','placement','位置'],'a+':['a+','aplus']};
$('stats').innerHTML=Object.entries(catalog.counts).map(([k,n])=>`<div class="stat"><b>${n}</b>${esc(types[k])}</div>`).join('');
for(const s of catalog.scenarios)$('scenario').insertAdjacentHTML('beforeend',`<option value="${s.id}">${esc(s.name)}</option>`);
for(const k of [...new Set(records.map(r=>r.kind))])$('kind').insertAdjacentHTML('beforeend',`<option value="${k}">${esc(types[k]||k)}</option>`);
for(const s of [...new Set(records.map(r=>r.source))].sort())$('source').insertAdjacentHTML('beforeend',`<option>${esc(s)}</option>`);
const searchable=new Map(records.map(r=>[r.id,[r.title,r.summary,r.id,r.source,r.kind,...(r.scenario_names||[]),r.content||''].join(' ').toLowerCase()]));
function filtered(){const q=$('query').value.trim().toLowerCase().split(/\s+/).filter(Boolean);return records.filter(r=>(!$('kind').value||r.kind===$('kind').value)&&(!$('source').value||r.source===$('source').value)&&(!$('scenario').value||r.scenarios.includes($('scenario').value))&&q.every(t=>(aliases[t]||[t]).some(v=>searchable.get(r.id).includes(v))));}
function render(){const rows=filtered();$('result-count').textContent=`找到 ${rows.length} 条 / 共 ${records.length} 条`;$('results').innerHTML=rows.map(r=>`<article class="card"><div class="meta">${esc(r.source)} · ${esc(types[r.kind])}</div><h2>${esc(r.title)}</h2><p>${esc(r.summary.slice(0,165))}${r.summary.length>165?'…':''}</p><div>${r.scenarios.slice(0,3).map(x=>`<span class="tag">${esc(catalog.scenarios.find(s=>s.id===x)?.name||x)}</span>`).join('')}</div><button data-id="${esc(r.id)}">阅读内容与使用边界</button></article>`).join('');}
function openRecord(id){const r=records.find(r=>r.id===id);if(!r)return;$('detail-kind').textContent=types[r.kind]+' / '+r.source;$('detail-title').textContent=r.title;$('detail-meta').textContent=(r.validation||'')+'；安装：'+(r.installed_status||'不适用')+'；真实业务效果：'+(r.business_verified?'来源另核':'本目录未验证');$('detail-source').href=r.source_url;$('detail-content').textContent=r.content||r.summary;$('related').innerHTML='<p>同场景关联入口（需另核输入与边界）</p>'+(r.relation_ids||[]).map(id=>{const t=records.find(x=>x.id===id);return t?`<p><button data-id="${esc(id)}">${esc(t.title)}</button></p>`:'';}).join('');if(!$('detail').open)$('detail').showModal();$('detail').scrollTop=0;location.hash=encodeURIComponent(id);}
document.addEventListener('click',e=>{const b=e.target.closest('[data-id]');if(b)openRecord(b.dataset.id)});
for(const id of ['query','kind','source','scenario'])$(id).addEventListener(id==='query'?'input':'change',render);
$('close').onclick=()=>{$('detail').close();history.replaceState(null,'',location.pathname+location.search)};
render();if(location.hash){try{openRecord(decodeURIComponent(location.hash.slice(1)))}catch{}}
</script></html>'''

def render(data):return TEMPLATE.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<',chr(92)+'u003c').replace('>',chr(92)+'u003e').replace('&',chr(92)+'u0026'))
def main():
    data=json.loads((ROOT/'catalog.json').read_text(encoding='utf-8'))
    (ROOT/'index.html').write_text(render(data),encoding='utf-8',newline='\n')
    private=ROOT/'private-cases.json'
    if private.exists():
        data['records']+=json.loads(private.read_text(encoding='utf-8'))['records']
        data['counts']['local-case-file']=sum(r['kind']=='local-case-file' for r in data['records'])
        (ROOT/'local-index.html').write_text(render(data),encoding='utf-8',newline='\n')
    print('Standalone knowledge readers generated')
if __name__=='__main__':main()
