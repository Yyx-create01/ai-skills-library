import {createHash} from 'node:crypto';
import {parseCanonicalXml} from './red-xml-read.mjs';

const hash=value=>createHash('sha256').update(typeof value==='string'?value:JSON.stringify(value)).digest('hex');
const fail=message=>{throw Error(message);};
const must=(value,message)=>{if(!value)fail(message);};
const stable=value=>Array.isArray(value)?value.map(stable):value&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(key=>[key,stable(value[key])])):value;
const walk=node=>[node,...node.children.flatMap(walk)];
const numeric=new Set(['start','duration','size','text_outline_width','text_shadow_alpha','text_shadow_smoothing','text_shadow_distance','text_shadow_angle']);
const boolean=new Set(['text_shadow','text_bold','text_italic','text_underline','bold']);
const color=/^#[0-9a-f]{6,8}$/iu;
const jsonString='"(?:[^"\\\\]|\\\\.)*"';
export const RED_SELECTION_BATCH_MAX_NODES=64;
export const RED_SELECTION_BATCH_MAX_CHARS=48000;

function parseFragment(fragment){
 const root=parseCanonicalXml(`<draft><main/><multi>${fragment}</multi></draft>`),multi=root.children.find(node=>node.tag==='multi');
 must(multi?.children.length===1,'red_batch_fragment_node_required');
 return multi.children[0];
}

function statementFragment(statement){
 const match=statement.match(/\.(?:replaceWithXml|appendXml)\((.+)\);$/u);
 must(match,'red_batch_mutation_statement_required');
 let fragment;try{fragment=JSON.parse(match[1]);}catch{fail('red_batch_fragment_json_required');}
 must(typeof fragment==='string'&&fragment.length,'red_batch_fragment_text_required');
 return fragment;
}

