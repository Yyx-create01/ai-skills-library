import { validateTemplate, sha256, escapeXml, nativeStyle, requireSingleTemplateSlot } from './planner.mjs';
import { parseCanonicalXml, descendants } from './xml-read.mjs';

const ID=/^[A-Za-z_][A-Za-z0-9_-]{0,95}$/;
const stable=v=>JSON.stringify(v,(_,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a.localeCompare(b))):x);
const fail=m=>{throw Error(m);};
const obj=v=>v&&typeof v==='object'&&!Array.isArray(v);
const keys=(v,allowed,at)=>{if(!obj(v)||Object.keys(v).some(k=>!allowed.includes(k)))fail('unsupported_layer_fields: '+at);};
const nonempty=v=>typeof v==='string'&&v.trim().length>0;
const int=(v,min=0)=>Number.isSafeInteger(v)&&v>=min;
const tag=(name,a,body='')=>`<${name}${Object.entries(a).map(([k,v])=>` ${k}="${escapeXml(String(v))}"`).join('')}>${body}</${name}>`;
const selected=id=>`draft.select(${JSON.stringify('#'+id)})`;
const validId=v=>typeof v==='string'&&ID.test(v);

export function validateLayerTemplate(t,options={}) {
  keys(t,['schema','id','name','reference','roles','ratios','resources','limitations'],'layer_template');
  if(t.schema!=='hub-caption-layer-template/v1'||!validId(t.id)||!nonempty(t.name))fail('invalid_layer_template_identity');
  if(!obj(t.roles)||!Object.keys(t.roles).length||!obj(t.resources))fail('layer_roles_or_resources_required');
  keys(t.ratios,['9:16','16:9','3:4'],'layer_ratios');
  for(const [slot,r] of Object.entries(t.resources)) {
    if(!validId(slot))fail('invalid_resource_slot');keys(r,['asset_type','purpose','animation_type'],'layer_resource');
    if(!['text_template','subtitle_template','font','anim_text'].includes(r.asset_type)||!nonempty(r.purpose))fail('unsupported_layer_resource');
  }
  for(const [role,spec] of Object.entries(t.roles)) {
    if(!validId(role))fail('invalid_layer_role');
    keys(spec,['host','mode','templateSlot','source_kind','animations','keyframes','keywordStyle','z_order'],'layer_role');
    if(!['text','subtitle'].includes(spec.host)||!['plain','template'].includes(spec.mode))fail('unsupported_layer_host');
    if(!['asr','translation','user_text','derived_text','asr_emphasis'].includes(spec.source_kind))fail('unsupported_layer_source_kind');
    if(spec.host==='subtitle'&&!['asr','translation'].includes(spec.source_kind))fail('subtitle_requires_transcript_or_translation');
    if(spec.host==='text'&&(!['user_text','derived_text','asr_emphasis'].includes(spec.source_kind)||spec.mode!=='template'))fail('decorative_text_requires_bound_template');
    if(spec.mode==='template'&&t.resources[spec.templateSlot]?.asset_type!==(spec.host==='text'?'text_template':'subtitle_template'))fail('wrong_layer_template_resource');
    if(spec.keyframes!==undefined)fail('native_keyframes_not_supported');
    if(spec.z_order!==undefined&&!int(spec.z_order))fail('invalid_layer_z_order');
    const ratios={};
    for(const ratio of ['9:16','16:9',...(t.ratios['3:4']?['3:4']:[])]) {
      const r=t.ratios[ratio];keys(r,['width','height','roles'],'layer_ratio');
      if(!obj(r.roles)||Object.keys(r.roles).some(k=>!t.roles[k])||!r.roles[role])fail('missing_layer_ratio_role');
      keys(r.roles[role],['style','transform'],'layer_ratio_role');
      ratios[ratio]={width:r.width,height:r.height,...r.roles[role]};
    }
    // Reuse the exact shared text/style/time validators. The shared template validator
    // calls its resource kind subtitle_template; text-template XML has the same sub/transform contract.
    const normalizedResources=Object.fromEntries(Object.entries(t.resources).map(([k,r])=>[k,{...r,asset_type:r.asset_type==='text_template'?'subtitle_template':r.asset_type}]));
    validateTemplate({schema:'hub-caption-template/v1',id:t.id,name:t.name,reference:t.reference,subtitle:{mode:spec.mode,...(spec.mode==='template'?{templateSlot:spec.templateSlot}:{})},ratios,resources:normalizedResources,...(spec.animations!==undefined?{animations:spec.animations}:{}),...(spec.keyframes?{keyframes:spec.keyframes}:{}),...(spec.keywordStyle?{keywordStyle:spec.keywordStyle}:{})},options);
    if(spec.host==='text'&&spec.keywordStyle)fail('keyword_is_subtitle_only');
  }
  return {status:'valid_layer_configuration_only',template_id:t.id,reference_kind:t.reference.kind,evaluation:'incomplete',live_verified:false,layering_policy:'z_order_is_design_intent_only; no native text attribute; spatial overlaps require measured occlusion order'};
}

