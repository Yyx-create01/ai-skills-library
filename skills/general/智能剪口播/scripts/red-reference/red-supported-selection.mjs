import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {parseCanonicalXml} from './red-xml-read.mjs';
import {compactSelection} from './compact-selection.mjs';
const mapping=JSON.parse(readFileSync(new URL('./red-selection-mapping.json',import.meta.url),'utf8'));
const hash=x=>createHash('sha256').update(typeof x==='string'?x:JSON.stringify(x)).digest('hex');
const fail=m=>{throw Error(m);};
const must=(v,m)=>{if(!v)fail(m);};
const walk=n=>[n,...n.children.flatMap(walk)];
const stable=x=>Array.isArray(x)?x.map(stable):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,stable(x[k])])):x;
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/\r/g,'&#13;').replace(/\n/g,'&#10;').replace(/\t/g,'&#9;');
const attrs=o=>Object.entries(o).map(([k,v])=>`${k}="${esc(v)}"`).join(' ');
const num=x=>{must(typeof x==='number'&&Number.isFinite(x),'finite_number_required');return String(Number(x.toPrecision(12)));};
const hex=x=>typeof x==='string'&&/^#[0-9A-Fa-f]{6}$/.test(x);
const safeId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]+$/.test(x);
const boundary=(s,i)=>i===0||i===s.length||!(s.charCodeAt(i-1)>=0xd800&&s.charCodeAt(i-1)<=0xdbff&&s.charCodeAt(i)>=0xdc00&&s.charCodeAt(i)<=0xdfff);
const FONTS={cn:'vimo://7501667885752831286',en:'vimo://7267742759698567717'};
export function hashCanonicalNode(currentXml,xmlId){const nodes=walk(parseCanonicalXml(currentXml)).filter(n=>n.attrs.id===xmlId);must(nodes.length===1,'exact_current_xml_id_required');return hash(stable(nodes[0]));}
function plainCaption(host){
 must(['text','subtitle'].includes(host?.tag),'existing_caption_type_required');
 const content=host.children.filter(n=>n.tag==='content'),times=host.children.filter(n=>n.tag==='time');
 must(content.length===1&&content[0].children.length===1&&content[0].children[0].tag==='sub'&&!content[0].children[0].children.length,'single_plain_sub_required');
 must(times.length===1&&times[0].attrs.start!==undefined&&times[0].attrs.duration!==undefined,'absolute_caption_time_required');
 const startMs=Number(times[0].attrs.start),durationMs=Number(times[0].attrs.duration);
 must(Number.isSafeInteger(startMs)&&startMs>=0&&Number.isSafeInteger(durationMs)&&durationMs>0,'invalid_existing_time');
 return{text:content[0].children[0].attrs.text,startMs,endMs:startMs+durationMs,durationMs};
}
const schema={subtitle:['id','font_ref','text_alignment','text_shadow','text_shadow_color','text_shadow_alpha','text_shadow_smoothing','text_shadow_distance','text_shadow_angle'],text:['id','font_ref','text_alignment','text_shadow','text_shadow_color','text_shadow_alpha','text_shadow_smoothing','text_shadow_distance','text_shadow_angle'],time:['start','duration'],transform:['layout','x','y'],content:[],sub:['text','size','color','text_bold','text_italic','text_underline','text_alpha','text_outline_color','text_outline_width'],keyword:['text','occurrence','color','bold']};
/** Pure offline compiler. All evidence comes from the current host snapshot; this never applies a draft.
 * captionBindings: array of CN bindings, or {captions: [...], ownedNodes:[{nodeId,xmlId,canonicalNodeSha256,receiptRef}]}.
 * fontBindings: {sourceSnapshotRef,resource_map:[official rows],font_bindings:[Gold-compatible binding records]}.
 */
