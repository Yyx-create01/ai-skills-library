import {parseCanonicalXml} from './red-xml-read.mjs';
import {createHash} from 'node:crypto';
const hash=s=>createHash('sha256').update(s).digest('hex');
const q=JSON.stringify;
const assert=(v,m)=>{if(!v)throw Error(m);};
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\r','&#13;').replaceAll('\n','&#10;').replaceAll('\t','&#9;');
export const serializeXml=n=>`<${n.tag}${Object.entries(n.attrs).map(([k,v])=>` ${k}="${esc(v)}"`).join('')}${n.children.length?`>${n.children.map(serializeXml).join('')}</${n.tag}>`:'/>'}`;
const normalized=n=>({tag:n.tag,attrs:Object.fromEntries(Object.entries(n.attrs).sort(([a],[b])=>a.localeCompare(b))),children:n.children.map(normalized)});
export const canonicalXmlHash=xml=>hash(JSON.stringify(normalized(parseCanonicalXml(xml))));
const quoted='("(?:[^"\\\\]|\\\\.)*")';
const lineRx=new RegExp('^draft\\.select\\('+quoted+'\\)\\.(replaceWithXml|appendXml)\\('+quoted+'\\);$');
export function parseFrozenSelection(selection){
 const lines=selection.trim().split('\n');assert(lines.pop()==='draft.apply();','one_final_apply_required');
 const seen=new Set();return lines.map(line=>{const m=lineRx.exec(line);assert(m,'only_frozen_node_replacement_or_append_supported');
  const selector=JSON.parse(m[1]),action=m[2],fragment=JSON.parse(m[3]);
  const wrapper=parseCanonicalXml(`<draft><multi>${fragment}</multi></draft>`);assert(wrapper.children[0].children.length===1,'one_node_per_original_statement');
  const node=wrapper.children[0].children[0],id=node.attrs.id;assert(['subtitle','text'].includes(node.tag)&&/^[A-Za-z_][A-Za-z0-9_-]*$/.test(id)&&!seen.has(id),'unique_safe_text_id_required');seen.add(id);
  assert(action==='appendXml'?selector==='multi':selector==='#'+id,'exact_known_node_selector_required');
  assert(node.children.every(c=>['time','transform','content','keyword'].includes(c.tag)),'unsupported_child');
  const contents=node.children.filter(c=>c.tag==='content');assert(contents.length===1&&contents[0].children.length===1&&contents[0].children[0].tag==='sub','single_sub_required');
  return{selector,action,node};
 });
}
function applyRecords(currentXml,records){
 const root=parseCanonicalXml(currentXml),multi=root.children.filter(n=>n.tag==='multi');assert(multi.length===1,'one_multi_required');
 const ids=new Map();function visit(n,parent){if(n.attrs.id){assert(!ids.has(n.attrs.id),'duplicate_current_id');ids.set(n.attrs.id,{n,parent});}for(const c of n.children)visit(c,n);}visit(root,null);
 for(const r of records){if(r.action==='replaceWithXml'){const old=ids.get(r.node.attrs.id);assert(old&&old.parent,'replacement_current_id_required');old.parent.children[old.parent.children.indexOf(old.n)]=structuredClone(r.node);}else{assert(!ids.has(r.node.attrs.id),'append_existing_id_forbidden');multi[0].children.push(structuredClone(r.node));}}
 return serializeXml(root);
}
/** Offline text compaction only. Output requires the same original selection authorization.
 * No API/CLI/process invocation; only supported selectAll known-ID groups plus attr.
 */
export function compactSelection({selection,currentXml}){
 const original=parseFrozenSelection(selection),records=structuredClone(original),groups=new Map(),groupStatements=[];
 const originalTargetXml=applyRecords(currentXml,original);
 for(const r of records){for(const kind of ['host','sub']){
  const n=kind==='host'?r.node:r.node.children.find(c=>c.tag==='content').children[0];
  const props=Object.entries(n.attrs).filter(([k])=>k!==(kind==='host'?'id':'text'));
  if(!props.length)continue;const key=kind+q(props);
  if(!groups.has(key))groups.set(key,{kind,props,items:[]});groups.get(key).items.push({r,n});
 }}
 for(const g of groups.values()){
  // Each selection contains at most 64 exact IDs; never a prefix/class/tag catch-all.
  for(let i=0;i<g.items.length;i+=64){const items=g.items.slice(i,i+64),suffix=g.kind==='sub'?' > content > sub':'';
   const selector=items.map(({r})=>'#'+r.node.attrs.id+suffix).join(',');
   assert(Buffer.byteLength(selector)<=8192,'selector_size_limit');
   const statement=`draft.selectAll(${q(selector)})${g.props.map(([k,v])=>`.attr(${q(k)},${q(v)})`).join('')};`;
   const saved=items.reduce((sum,{n})=>sum+q(serializeXml(n)).length-q(serializeXml({...n,attrs:Object.fromEntries(Object.entries(n.attrs).filter(([k])=>!g.props.some(([p])=>p===k)))})).length,0);
   if(saved<=statement.length+1)continue;
   for(const {n}of items)for(const[k]of g.props)delete n.attrs[k];
   groupStatements.push({statement,items:items.map(x=>x.r.node.attrs.id),kind:g.kind,props:g.props});
  }
 }
 const base=records.map(r=>`draft.select(${q(r.selector)}).${r.action}(${q(serializeXml(r.node))});`);
 const compacted=[...base,...groupStatements.map(g=>g.statement),'draft.apply();'].join('\n');
 // Independently reconstruct final node attributes after grouped mutations.
 const recovered=structuredClone(records),map=new Map(recovered.map(r=>[r.node.attrs.id,r]));
 for(const g of groupStatements)for(const id of g.items){const r=map.get(id),n=g.kind==='host'?r.node:r.node.children.find(c=>c.tag==='content').children[0];for(const[k,v]of g.props)n.attrs[k]=v;}
 const compactedTargetXml=applyRecords(currentXml,recovered);
 assert(canonicalXmlHash(originalTargetXml)===canonicalXmlHash(compactedTargetXml),'compaction_changed_target');
 return{selection:compacted,originalTargetXml,compactedTargetXml,groups:groupStatements.map(({statement,...g})=>g),report:{schema:'selection-compaction/offline-v1',originalChars:selection.length,compactedChars:compacted.length,reduction:1-compacted.length/selection.length,originalBytes:Buffer.byteLength(selection),compactedBytes:Buffer.byteLength(compacted),canonicalTargetSha256:canonicalXmlHash(originalTargetXml),originalSelectionSha256:hash(selection),compactedSelectionSha256:hash(compacted),nodes:records.length,executed:false,visualVerified:false}};
}