export function planLayers(t,input,canonicalXml,bindings,layoutEvidence,options={}) {
  const validation=validateLayerTemplate(t,options);
  keys(input,['schema','canonical_draft_ref','canonical_xml_sha256','cleanup_result_ref','runtime_fingerprint','ratio','sources','events','replace_subtitle_ids'],'layer_input');
  if(input.schema!=='hub-cleaned-layer-input/v1'||!nonempty(input.canonical_draft_ref)||!nonempty(input.cleanup_result_ref))fail('invalid_layer_input');
  if(input.canonical_xml_sha256!==sha256(canonicalXml))fail('stale_or_wrong_snapshot');
  if(!nonempty(input.runtime_fingerprint))fail('runtime_fingerprint_required');
  const probeOnly=options.probeContext!==undefined;
  if(probeOnly) {
    const p=options.probeContext;keys(p,['schema','isolated_draft_ref','source_draft_ref','source_xml_sha256','host_creation_ref'],'probe_context');
    if(p.schema!=='hub-isolated-probe-context/v1'||p.isolated_draft_ref!==input.canonical_draft_ref||!nonempty(p.source_draft_ref)||p.source_draft_ref===p.isolated_draft_ref||p.source_xml_sha256!==input.canonical_xml_sha256||!nonempty(p.host_creation_ref))fail('official_isolated_probe_context_required');
  }
  if(!['9:16','16:9','3:4'].includes(input.ratio)||!Array.isArray(input.sources)||!Array.isArray(input.events)||!input.events.length||!Array.isArray(input.replace_subtitle_ids))fail('missing_explicit_layer_events');
  const root=parseCanonicalXml(canonicalXml),all=[];const walk=n=>{all.push(n);n.children.forEach(walk);};walk(root);
  const byId=new Map();for(const n of all)if(n.attrs.id){if(byId.has(n.attrs.id))fail('duplicate_draft_id');byId.set(n.attrs.id,n);}
  if(root.children.filter(n=>n.tag==='multi').length!==1)fail('unique_multi_required');
  // Canonical main is sequential and does not author absolute start. Duration is
  // playback duration (speaker_cut draft-input maps source span as duration*speed).
  const mainWindows=new Map();let cursor=0;
  const mains=root.children.filter(n=>n.tag==='main');if(mains.length>1)fail('ambiguous_main');
  for(const n of mains[0]?.children??[]) {
    const times=n.children.filter(c=>c.tag==='time');const duration=Number(times[0]?.attrs.duration);
    if(!['video','image'].includes(n.tag)||times.length!==1||!Number.isFinite(duration)||duration<=0)fail('canonical_main_duration_required');
    if(times[0].attrs.start!==undefined&&Number(times[0].attrs.start)!==cursor)fail('main_absolute_start_conflicts_with_order');
    mainWindows.set(n.attrs.id,{start:cursor,end:cursor+duration});cursor+=duration;
  }
  const sourceMap=new Map();
  for(const s of input.sources) {
    keys(s,['ref','kind','text','subtitle_id','parent_asr_ref','model_output_ref'],'layer_source');
    if(!nonempty(s.ref)||!nonempty(s.text)||sourceMap.has(s.ref)||!['asr','translation','user_text','derived_text'].includes(s.kind))fail('invalid_layer_source');
    sourceMap.set(s.ref,s);
    if(s.kind==='asr') {
      const node=byId.get(s.subtitle_id);if(!node||node.tag!=='subtitle'||descendants(node,'sub').map(n=>n.attrs.text??'').join('')!==s.text)fail('asr_source_not_current_subtitle');
    }
  }
  for(const s of input.sources)if(s.kind==='translation'&&sourceMap.get(s.parent_asr_ref)?.kind!=='asr')fail('translation_parent_asr_required');
  for(const s of input.sources)if(s.kind==='derived_text'&&(sourceMap.get(s.parent_asr_ref)?.kind!=='asr'||!nonempty(s.model_output_ref)))fail('derived_text_requires_asr_and_model_output');
  // Display retention is distinct from transcript timing. Only an explicitly
  // identified following cue can extend a layer; the source text stays unchanged.
  const cueWindow=s=>{
    const a=byId.get(s?.subtitle_id)?.children.find(n=>n.tag==='time')?.attrs;
    if(!a||!int(Number(a.start))||!int(Number(a.duration),1))fail('canonical_asr_time_required');
    return {start:Number(a.start),end:Number(a.start)+Number(a.duration)};
  };
  const displayWindow=(event,asr)=>{
    const base=cueWindow(asr);
    if(event.hold_through_source_ref===undefined)return base;
    const target=sourceMap.get(event.hold_through_source_ref);
    if(target?.kind!=='asr'||target.ref===asr.ref)fail('hold_requires_following_asr');
    if(!removeIds.has(target.subtitle_id))fail('hold_target_must_be_reconstructed');
    const next=cueWindow(target);
    if(next.start<base.end||next.end<=base.end)fail('hold_target_not_after_source');
    if(event.start_ms>=base.end||event.end_ms!==next.end)fail('hold_window_must_end_with_target');
    return {start:base.start,end:next.end};
  };
  keys(bindings,['schema','source_ref','resolved_resources','slots'],'layer_bindings');
  if(bindings.schema!=='hub-template-resource-bindings/v1'||!nonempty(bindings.source_ref)||!obj(bindings.slots)||!Array.isArray(bindings.resolved_resources))fail('missing_resource_binding');
  const resolved=new Map();for(const r of bindings.resolved_resources){if(!validId(r.blueprint_ref)||resolved.has(r.blueprint_ref))fail('invalid_or_duplicate_resource_ref');resolved.set(r.blueprint_ref,r);}
  for(const [slot,spec] of Object.entries(t.resources)) {
    const actual=resolved.get(bindings.slots[slot]);if(!actual||actual.asset_type!==spec.asset_type)fail('missing_bound_resource: '+slot);
    if(spec.asset_type==='anim_text'&&actual.animation_type!==spec.animation_type)fail('unverified_animation_type: '+slot);
  }
  if(!probeOnly) {keys(layoutEvidence,['schema','source_ref','runtime_fingerprint','probes'],'layer_layout_evidence');
    if(layoutEvidence.schema!=='hub-layer-layout-evidence/v1'||!nonempty(layoutEvidence.source_ref)||!Array.isArray(layoutEvidence.probes))fail('missing_layout_probe');
    if(layoutEvidence.runtime_fingerprint!==input.runtime_fingerprint)fail('layout_runtime_fingerprint_mismatch');}
  const removeIds=new Set(input.replace_subtitle_ids);if(removeIds.size!==input.replace_subtitle_ids.length)fail('duplicate_replace_subtitle_id');
  for(const id of removeIds)if(!validId(id)||byId.get(id)?.tag!=='subtitle'||!input.sources.some(s=>s.kind==='asr'&&s.subtitle_id===id))fail('unverified_subtitle_replacement');
  const ratios=t.ratios[input.ratio],statements=[],eventIds=new Set(),coverage=new Map(),newNodes=[];
  if(root.attrs.width!==String(ratios.width)||root.attrs.height!==String(ratios.height))statements.push(`draft.select("draft").attr("width", "${ratios.width}").attr("height", "${ratios.height}");`);
  for(const event of input.events) {
    keys(event,['id','role','text','source_ref','source_range','start_ms','end_ms','start_anchor_id','end_anchor_id','probe_id','keywords','hold_through_source_ref'],'layer_event');
    if(!validId(event.id)||!/^[A-Za-z]/.test(event.id)||eventIds.has(event.id)||byId.has(event.id))fail('layer_event_id_exists_or_invalid');eventIds.add(event.id);
    const role=t.roles[event.role],source=sourceMap.get(event.source_ref);if(!role||!source)fail('layer_role_or_source_missing');
    if((role.source_kind==='asr_emphasis'?'asr':role.source_kind)!==source.kind)fail('layer_source_kind_mismatch');
    if(!Array.isArray(event.source_range)||event.source_range.length!==2||!int(event.source_range[0])||!int(event.source_range[1],event.source_range[0]+1)||event.source_range[1]>source.text.length)fail('invalid_source_range');
    if(!nonempty(event.text)||source.text.slice(...event.source_range)!==event.text)fail('layer_text_not_exact_source');
    if(!int(event.start_ms)||!int(event.end_ms,event.start_ms+1))fail('invalid_event_time');
    const duration=event.end_ms-event.start_ms;
    const anchor=id=>{if(mainWindows.has(id))return mainWindows.get(id);const n=byId.get(id),time=n?.children.filter(c=>c.tag==='time');if(!n||!['video','audio','sound','image'].includes(n.tag)||time?.length!==1||!int(Number(time[0].attrs.start))||!int(Number(time[0].attrs.duration),1))fail('canonical_anchor_time_required');return {start:Number(time[0].attrs.start),end:Number(time[0].attrs.start)+Number(time[0].attrs.duration)};};
    const first=anchor(event.start_anchor_id),last=anchor(event.end_anchor_id);
    if(event.start_ms<first.start||event.start_ms>=first.end||event.end_ms<=last.start||event.end_ms>last.end)fail('event_outside_anchor_window');
    if(source.kind==='asr') {
      const w=displayWindow(event,source);
      if(event.start_ms<w.start||event.end_ms>w.end)fail('event_outside_asr_cue');
      if(role.host==='subtitle') {
        if(!removeIds.has(source.subtitle_id))fail('duplicate_caption_would_remain');
        const parts=coverage.get(source.ref)??[];parts.push({range:event.source_range,start_ms:event.start_ms});coverage.set(source.ref,parts);
      }
    }
    if(source.kind==='translation') {
      const w=displayWindow(event,sourceMap.get(source.parent_asr_ref));
      if(event.start_ms<w.start||event.end_ms>w.end)fail('translation_outside_parent_cue');
    }
    if(event.hold_through_source_ref!==undefined&&!['asr','translation'].includes(source.kind))fail('hold_only_caption_sources');
    const layout=ratios.roles[event.role],probes=probeOnly?[]:layoutEvidence.probes.filter(p=>p.id===event.probe_id);
    if(!probeOnly&&probes.length!==1)fail('missing_or_duplicate_layout_probe');const probe=probeOnly?{}:probes[0];
    const animationRefs=(role.animations??[]).map(a=>bindings.slots[a.slot]);
    const renderContractHash=sha256(stable({event,role,layout,resources:bindings}));
    if(!probeOnly) {
      if(probe.status!=='passed'||probe.render_contract_sha256!==renderContractHash||probe.ratio!==input.ratio||probe.role!==event.role||probe.text_sha256!==sha256(event.text)||!nonempty(probe.evidence_ref)||probe.canonical_xml_sha256!==input.canonical_xml_sha256||probe.style_sha256!==sha256(stable(layout.style))||probe.duration_ms!==duration||probe.keyframes_sha256!==sha256(stable(role.keyframes??[]))||!jsonEq(probe.transform,layout.transform)||!jsonEq(probe.animation_refs??[],animationRefs)||probe.template_ref!==(role.mode==='template'?bindings.slots[role.templateSlot]:null))fail('unverified_or_stale_layout_probe');
      const box=probe.lifecycle_bbox;if(!obj(box)||!['left','top','right','bottom'].every(k=>typeof box[k]==='number'&&Number.isFinite(box[k]))||box.left<0||box.top<0||box.right>1||box.bottom>1||box.right<=box.left||box.bottom<=box.top||probe.protected_regions_clear!==true)fail('layout_bbox_or_protected_regions_failed');
    }
    let body=tag('time',{material_start:0,align_start_to:event.start_anchor_id+'.left',align_start_offset:event.start_ms-first.start,align_end_to:event.end_anchor_id+'.right',align_end_offset:event.end_ms-last.end});
    body+=tag('transform',layout.transform);
    if(role.mode==='template')body+=tag('template',{ref:bindings.slots[role.templateSlot]});
    if(role.mode==='template') requireSingleTemplateSlot(resolved.get(bindings.slots[role.templateSlot]),event.text);
    const {host:hostStyle,sub:subStyle}=nativeStyle(layout.style,bindings.slots);
    body+=tag('content',{},tag('sub',{text:event.text,...subStyle}));
    let inOut=0;const seenRefs=new Set();
    for(const a of role.animations??[]) {
      const ref=bindings.slots[a.slot];if(seenRefs.has(ref))fail('animation_resource_reused_for_multiple_types');seenRefs.add(ref);
      if(a.duration_ms>duration)fail('animation_exceeds_layer');if(['in','out'].includes(a.animation_type))inOut+=a.duration_ms;
      body+=tag('animation',{ref,animation_type:a.animation_type,duration:a.duration_ms});
    }
    if(inOut>duration)fail('in_out_animation_overlap');
    if(event.keywords!==undefined) {
      if(role.host!=='subtitle'||!role.keywordStyle||!Array.isArray(event.keywords))fail('unsupported_layer_keyword');
      const used=[];
      for(const k of event.keywords) {
        keys(k,['text','occurrence'],'layer_keyword');if(!nonempty(k.text)||!int(k.occurrence,1))fail('invalid_layer_keyword');
        let at=-1,offset=0;for(let i=0;i<k.occurrence;i++){at=event.text.indexOf(k.text,offset);if(at<0)fail('keyword_not_in_event');offset=at+k.text.length;}
        if(used.some(([a,b])=>at<b&&offset>a))fail('overlapping_keywords');used.push([at,offset]);body+=tag('keyword',{...k,...role.keywordStyle});
      }
    }
    newNodes.push({event,probe,desired_z_order:role.z_order,measurement_request:{id:event.probe_id,render_contract_sha256:renderContractHash,role:event.role,ratio:input.ratio,text_sha256:sha256(event.text),canonical_xml_sha256:input.canonical_xml_sha256,style_sha256:sha256(stable(layout.style)),keyframes_sha256:sha256(stable(role.keyframes??[])),duration_ms:duration,transform:layout.transform,animation_refs:animationRefs,template_ref:role.mode==='template'?bindings.slots[role.templateSlot]:null,status:'measurement_required',desired_z_order:role.z_order,native_z_order_emitted:false},xml:tag(role.host,{id:event.id,...hostStyle},body)});
  }
  // Every removed ASR cue must be reconstructed exactly once and in original text order.
  for(const id of removeIds) {
    const sources=input.sources.filter(s=>s.kind==='asr'&&s.subtitle_id===id);if(sources.length!==1)fail('ambiguous_asr_source');const s=sources[0],parts=coverage.get(s.ref)??[];
    let at=0,previousStart=-1;for(const part of parts){const [start,end]=part.range;if(start!==at)fail('asr_text_coverage_gap_overlap_or_reorder');if(part.start_ms<previousStart)fail('asr_event_time_order_reversed');at=end;previousStart=part.start_ms;}if(at!==s.text.length)fail('asr_text_coverage_incomplete');
  }
  if(!probeOnly)for(let i=0;i<newNodes.length;i++)for(let j=i+1;j<newNodes.length;j++) {
    const a=newNodes[i],b=newNodes[j];if(a.event.start_ms<b.event.end_ms&&b.event.start_ms<a.event.end_ms) {
      if(!nonempty(a.probe.group_evidence_ref)||a.probe.group_evidence_ref!==b.probe.group_evidence_ref)fail('overlapping_layers_require_shared_group_probe');
    }
  }
  const layeringChecks=checkLayerOcclusion(newNodes,probeOnly);
  for(const id of removeIds)statements.push(`${selected(id)}.remove();`);
  for(const n of newNodes)statements.push(`draft.select("multi").appendXml(${JSON.stringify(n.xml)});`);
  statements.push('draft.apply();');const expression=statements.join('\n');
  if(statements.length>1000||Buffer.byteLength(expression)>1048576)fail('selection_limit_exceeded');
  return {schema:'hub-caption-layer-plan/v1',status:t.reference.kind==='synthetic'?'synthetic_static_plan_only':probeOnly?'ready_for_isolated_probe_only':'ready_for_host_validation',probe_only:probeOnly,layering_checks:layeringChecks,layering_policy:'XML input order retained; no claim that document order controls native occlusion',...(probeOnly?{probe_context:options.probeContext,measurement_requests:newNodes.map(n=>n.measurement_request)}:{}),template_id:t.id,source_validation:validation,preconditions:{canonical_draft_ref:input.canonical_draft_ref,canonical_xml_sha256:input.canonical_xml_sha256,cleanup_result_ref:input.cleanup_result_ref,resource_resolution_ref:bindings.source_ref,layout_evidence_ref:probeOnly?null:layoutEvidence.source_ref},canvas_request:{ratio:input.ratio,width:ratios.width,height:ratios.height},selection_expression:expression,removed_subtitle_ids:[...removeIds],owned_node_ids:[...eventIds],events:input.events,evaluation:'incomplete',live_verified:false,execution:{allowed_entry:'Hub DraftEditing({selection_expression})',executed:false,...(t.reference.kind==='synthetic'?{do_not_apply:true}:{})},limitations:['No automatic ASR, translation, speech cleanup, main-track rewrite, local font-size ranges, or resource fabrication.','Layout evidence is input data; official Hub must verify artifact provenance and actual render.','Repeated apply to existing output IDs is rejected; no silent duplicate layers.']};
}
export function planLayerProbe(t,input,xml,bindings,probeContext,options={}) {return planLayers(t,input,xml,bindings,null,{...options,probeContext});}
const jsonEq=(a,b)=>stable(a)===stable(b);