export function compileRedSupportedSelection({plan,currentXml,fontBindings,captionBindings,sourceSnapshotRef}){
 const fidelityLosses=[],manifest=[];const loss=(nodeId,code,detail)=>fidelityLosses.push({nodeId,code,detail});
 try{
  must(plan?.templateId==='kaipai_advanced_red'&&plan.schema==='hub-native-template-plan/v1','red_native_plan_required');
  const {planHash,...body}=plan;must(planHash&&hash(body)===planHash,'native_plan_hash_mismatch');
  must(typeof sourceSnapshotRef==='string'&&sourceSnapshotRef.length>0,'source_snapshot_ref_required');
  const root=parseCanonicalXml(currentXml),multi=root.children.filter(n=>n.tag==='multi'),main=root.children.filter(n=>n.tag==='main');
  must(multi.length===1&&main.length===1&&main[0].children.length,'existing_base_draft_required');
  must(Number(root.attrs.width)===plan.canvas.width&&Number(root.attrs.height)===plan.canvas.height,'canvas_mismatch_no_implicit_projection');
  const all=walk(root),ids=new Map();for(const n of all)if(n.attrs.id){must(!ids.has(n.attrs.id),'duplicate_current_xml_id');ids.set(n.attrs.id,n);}
  must(Array.isArray(plan.nodes)&&plan.nodes.length,'nonempty_plan_required');
  must(fontBindings?.sourceSnapshotRef===sourceSnapshotRef&&Array.isArray(fontBindings.resource_map),'current_snapshot_resource_map_required');
  const fonts=new Map();for(const b of fontBindings.font_bindings??[]){
   const rid=String(b.resource_id),ref=b.blueprint_ref;
   must(/^font[A-Za-z0-9_-]+$/.test(ref??'')&&b.evidence_source&&b.resolved_resource?.blueprint_ref===ref&&String(b.resolved_resource.resource_id)===rid,'font_binding_evidence_mismatch');
   const matches=fontBindings.resource_map.filter(r=>r.asset_id===ref&&String(r.resource_id)===rid&&r.type==='font'&&r.lyra_resource==='vimo://'+rid);
   must(matches.length===1&&!fonts.has('vimo://'+rid),'font_not_in_current_resource_map');fonts.set('vimo://'+rid,ref);
  }
  const cbs=Array.isArray(captionBindings)?captionBindings:captionBindings?.captions,owned=Array.isArray(captionBindings)?[]:captionBindings?.ownedNodes??[];
  must(Array.isArray(cbs)&&Array.isArray(owned),'caption_bindings_required');
  const cnMap=new Map(cbs.map(b=>[b.nodeId,b])),ownMap=new Map(owned.map(b=>[b.nodeId,b]));must(cnMap.size===cbs.length&&ownMap.size===owned.length,'duplicate_binding_node');
  // Official source captions are legitimate read-only inputs. A generated title or
  // translated layer may intentionally share their text and time window, so they
  // must not be mistaken for packaging left behind by an earlier run.
  const sourceCaptionXmlIds=new Set(cbs.map(b=>b.xmlId));
  const ownXml=new Set();for(const b of owned){must(safeId(b.xmlId)&&b.receiptRef&&b.canonicalNodeSha256,'declared_ownership_evidence_required');must(!ownXml.has(b.xmlId),'duplicate_owned_xml_id');ownXml.add(b.xmlId);must(hashCanonicalNode(currentXml,b.xmlId)===b.canonicalNodeSha256,'owned_current_xml_changed');}
  for(const h of multi[0].children)if(h.attrs.id?.startsWith('red_supported_'))must(ownXml.has(h.attrs.id),'existing_packaging_requires_declared_ownership:'+h.attrs.id);
  const usedCN=new Set(),usedOwn=new Set(),selectedIds=new Set(),logicalIds=new Set(),updates=[],appends=[];
  const supportedStyle=new Set(['size','color','outlineColor','outlineWidth','bold','italic','underline','alpha','shadow','shadowColor','shadowAlpha','shadowDiffuse','shadowDistance','shadowAngle','alignment']);
  for(const node of plan.nodes){
   must(typeof node.id==='string'&&!logicalIds.has(node.id),'duplicate_plan_node');logicalIds.add(node.id);
   const cn=/^cn_(left|right|center)$/.test(node.role),en=/^en_(left|right|center)$/.test(node.role),title=/^title_[12]$/.test(node.role),line=/^title_line_[12]$/.test(node.role),cross=node.role==='cross';
   must(cn||en||title||line||cross,'unsupported_plan_role:'+node.role);
   must(node.font===(cn||title?FONTS.cn:FONTS.en),'reference_font_mismatch:'+node.id);must(fonts.has(node.font),'missing_actual_font_binding:'+node.font);
   must(typeof node.text==='string'&&node.text.length&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(node.text),'invalid_node_text');
   must([node.startMs,node.endMs,node.durationMs].every(Number.isSafeInteger)&&node.startMs>=0&&node.durationMs>0&&node.endMs-node.startMs===node.durationMs,'invalid_node_timing');
   const s=node.style;must(s&&Number.isFinite(s.size)&&s.size>0&&hex(s.color)&&hex(s.outlineColor)&&Number.isFinite(s.outlineWidth)&&s.outlineWidth>=0,'invalid_global_style');
   for(const k of Object.keys(s))if(!supportedStyle.has(k))loss(node.id,'unsupported_global_style',k);
   must(node.position&&Number.isFinite(node.position.x)&&Number.isFinite(node.position.y),'node_position_required');
   let xmlId='red_supported_'+node.id.replace(/[^A-Za-z0-9_-]/g,'_'),existing=null;const own=ownMap.get(node.id);
   if(cn){const b=cnMap.get(node.id);
    if(b){must(safeId(b.xmlId),'exact_existing_CN_binding_required:'+node.id);existing=ids.get(b.xmlId);must(existing?.tag==='subtitle','CN_must_reuse_existing_subtitle');const before=plainCaption(existing);
     must(before.text===b.text&&(node.sourceTextRange?b.text.slice(...node.sourceTextRange)===node.text:b.text===node.text),'CN_source_text_or_fragment_mismatch:'+node.id);
     if(before.startMs!==node.startMs||before.endMs!==node.endMs)loss(node.id,'existing_cn_timing_adjusted',JSON.stringify({xmlId:b.xmlId,before:{startMs:before.startMs,endMs:before.endMs},after:{startMs:node.startMs,endMs:node.endMs},reason:'red_plan_timing_applied_without_text_recreation'}));
     must(existing.children.every(n=>['time','transform','content','keyword'].includes(n.tag)),'existing_CN_effect_requires_explicit_preservation');
     must(!existing.children.some(n=>n.tag==='keyword')||own?.xmlId===b.xmlId,'existing_CN_keywords_require_owned_binding');
     xmlId=b.xmlId;usedCN.add(node.id);
    }else{
     must(node.sourcePhraseId&&node.language==='cn'&&Array.isArray(node.sourceTextRange)&&node.sourceTextRange[0]>0&&cnMap.has(node.sourcePhraseId+'_cn'),'extra_CN_requires_lossless_source_fragment:'+node.id);
     if(own){xmlId=own.xmlId;existing=ids.get(xmlId);must(existing?.tag==='subtitle','owned_CN_fragment_type_invalid');}
     else{must(!ids.has(xmlId),'existing_packaging_requires_ownership:'+xmlId);for(const h of multi[0].children.filter(n=>['text','subtitle'].includes(n.tag)&&!sourceCaptionXmlIds.has(n.attrs.id))){let p;try{p=plainCaption(h);}catch{continue;}must(!(p.text===node.text&&p.startMs===node.startMs&&p.endMs===node.endMs),'matching_existing_packaging_requires_ownership:'+h.attrs.id);}}
    }
   }else if(own){xmlId=own.xmlId;existing=ids.get(xmlId);must(['subtitle','text'].includes(existing?.tag),'owned_host_type_invalid');}
   else{must(!ids.has(xmlId),'existing_packaging_requires_ownership:'+xmlId);for(const h of multi[0].children.filter(n=>['text','subtitle'].includes(n.tag)&&!sourceCaptionXmlIds.has(n.attrs.id))){let p;try{p=plainCaption(h);}catch{continue;}must(!(p.text===node.text&&p.startMs===node.startMs&&p.endMs===node.endMs),'matching_existing_packaging_requires_ownership:'+h.attrs.id);}}
   if(own){must(own.xmlId===xmlId,'ownership_target_mismatch');usedOwn.add(node.id);}
   must(safeId(xmlId)&&!selectedIds.has(xmlId),'duplicate_or_unsafe_target_xml_id');selectedIds.add(xmlId);
   const tag=cn?'subtitle':existing?.tag??(en?'subtitle':'text');
   const host={id:xmlId,font_ref:fonts.get(node.font),text_alignment:({0:'left',1:'center',2:'right'})[s.alignment??1]};must(host.text_alignment,'unsupported_alignment');
   const sub={text:node.text,size:num(s.size*mapping.sizeFactor),color:s.color,text_bold:s.bold?'1':'0',text_italic:s.italic?'1':'0',text_underline:s.underline?'1':'0',text_outline_color:s.outlineColor,text_outline_width:num(s.outlineWidth*mapping.outlineFactor)};
   if(s.alpha!==undefined){must(s.alpha>=0&&s.alpha<=1,'invalid_text_alpha');sub.text_alpha=num(s.alpha);}
   host.text_shadow=s.shadow===false?'0':'1';if(host.text_shadow==='1'){
    must(hex(s.shadowColor??'#000000'),'invalid_shadow_color');Object.assign(host,{text_shadow_color:s.shadowColor??'#000000',text_shadow_alpha:num((s.shadowAlpha??.65)*mapping.shadowAlphaFactor),text_shadow_smoothing:num((s.shadowDiffuse??.008)*mapping.shadowDiffuseFactor),text_shadow_distance:num(s.shadowDistance??mapping.shadowDefaultDistance),text_shadow_angle:num(s.shadowAngle??mapping.shadowDefaultAngle)});
   }
   const keywords=[];must(Array.isArray(node.ranges),'ranges_required');let last=0;
   for(const r of [...node.ranges].sort((a,b)=>a.start-b.start)){
    must(cn,'keyword_only_supported_on_CN_subtitle');must(Number.isSafeInteger(r.start)&&Number.isSafeInteger(r.end)&&r.start>=last&&r.end>r.start&&r.end<=node.text.length&&boundary(node.text,r.start)&&boundary(node.text,r.end),'invalid_UTF16_keyword_range');last=r.end;
    const word=node.text.slice(r.start,r.end);must(r.text===undefined||r.text===word,'keyword_source_text_mismatch');let offset=0,occurrence=0,found=-1;while(offset<=r.start){found=node.text.indexOf(word,offset);must(found>=0&&found<=r.start,'keyword_occurrence_unrepresentable');occurrence++;if(found===r.start)break;offset=found+word.length;}must(found===r.start,'keyword_occurrence_unrepresentable');
    must(r.style&&hex(r.style.color),'keyword_color_required');keywords.push(`<keyword ${attrs({text:word,occurrence,color:r.style.color,bold:r.style.bold===false?'false':'true'})}/>`);
    if(r.style.size!==undefined&&r.style.size!==s.size&&node.position.x!==0)loss(node.id,'keyword_size_omission_changes_anchor_alignment','Position was measured with native enlarged keywords; the supported Selection keeps base-size keywords, so side-anchored text can shift inward. Actual frame calibration pending.');
    for(const [k,v]of Object.entries(r.style))if(!['color','bold'].includes(k)&&JSON.stringify(v)!==JSON.stringify(s[k]))loss(node.id,'keyword_field_not_supported',`${k}: ${JSON.stringify(v)}; base retained ${JSON.stringify(s[k])}`);
   }
   if(node.motion||node.keyframes?.length)loss(node.id,'animation_resource_pending','No bound animation resource supplied; native motion/curves omitted.');
   for(const k of ['staticScaleX','staticScaleY','scaleX','scaleY','rotation','staticOpacity'])if(node[k]!==undefined)loss(node.id,'unsupported_node_transform',`${k}=${node[k]} omitted; no unverified keyframe or scale emitted.`);
   if(line)loss(node.id,'line_geometry_pending','Ordinary text line retained; native nonuniform scale unavailable in this supported subset.');
   const children=`<time ${attrs({start:node.startMs,duration:node.durationMs})}/><transform ${attrs({layout:'absolute',x:num(node.position.x*mapping.xFactor),y:num(node.position.y*mapping.yFactor)})}/><content><sub ${attrs(sub)}/></content>${keywords.join('')}`;
   const fragment=`<${tag} ${attrs(host)}>${children}</${tag}>`;
   // Replacing an existing subtitle host forces the native executor to delete
   // and recreate that segment. The follow-up style/keyword commands then
   // address a temporary runtime ID which is not guaranteed to be present in
   // id_map. Preserve the registered host instead and mutate its attributes and
   // children in place; only genuinely new packaging nodes use appendXml.
   if(existing){
    const hostAttrs=Object.entries(host).filter(([key])=>key!=='id').map(([key,value])=>`.attr(${JSON.stringify(key)},${JSON.stringify(value)})`).join('');
    updates.push(`draft.select(${JSON.stringify('#'+xmlId)})${hostAttrs}.replaceChildrenXml(${JSON.stringify(children)});`);
   }else appends.push(fragment);
   manifest.push({nodeId:node.id,xmlId,role:node.role,type:tag,operation:existing?'update':'add',text:node.text,startMs:node.startMs,endMs:node.endMs,fontRef:host.font_ref,fragmentXml:fragment,expectedKeywordRanges:node.ranges.map(r=>[r.start,r.end])});
  }
  must(usedCN.size===cbs.length&&usedOwn.size===owned.length,'unused_caption_or_owned_bindings');
  const fragments=manifest.map(m=>m.fragmentXml).join('\n'),tree=parseCanonicalXml(`<draft><main/><multi>${fragments}</multi></draft>`);
  for(const n of walk(tree).filter(n=>!['draft','main','multi'].includes(n.tag))){must(schema[n.tag]&&Object.keys(n.attrs).every(k=>schema[n.tag].includes(k)),'illegal_XML_attribute_owner:'+n.tag);}
  const updatedCount=updates.length,addedCount=appends.length,currentCount=multi[0].children.length;
  const rawSelectionExpression=[...updates,...appends.map(fragment=>`draft.select("multi").appendXml(${JSON.stringify(fragment)});`),'draft.apply();'].join('\n');
  // Keep every node fragment self-contained. Grouping shared style attributes
  // into trailing selectAll().attr() statements is textually smaller, but it
  // is not execution-safe: a paged reader may apply the node fragments before
  // the grouped styles, and whole-text attributes can be rejected when the CN
  // subtitle also carries keyword ranges. The exact inline form remains valid
  // even if a caller incorrectly transports it in node-aligned batches.
  let selection_expression=rawSelectionExpression,compaction={status:'inline_node_styles_retained'};
  try{
   const compacted=compactSelection({selection:rawSelectionExpression,currentXml});
   compaction={status:'grouped_attributes_not_emitted',reason:'inline_node_styles_required_for_atomic_draftediting_fidelity',candidate:compacted.report};
  }catch(error){compaction={status:'inline_node_styles_retained',reason:String(error.message??error)};}

  for(const d of plan.recovery?.styleDecisions??[])if(d.originalSide!==d.resolvedSide||d.fitScale<1)loss(d.phraseId,'whole_cue_layout_adaptation',JSON.stringify({mode:d.mode,from:d.originalSide,to:d.resolvedSide,fitScale:d.fitScale,renderVerified:false}));
  for(const d of plan.recovery?.titleLayoutDecisions??[])loss(d.sourceEventId,d.reason==='measured_title_overflow_allowed'?'title_width_overflow_allowed':'title_separator_layout',JSON.stringify(d));
  for(const d of plan.recovery?.titleTimingDecisions??[])loss(d.sourceEventId,'reference_title_timing_preset',JSON.stringify(d));
  loss(null,'numeric_mapping_render_pending','Uses current Gold mapping: size/x/y 1; outline500; shadow alpha100/diffuse600. Blueprint planning supported; rendered fidelity pending.');
  loss(null,'physical_track_placement_pending','No track_index/z_order emitted; actual subtitle track reuse and draw order require formal readback.');
  const report={status:'supported_subset_candidate',sourceSnapshotRef,sourcePlanHash:planHash,currentXmlSha256:hash(currentXml),selectionSha256:hash(selection_expression),updatedCount,addedCount,expectedCount:currentCount+addedCount,currentCount,expectedCNCount:manifest.filter(m=>m.role.startsWith('cn_')).length,fullFidelity:false,executed:false,visualPassed:false,mapping,compaction,expectedCountScope:'direct_multi_children'};
  return{selection_expression,fragmentXml:fragments,manifest,addedCount,updatedCount,expectedCount:report.expectedCount,fidelityLosses,blockers:[],executionAllowed:false,report};
 }catch(error){return{selection_expression:null,manifest:[],addedCount:0,updatedCount:0,expectedCount:null,fidelityLosses,blockers:[String(error.message??error)],executionAllowed:false,report:{status:'blocked',executed:false,visualPassed:false,fullFidelity:false}};}
}