function statementMutation(statement){
 const match=statement.match(/\.(replaceWithXml|replaceChildrenXml|appendXml)\(/u);must(match,'red_batch_mutation_statement_required');
 return match[1]==='appendXml'?'append':'replace';
}

function expectedNode(fragment,mutation){
 const node=parseFragment(fragment),time=node.children.find(child=>child.tag==='time'),transform=node.children.find(child=>child.tag==='transform'),content=node.children.find(child=>child.tag==='content'),sub=content?.children.find(child=>child.tag==='sub');
 must(node.attrs.id&&time&&transform&&sub,'red_batch_expected_node_incomplete');
 return{id:node.attrs.id,mutation,tag:node.tag,hostAttrs:node.attrs,timeAttrs:time.attrs,transformAttrs:transform.attrs,subAttrs:sub.attrs,keywords:node.children.filter(child=>child.tag==='keyword').map(child=>child.attrs)};
}

function expectedNodeForStatement(statement,manifestById){
 if(!statement.includes('.replaceChildrenXml('))return expectedNode(statementFragment(statement),statementMutation(statement));
 const pattern=new RegExp(`^draft\\.select\\((${jsonString})\\)((?:\\.attr\\(${jsonString},${jsonString}\\))*)\\.replaceChildrenXml\\((${jsonString})\\);$`,'u');
 const match=statement.match(pattern);must(match,'red_batch_in_place_update_statement_invalid');
 let selector,children;try{selector=JSON.parse(match[1]);children=JSON.parse(match[3]);}catch{fail('red_batch_fragment_json_required');}
 must(typeof selector==='string'&&/^#[A-Za-z0-9_-]+$/u.test(selector)&&typeof children==='string'&&children.length,'red_batch_in_place_update_target_invalid');
 const id=selector.slice(1),manifestRow=manifestById.get(id);must(manifestRow?.operation==='update'&&typeof manifestRow.fragmentXml==='string','red_batch_in_place_update_manifest_required');
 const expected=expectedNode(manifestRow.fragmentXml,'replace');must(expected.id===id,'red_batch_in_place_update_manifest_mismatch');
 const attrPattern=new RegExp(`\\.attr\\((${jsonString}),(${jsonString})\\)`,'gu'),hostAttrs={id};let consumed='';
 for(const attr of match[2].matchAll(attrPattern)){let key,value;try{key=JSON.parse(attr[1]);value=JSON.parse(attr[2]);}catch{fail('red_batch_in_place_update_attr_invalid');}must(typeof key==='string'&&key!=='id'&&typeof value==='string'&&!Object.hasOwn(hostAttrs,key),'red_batch_in_place_update_attr_invalid');hostAttrs[key]=value;consumed+=attr[0];}
 must(consumed===match[2],'red_batch_in_place_update_attr_invalid');
 const xmlEscape=value=>String(value).replace(/&/gu,'&amp;').replace(/</gu,'&lt;').replace(/>/gu,'&gt;').replace(/"/gu,'&quot;');
 const attrs=Object.entries(hostAttrs).map(([key,value])=>`${key}="${xmlEscape(value)}"`).join(' '),actual=expectedNode(`<${expected.tag} ${attrs}>${children}</${expected.tag}>`,'replace');
 must(JSON.stringify(stable(actual))===JSON.stringify(stable(expected)),'red_batch_in_place_update_manifest_mismatch');
 return expected;
}

function sameValue(key,expected,actual){
 if(numeric.has(key)&&Number.isFinite(Number(expected))&&Number.isFinite(Number(actual)))return Math.abs(Number(expected)-Number(actual))<1e-3;
 if(boolean.has(key))return booleanStyleMatches(expected,actual);
 if(color.test(String(expected))&&color.test(String(actual)))return String(expected).toUpperCase()===String(actual).toUpperCase();
 return String(expected)===String(actual);
}

function attrsContain(actual,expected,{ignore=[]}={}){
 return Object.entries(expected).every(([key,value])=>ignore.includes(key)||actual[key]!==undefined&&sameValue(key,value,actual[key]));
}

function transformMatches(actual,expected){
 if(!actual)return false;
 if(actual.attrs.x!==undefined||actual.attrs.y!==undefined)return attrsContain(actual.attrs,expected);
 const x=Number(String(actual.attrs.offset_x??'').replace('%','')),y=Number(String(actual.attrs.offset_y??'').replace('%',''));
 return Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-Number(expected.x)*50)<1e-2&&Math.abs(y-Number(expected.y)*50)<1e-2;
}

function booleanStyleMatches(expected,actual){
 const normalize=value=>['1','true'].includes(String(value).toLowerCase());
 return normalize(expected)===normalize(actual);
}

function subAttrsMatchReadback(actual,expected,expectedKeywords,actualKeywords){
 if(attrsContain(actual,expected))return true;
 const prefixKeyword=expectedKeywords.find(keyword=>String(keyword.occurrence??'1')==='1'&&String(expected.text??'').startsWith(String(keyword.text??'')));
 const firstActualKeyword=actualKeywords[0];
 if(!prefixKeyword||!firstActualKeyword||firstActualKeyword.attrs.text!==prefixKeyword.text||!sameValue('color',firstActualKeyword.attrs.color,prefixKeyword.color)||!booleanStyleMatches(firstActualKeyword.attrs.bold??'true',prefixKeyword.bold??'true'))return false;
 if(!sameValue('color',actual.color,prefixKeyword.color)||!booleanStyleMatches(actual.text_bold??'0',prefixKeyword.bold??'true'))return false;
 return attrsContain(actual,expected,{ignore:['color','text_bold']});
}

function currentNodeMismatchReasons(currentNode,expected){
 if(!currentNode)return['node_missing'];
 const reasons=[];
 if(currentNode.tag!==expected.tag)reasons.push('tag');
 if(currentNode.attrs.id!==expected.id)reasons.push('id');
 if(!attrsContain(currentNode.attrs,expected.hostAttrs,{ignore:['id']}))reasons.push('host_attrs');
 const time=currentNode.children.find(child=>child.tag==='time'),transform=currentNode.children.find(child=>child.tag==='transform'),content=currentNode.children.find(child=>child.tag==='content'),sub=content?.children.find(child=>child.tag==='sub');
 const actualKeywords=currentNode.children.filter(child=>child.tag==='keyword');
 // Native draft serialization may snap authored subtitle times to frame boundaries.
 // Timing remains part of the authored Selection, but it is not a packaging
 // readback gate: this verifier only proves that the visual node was applied.
 if(!time)reasons.push('time_missing');
 if(!sub)reasons.push('sub_missing');
 else if(!subAttrsMatchReadback(sub.attrs,expected.subAttrs,expected.keywords,actualKeywords))reasons.push('sub_attrs');
 if(!transformMatches(transform,expected.transformAttrs))reasons.push('transform');
 if(!expected.keywords.every(keyword=>actualKeywords.some(actual=>actual.attrs.text===keyword.text&&sameValue('color',actual.attrs.color,keyword.color)&&booleanStyleMatches(actual.attrs.bold??'true',keyword.bold??'true'))))reasons.push('keywords');
 return reasons;
}

export function currentNodeMatchesExpected(currentNode,expected){
 return currentNodeMismatchReasons(currentNode,expected).length===0;
}

export function compileSelectionBatchState({selection,currentDraftRef,sourceSnapshotRef,planHash,manifest=[],maxBatchChars=RED_SELECTION_BATCH_MAX_CHARS,maxBatchNodes=RED_SELECTION_BATCH_MAX_NODES}){
 must(typeof selection==='string'&&selection.length&&typeof currentDraftRef==='string'&&currentDraftRef&&typeof sourceSnapshotRef==='string'&&sourceSnapshotRef&&typeof planHash==='string'&&planHash,'red_batch_compile_inputs_required');
 must(Array.isArray(manifest),'red_batch_manifest_invalid');
 const manifestById=new Map();for(const row of manifest){must(typeof row?.xmlId==='string'&&!manifestById.has(row.xmlId),'red_batch_manifest_row_invalid');manifestById.set(row.xmlId,row);}
 must(Number.isSafeInteger(maxBatchChars)&&maxBatchChars>=256,'red_batch_size_invalid');
 must(Number.isSafeInteger(maxBatchNodes)&&maxBatchNodes>=1&&maxBatchNodes<=RED_SELECTION_BATCH_MAX_NODES,'red_batch_node_limit_invalid');
 const lines=selection.split('\n').filter(Boolean);must(lines.at(-1)==='draft.apply();','red_batch_final_apply_required');lines.pop();must(lines.length,'red_batch_empty_selection');
 const groups=[];let current=[];
 for(const line of lines){
  must(line!=='draft.apply();','red_batch_nested_apply_forbidden');
  const candidate=[...current,line].join('\n')+'\ndraft.apply();';
  if(current.length>=maxBatchNodes||candidate.length>maxBatchChars){must(current.length,'red_batch_single_statement_too_large');groups.push(current);current=[line];must((line+'\ndraft.apply();').length<=maxBatchChars,'red_batch_single_statement_too_large');}else current.push(line);
 }
 if(current.length)groups.push(current);
 const batches=groups.map((statements,index)=>{const selectionExpression=statements.join('\n')+'\ndraft.apply();',expectedNodes=statements.map(statement=>expectedNodeForStatement(statement,manifestById));return{index,selectionExpression,selectionSha256:hash(selectionExpression),expectedNodes};});
 const ids=batches.flatMap(batch=>batch.expectedNodes.map(node=>node.id));must(new Set(ids).size===ids.length,'red_batch_duplicate_target_id');
 const expectedRoleCounts=manifest.reduce((counts,row)=>{must(typeof row?.xmlId==='string'&&ids.includes(row.xmlId)&&typeof row?.role==='string'&&row.role,'red_batch_manifest_row_invalid');counts[row.role]=(counts[row.role]??0)+1;return counts;},{});
 const body={schema:'speaker-cut-red-selection-batches/v1',currentDraftRef,sourceSnapshotRef,planHash,selectionSha256:hash(selection),maxBatchChars,maxBatchNodes,batchCount:batches.length,expectedNodeCount:ids.length,expectedRoleCounts,batches};
 return{...body,stateSha256:hash(stable(body))};
}

export function inspectSelectionBatchState({state,currentXml,currentDraftRef}){
 must(state?.schema==='speaker-cut-red-selection-batches/v1'&&state.stateSha256,'red_batch_state_required');
 const {stateSha256,...body}=state;must(hash(stable(body))===stateSha256,'red_batch_state_hash_mismatch');
 must(state.currentDraftRef===currentDraftRef,'red_batch_draft_changed');
 must(Array.isArray(state.batches)&&state.batches.length===state.batchCount&&state.batches.every((batch,index)=>batch.index===index&&hash(batch.selectionExpression)===batch.selectionSha256),'red_batch_state_invalid');
 const nodes=walk(parseCanonicalXml(currentXml)),byId=new Map();for(const node of nodes)if(node.attrs?.id){const rows=byId.get(node.attrs.id)??[];rows.push(node);byId.set(node.attrs.id,rows);}
 const statuses=state.batches.map(batch=>{
  const statements=batch.selectionExpression.split('\n').filter(line=>line&&line!=='draft.apply();'),missing=[],pending=[],mismatched=[],completed=[],mismatchDetails=[];
  must(statements.length===batch.expectedNodes.length,'red_batch_state_invalid');
  for(let index=0;index<batch.expectedNodes.length;index++){
   const expected=batch.expectedNodes[index],mutation=expected.mutation??statementMutation(statements[index]),rows=byId.get(expected.id)??[];
   if(rows.length===0){(mutation==='replace'?mismatched:missing).push(expected.id);mismatchDetails.push({id:expected.id,reasons:['node_missing']});continue;}
   if(rows.length!==1){mismatched.push(expected.id);mismatchDetails.push({id:expected.id,reasons:['duplicate_id']});continue;}
   const reasons=currentNodeMismatchReasons(rows[0],expected);
   if(!reasons.length)completed.push(expected.id);
   else{(mutation==='replace'?pending:mismatched).push(expected.id);mismatchDetails.push({id:expected.id,reasons});}
  }
  return{index:batch.index,complete:completed.length===batch.expectedNodes.length,completed,missing,pending,mismatched,mismatchDetails};
 });
 const next=statuses.find(status=>!status.complete)?.index??null,verifiedNodeCount=statuses.filter(status=>status.complete).reduce((sum,status)=>sum+state.batches[status.index].expectedNodes.length,0);
 const nextStatus=next===null?null:statuses[next],unsafePartialBatch=nextStatus!==null&&(nextStatus.mismatched.length>0||nextStatus.completed.length>0);
 return{deliveryComplete:next===null,nextBatchIndex:next,verifiedBatchCount:statuses.filter(status=>status.complete).length,verifiedNodeCount,unsafePartialBatch,statuses};
}