// The current authoring contract does not prove that multi document order sets
// text occlusion. Retain input order, preserve design intent as evidence, and
// gate only temporally AND spatially overlapping pairs with different intent.
export function checkLayerOcclusion(nodes, probeOnly) {
  const checks=[];
  for(let i=0;i<nodes.length;i++) for(let j=i+1;j<nodes.length;j++) {
    const a=nodes[i],b=nodes[j];
    if(a.event.start_ms>=b.event.end_ms||b.event.start_ms>=a.event.end_ms)continue;
    if(a.desired_z_order===undefined&&b.desired_z_order===undefined||a.desired_z_order===b.desired_z_order)continue;
    const pair=[a.event.id,b.event.id];
    const zKnown=a.desired_z_order!==undefined&&b.desired_z_order!==undefined;
    const front=zKnown?(a.desired_z_order>b.desired_z_order?a:b):null,back=zKnown?(front===a?b:a):null;
    if(probeOnly){checks.push({pair,desired_front_id:front?.event.id??null,status:'requires_spatial_measurement_and_if_overlapping_occlusion_readback',native_z_order_emitted:false});continue;}
    const x=a.probe.lifecycle_bbox,y=b.probe.lifecycle_bbox;
    if(x.right<=y.left||y.right<=x.left||x.bottom<=y.top||y.bottom<=x.top){checks.push({pair,status:'measured_nonoverlap_no_occlusion_dependency'});continue;}
    if(!zKnown)fail('overlapping_text_layer_intent_missing: '+pair.join(','));
    const proof=a.probe.occlusion_order_evidence;
    const hashes=nodes.filter(n=>pair.includes(n.event.id)).map(n=>n.measurement_request.render_contract_sha256).sort();
    if(!proof||!jsonEq(proof,b.probe.occlusion_order_evidence)||proof.front_id!==front.event.id||proof.back_id!==back.event.id
      ||!nonempty(proof.canonical_readback_ref)||!nonempty(proof.render_evidence_ref)||!jsonEq(proof.render_contract_sha256s,hashes))fail('native_text_occlusion_order_unverified: '+back.event.id+' behind '+front.event.id);
    checks.push({pair,desired_front_id:front.event.id,status:'observed_occlusion_order_matches',canonical_readback_ref:proof.canonical_readback_ref,render_evidence_ref:proof.render_evidence_ref});
  }
  return checks;
}
