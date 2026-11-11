import { sha256 } from './vendor/planner.mjs';
import { validateLayerTemplate } from './vendor/layer-planner.mjs';
import { parseCanonicalXml,descendants } from './vendor/xml-read.mjs';

const fail=m=>{throw Error(m);};
const object=v=>v&&typeof v==='object'&&!Array.isArray(v);
const nonempty=v=>typeof v==='string'&&v.trim().length>0;
const int=(v,min=0)=>Number.isSafeInteger(v)&&v>=min;
const strict=(v,allowed,at)=>{if(!object(v)||Object.keys(v).some(k=>!allowed.includes(k)))fail('unsupported_fields:'+at);};
const utf16Boundary=(text,index)=>int(index)&&index<=text.length&&(index===0||index===text.length||!(text.charCodeAt(index-1)>=0xD800&&text.charCodeAt(index-1)<=0xDBFF&&text.charCodeAt(index)>=0xDC00&&text.charCodeAt(index)<=0xDFFF));
const makeKeywordAnchors=(cueId,text)=>{let offset=0,index=0;return [...text].map(value=>{const start=offset;offset+=value.length;return{id:cueId+'k'+(++index),text:value,range:[start,offset]};});};
const resolveKeywordAnchorRange=(cue,keyword)=>{
  if(!object(keyword)||Object.keys(keyword).some(key=>!['from_anchor','to_anchor'].includes(key))||!nonempty(keyword.from_anchor)||!nonempty(keyword.to_anchor))return{ok:false,reason:'invalid_anchor_fields'};
  if(!Array.isArray(cue.keyword_anchors)||!cue.keyword_anchors.length)fail('keyword_anchor_ledger_invalid:'+cue.id);
  let offset=0;const anchors=cue.keyword_anchors;
  for(let index=0;index<anchors.length;index++){
    const anchor=anchors[index];strict(anchor,['id','text','range'],'keyword_anchor');
    if(anchor.id!==cue.id+'k'+(index+1)||typeof anchor.text!=='string'||!anchor.text.length||!Array.isArray(anchor.range)||anchor.range.length!==2||anchor.range[0]!==offset||anchor.range[1]!==offset+anchor.text.length||cue.text.slice(anchor.range[0],anchor.range[1])!==anchor.text)fail('keyword_anchor_ledger_invalid:'+cue.id);
    offset=anchor.range[1];
  }
  if(offset!==cue.text.length)fail('keyword_anchor_ledger_invalid:'+cue.id);
  const from=anchors.findIndex(anchor=>anchor.id===keyword.from_anchor),to=anchors.findIndex(anchor=>anchor.id===keyword.to_anchor);
  if(from<0||to<from)return{ok:false,reason:'unknown_or_reversed_anchor'};
  return{ok:true,range:[anchors[from].range[0],anchors[to].range[1]]};
};
export const stable=v=>JSON.stringify(v,(_,x)=>object(x)?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a.localeCompare(b))):x);
export const HELPER='plan_caption_layers';
// Treat each serialized UTF-8 byte as at most one token. This is deliberately
// conservative for both ASCII JSON and CJK text, and makes page membership a
// function of the actual input/output shape rather than a fixed cue count.
const serializedTokenCeiling=value=>Buffer.byteLength(JSON.stringify(value));
const outputEnvelope=cues=>({schema:'studio.edit.speaker-cut.caption-layer-decisions.v1',decisionComplete:true,cues:cues.flatMap(cue=>[{cue_id:cue.id,segments:cue.units.map(unit=>({from_unit:unit.id,to_unit:unit.id,role_id:'cn_center',translation:{role_id:'en_center',text:'W'.repeat(Math.max(1,[...unit.text].length*2))},keywords:[],emphasis:[],hold_to_cue_end:false})),reason:'semantic layout decision'}]),titles:[],user_labels:[]});

function semanticPages(modelInput,paginationBudget) {
  if(!object(paginationBudget)||!int(paginationBudget.maximumInputTokens,1)||!int(paginationBudget.maximumOutputTokens,1)||!int(paginationBudget.maximumCuesPerPage,1))fail('semantic_pagination_budget_required');
  const common={...modelInput,cues:undefined};delete common.cues;
  const chunks=[];let current=[];
  const pageValue=cues=>({...common,cue_ids:cues.map(cue=>cue.id),cues,pagination:{pageIndex:999,pageCount:999,titlePolicy:'first_page_only',userLabelPolicy:'page_local',crossPageHold:false},limits:{...modelInput.limits,single_page:false,paging_policy:'serialized_utf8_token_ceiling',maximum_cues_per_page:paginationBudget.maximumCuesPerPage,maximum_input_tokens:paginationBudget.maximumInputTokens,maximum_output_tokens:paginationBudget.maximumOutputTokens}});
  const fits=cues=>cues.length<=paginationBudget.maximumCuesPerPage&&serializedTokenCeiling(pageValue(cues))<=paginationBudget.maximumInputTokens&&serializedTokenCeiling(outputEnvelope(cues))<=paginationBudget.maximumOutputTokens;
  for(const cue of modelInput.cues){const next=[...current,cue];if(!fits(next)){if(!current.length)fail('semantic_candidate_cue_exceeds_page_limit');chunks.push(current);current=[cue];if(!fits(current))fail('semantic_candidate_cue_exceeds_page_limit');}else current=next;}
  if(current.length||!chunks.length)chunks.push(current);
  const pageCount=chunks.length;
  const pages=chunks.map((cues,pageIndex)=>({...common,cue_ids:cues.map(cue=>cue.id),cues,pagination:{pageIndex,pageCount,titlePolicy:pageIndex===0?'first_page_only':'none',userLabelPolicy:'page_local',crossPageHold:false,negationCrossBudget:pageIndex<3?1:0},limits:{...modelInput.limits,single_page:false,paging_policy:'serialized_utf8_token_ceiling',maximum_cues_per_page:paginationBudget.maximumCuesPerPage,maximum_input_tokens:paginationBudget.maximumInputTokens,maximum_output_tokens:paginationBudget.maximumOutputTokens,estimated_input_tokens:serializedTokenCeiling(pageValue(cues)),estimated_output_tokens:serializedTokenCeiling(outputEnvelope(cues))}}));
  const flattened=pages.flatMap(page=>page.cues);
  if(flattened.length!==modelInput.cues.length||flattened.some((cue,index)=>cue.id!==modelInput.cues[index].id))fail('semantic_page_partition_incomplete');
  for(const [index,page] of pages.entries()){
    if(!page.cues.length||page.cues.length>paginationBudget.maximumCuesPerPage||page.pagination.pageIndex!==index||page.pagination.pageCount!==pageCount||page.cue_ids.length!==page.cues.length||page.cue_ids.some((id,cueIndex)=>id!==page.cues[cueIndex].id))fail('semantic_page_metadata_incomplete:'+index);
    if(serializedTokenCeiling(page)>paginationBudget.maximumInputTokens||serializedTokenCeiling(outputEnvelope(page.cues))>paginationBudget.maximumOutputTokens)fail('semantic_page_budget_exceeded:'+index);
    try{if(stable(JSON.parse(JSON.stringify(page)))!==stable(page))fail('semantic_page_json_roundtrip_changed:'+index);}catch{fail('semantic_page_json_invalid:'+index);}
  }
  return pages;
}

function validatePageDecision(page,result,index,{keywordAddressPolicy='legacy'}={}) {
  if(!['legacy','red_character_anchor_range'].includes(keywordAddressPolicy))fail('semantic_page_keyword_policy_invalid');
  const cueIds=new Set(page.cues.map(cue=>cue.id));
  for(let cueIndex=0;cueIndex<page.cues.length;cueIndex++){
    const source=page.cues[cueIndex],decision=result.cues[cueIndex];
    strict(decision,['cue_id','segments','reason'],'page_cue_decision');
    if(decision.cue_id!==source.id||!Array.isArray(decision.segments)||!decision.segments.length||!nonempty(decision.reason))fail('semantic_page_cue_format_incomplete:'+index+':'+source.id);
    let at=0;
    for(const segment of decision.segments){
      strict(segment,['from_unit','to_unit','role_id','translation','keywords','emphasis','hold_to_cue_end','hold_through_cue_id'],'page_segment');
      const from=source.units.findIndex(unit=>unit.id===segment.from_unit),to=source.units.findIndex(unit=>unit.id===segment.to_unit);
      if(from!==at||to<from)fail('semantic_page_unit_coverage_incomplete:'+index+':'+source.id);
      at=to+1;
      if(!nonempty(segment.role_id)||!Array.isArray(segment.keywords)||!Array.isArray(segment.emphasis)||typeof segment.hold_to_cue_end!=='boolean')fail('semantic_page_segment_format_incomplete:'+index+':'+source.id);
      if(page.role_catalog[segment.role_id]?.source_kind!==page.source_mode.replace('official_current_caption_snapshot','current_caption').replace('recognized_asr','asr'))fail('semantic_page_segment_role_invalid:'+index+':'+source.id);
      strict(segment.translation,['role_id','text'],'page_translation');
      if(!nonempty(segment.translation.role_id)||!nonempty(segment.translation.text)||page.translation_role_pairs[segment.role_id]!==segment.translation.role_id)fail('semantic_page_translation_incomplete:'+index+':'+source.id);
      const segmentRange=[source.units[from].range[0],source.units[to].range[1]],keywordRanges=[];
      for(const keyword of segment.keywords){
        if(keywordAddressPolicy==='red_character_anchor_range'){
          const resolved=resolveKeywordAnchorRange(source,keyword);if(!resolved.ok)continue;const range=resolved.range;
          if(range[0]<segmentRange[0]||range[1]>segmentRange[1]||!utf16Boundary(source.text,range[0])||!utf16Boundary(source.text,range[1])||!nonempty(source.text.slice(range[0],range[1])))continue;
          if(keywordRanges.some(([start,end])=>range[0]<end&&range[1]>start))continue;keywordRanges.push(range);
        }else if(keyword?.text!==undefined){strict(keyword,['text','occurrence'],'page_exact_keyword');if(!nonempty(keyword.text)||!int(keyword.occurrence,1))fail('semantic_page_keyword_format_incomplete:'+index+':'+source.id);}
        else{strict(keyword,['from_unit','to_unit'],'page_keyword');if(!nonempty(keyword.from_unit)||!nonempty(keyword.to_unit))fail('semantic_page_keyword_format_incomplete:'+index+':'+source.id);}
      }
      for(const emphasis of segment.emphasis){strict(emphasis,['role_id','from_unit','to_unit'],'page_emphasis');if(!nonempty(emphasis.role_id)||!nonempty(emphasis.from_unit)||!nonempty(emphasis.to_unit))fail('semantic_page_emphasis_format_incomplete:'+index+':'+source.id);}
      if(segment.hold_through_cue_id!==undefined&&(!nonempty(segment.hold_through_cue_id)||page.pagination.crossPageHold!==true&&!cueIds.has(segment.hold_through_cue_id)))fail('semantic_page_hold_target_invalid:'+index+':'+source.id);
    }
    if(at!==source.units.length)fail('semantic_page_unit_coverage_incomplete:'+index+':'+source.id);
  }
  if(result.titles.length>2)fail('semantic_page_title_format_incomplete:'+index);
  for(const title of result.titles){
    strict(title,['role_id','text','parent_cue_id','from_cue_id','to_cue_id','start_at_video_start'],'page_title');
    if(!nonempty(title.role_id)||!nonempty(title.text)||!cueIds.has(title.parent_cue_id)||!cueIds.has(title.from_cue_id)||!cueIds.has(title.to_cue_id)||typeof title.start_at_video_start!=='boolean')fail('semantic_page_title_format_incomplete:'+index);
  }
  const userTextIds=new Set(page.user_texts.map(value=>value.id));
  for(const label of result.user_labels){
    strict(label,['user_text_id','from_cue_id','to_cue_id'],'page_user_label');
    if(!userTextIds.has(label.user_text_id)||!cueIds.has(label.from_cue_id)||!cueIds.has(label.to_cue_id))fail('semantic_page_user_label_format_incomplete:'+index);
  }
}

export function validateSemanticPageEvidence(ledger,evidence,index,{expectedHelperId=HELPER,expectedContract=null,keywordAddressPolicy='legacy'}={}) {
  if(ledger?.schema!=='speaker-cut-caption-semantic-ledger/v1'||!Array.isArray(ledger.model_pages)||!ledger.model_pages.length)fail('semantic_page_ledger_required');
  if(!Number.isSafeInteger(index)||index<0||index>=ledger.model_pages.length)fail('semantic_page_index_invalid');
  const page=ledger.model_pages[index],result=evidence?.result;
  if(evidence?.schema!=='custom-agent.skill-model-evidence.v3'||evidence.helperId!==expectedHelperId||!jsonEq(evidence.input,page))fail('semantic_page_evidence_input_or_helper_mismatch:'+index);
  if(expectedContract&&Object.entries(expectedContract).some(([k,v])=>evidence.contract?.[k]!==v))fail('semantic_page_model_contract_mismatch:'+index);
  strict(result,['schema','decisionComplete','cues','titles','user_labels'],'page_model_result');
  if(result.schema!=='studio.edit.speaker-cut.caption-layer-decisions.v1'||result.decisionComplete!==true||!Array.isArray(result.cues)||!Array.isArray(result.titles)||!Array.isArray(result.user_labels))fail('incomplete_semantic_page_decisions:'+index);
  if(result.cues.length!==page.cues.length||result.cues.some((cue,cueIndex)=>cue?.cue_id!==page.cues[cueIndex]?.id))fail('semantic_page_cue_coverage_incomplete:'+index);
  validatePageDecision(page,result,index,{keywordAddressPolicy});
  if(index>0&&result.titles.length)fail('semantic_titles_only_allowed_on_first_page');
  return evidence;
}

export function mergeSemanticPageEvidence(ledger,evidences,{expectedHelperId=HELPER,expectedContract=null,keywordAddressPolicy='legacy'}={}) {
  if(!Array.isArray(evidences)||evidences.length!==ledger?.model_pages?.length)fail('semantic_page_evidence_count_mismatch');
  const bindingContractKeys=new Set(['bindingVersion','bindingContractHash','expectedSequenceHash']);
  const commonContract=value=>Object.fromEntries(Object.entries(value??{}).filter(([key])=>!bindingContractKeys.has(key)));
  const cues=[],titles=[],userLabels=[];let contract=null;
  for(let i=0;i<evidences.length;i++){
    const evidence=validateSemanticPageEvidence(ledger,evidences[i],i,{expectedHelperId,expectedContract,keywordAddressPolicy}),result=evidence.result;
    if(i===0)contract=commonContract(evidence.contract);else if(!jsonEq(commonContract(evidence.contract),contract))fail('semantic_page_model_contract_changed:'+i);
    cues.push(...result.cues);titles.push(...result.titles);userLabels.push(...result.user_labels);
  }
  if(titles.length>2)fail('semantic_title_budget_exceeded');
  return{schema:'custom-agent.skill-model-evidence.v3',helperId:expectedHelperId,contract,input:ledger.model_input,result:{schema:'studio.edit.speaker-cut.caption-layer-decisions.v1',decisionComplete:true,cues,titles,user_labels:userLabels},pageEvidenceSha256:evidences.map(e=>sha256(stable(e)))};
}

function timeline(root,{clipOfficialSubtitleTail=false}={}) {
  const windows=new Map(),mains=root.children.filter(n=>n.tag==='main');if(mains.length!==1)fail('one_canonical_main_required');
  const subtitleTimingAdjustments=[];
  let cursor=0;
  for(const clip of mains[0].children) {
    const ts=clip.children.filter(n=>n.tag==='time');const d=Number(ts[0]?.attrs.duration);
    if(!['video','image'].includes(clip.tag)||ts.length!==1||!Number.isFinite(d)||d<=0||!nonempty(clip.attrs.id))fail('canonical_main_duration_required');
    if(ts[0].attrs.start!==undefined&&Number(ts[0].attrs.start)!==cursor)fail('main_absolute_start_conflicts_with_order');
    windows.set(clip.attrs.id,{start_ms:cursor,end_ms:cursor+d});cursor+=d;
  }
  function cueTime(node) {
    const times=node.children.filter(n=>n.tag==='time');if(times.length!==1)fail('subtitle_time_required');const t=times[0].attrs;
    // Shared layer planner accepts only absolute current subtitle windows. Do not rewrite canonical XML.
    if(t.start===undefined||t.duration===undefined)fail('anchored_subtitle_requires_verified_shared_resolver');
    const start=Number(t.start),sourceEnd=start+Number(t.duration);
    if(!int(start)||!int(sourceEnd,start+1))fail('invalid_cleaned_subtitle_time');
    let end=sourceEnd;
    if(sourceEnd>cursor){const tailClipMs=sourceEnd-cursor;if(start>=cursor||!clipOfficialSubtitleTail)fail('invalid_cleaned_subtitle_time');end=cursor;subtitleTimingAdjustments.push({subtitle_id:node.attrs.id,source_end_ms:sourceEnd,adjusted_end_ms:end,tail_clip_ms:tailClipMs,reason:'official_caption_tail_clipped_to_main'});}
    if(end<=start)fail('invalid_cleaned_subtitle_time');return {start_ms:start,end_ms:end};
  }
  function anchors(start,end) {
    const first=[...windows].find(([,w])=>w.start_ms<=start&&start<w.end_ms);
    const last=[...windows].find(([,w])=>w.start_ms<end&&end<=w.end_ms);
    if(!first||!last)fail('event_anchor_not_in_cleaned_main');return {start_anchor_id:first[0],end_anchor_id:last[0]};
  }
  return {windows,total_ms:cursor,cueTime,anchors,subtitleTimingAdjustments};
}

/** Prepare a frozen semantic task from current recognized subtitles, never old ASR times. */
export function prepareSemantics(template,xml,context,alignedWords=null,options={}) {
  validateLayerTemplate(template,options);
  strict(context,['canonical_draft_ref','cleanup_result_ref','runtime_fingerprint','caption_provenance_ref','ratio','subtitle_ids','word_alignment_ref','user_texts','allow_cross_cue_hold','source_mode','source_snapshot_ref','canonical_revision'],'context');
  const sourceMode=context.source_mode??'recognized_asr';
  if(!['recognized_asr','official_current_caption_snapshot'].includes(sourceMode))fail('unsupported_caption_source_mode');
  for(const k of ['canonical_draft_ref','caption_provenance_ref'])if(!nonempty(context[k]))fail('missing_context:'+k);
  if(sourceMode==='official_current_caption_snapshot') {
    if(!nonempty(context.source_snapshot_ref)||!nonempty(context.canonical_revision)||context.caption_provenance_ref!==context.source_snapshot_ref)fail('current_caption_official_snapshot_binding_required');
    if(context.cleanup_result_ref!==undefined)fail('current_caption_mode_does_not_claim_cleanup');
  } else {for(const k of ['cleanup_result_ref','runtime_fingerprint'])if(!nonempty(context[k]))fail('missing_context:'+k);}
  if(!['9:16','16:9','3:4'].includes(context.ratio)||!Array.isArray(context.subtitle_ids)||!context.subtitle_ids.length||new Set(context.subtitle_ids).size!==context.subtitle_ids.length)fail('explicit_recognized_subtitle_ids_required');
  const root=parseCanonicalXml(xml),clock=timeline(root,{clipOfficialSubtitleTail:sourceMode==='official_current_caption_snapshot'}),allSub=descendants(root,'subtitle'),byId=new Map();
  const allIds=[];const collect=n=>{if(n.attrs.id)allIds.push(n.attrs.id);n.children.forEach(collect);};collect(root);if(new Set(allIds).size!==allIds.length)fail('duplicate_canonical_id');
  allSub.forEach(n=>byId.set(n.attrs.id,n));
  if(alignedWords!==null) {
    strict(alignedWords,['schema','canonical_draft_ref','canonical_xml_sha256','cues'],'aligned_words');
    if(alignedWords.schema!=='hub-cleaned-word-alignment/v1'||alignedWords.canonical_draft_ref!==context.canonical_draft_ref||alignedWords.canonical_xml_sha256!==sha256(xml)||!nonempty(context.word_alignment_ref)||!Array.isArray(alignedWords.cues))fail('post_cleanup_word_alignment_required');
  }
  const wordMap=new Map();for(const c of alignedWords?.cues??[]){strict(c,['subtitle_id','words'],'word_cue');if(wordMap.has(c.subtitle_id)||!Array.isArray(c.words)||!c.words.length)fail('duplicate_or_invalid_word_cue');wordMap.set(c.subtitle_id,c.words);}
  let serial=0;const cues=context.subtitle_ids.map((id,index)=>{
    const node=byId.get(id);if(!node)fail('recognized_subtitle_not_current');
    const text=descendants(node,'sub').map(n=>n.attrs.text??'').join('');if(!nonempty(text))fail('empty_recognized_subtitle');
    const time=clock.cueTime(node),words=wordMap.get(id);let units=[];
    if(words) {
      let offset=0,lastEnd=time.start_ms;
      for(const w of words) {
        strict(w,['text','start_ms','end_ms','source_word_ref'],'word');
        if(!nonempty(w.text)||!nonempty(w.source_word_ref)||!int(w.start_ms,time.start_ms)||!int(w.end_ms,w.start_ms+1)||w.end_ms>time.end_ms||w.start_ms<lastEnd)fail('word_alignment_time_invalid');
        units.push({id:'u'+(++serial),text:w.text,range:[offset,offset+w.text.length],start_ms:w.start_ms,end_ms:w.end_ms,source_word_ref:w.source_word_ref});offset+=w.text.length;lastEnd=w.end_ms;
      }
      if(words.map(w=>w.text).join('')!==text)fail('word_alignment_text_not_exact');
    } else units=[{id:'u'+(++serial),text,range:[0,text.length],...time}];
    const cueId='c'+(index+1);
    return {id:cueId,subtitle_id:id,text,...time,granularity:words?'verified_word':'whole_cue',units,keyword_anchors:makeKeywordAnchors(cueId,text)};
  });
  if(cues.some((c,i)=>i>0&&c.start_ms<cues[i-1].start_ms))fail('subtitle_input_order_not_timeline_order');
  const userTexts=context.user_texts??[];if(!Array.isArray(userTexts))fail('invalid_user_texts');
  for(const u of userTexts){strict(u,['id','role_id','text','evidence_ref'],'user_text');if(!nonempty(u.id)||!nonempty(u.text)||!nonempty(u.evidence_ref)||template.roles[u.role_id]?.source_kind!=='user_text')fail('user_text_requires_exact_provenance');}
  if(new Set(userTexts.map(u=>u.id)).size!==userTexts.length)fail('duplicate_user_text_id');
  const roles=Object.fromEntries(Object.entries(template.roles).map(([id,r])=>[id,{host:r.host,source_kind:r.source_kind,mode:r.mode,has_keyword_style:!!r.keywordStyle,resource_purpose:template.resources[r.templateSlot]?.purpose??null}]));
  // Current captions are authoritative edit inputs, not a claim that ASR or cleanup ran in this invocation.
  if(sourceMode==='official_current_caption_snapshot')for(const r of Object.values(roles)){if(r.source_kind==='asr')r.source_kind='current_caption';else if(r.source_kind==='asr_emphasis')r.source_kind='current_caption_emphasis';}
  const translationPairs={};for(const [id,r] of Object.entries(roles))if(['asr','current_caption'].includes(r.source_kind)){const counterpart=id==='cn'?'en':id.startsWith('cn_')?'en_'+id.slice(3):null;if(counterpart&&roles[counterpart]?.source_kind==='translation')translationPairs[id]=counterpart;}
  const modelInput={schema:'studio.edit.speaker-cut.caption-layer-input.v1',template_id:template.id,template_sha256:sha256(stable(template)),canonical_xml_sha256:sha256(xml),source_mode:sourceMode,source_snapshot_ref:context.source_snapshot_ref??null,role_catalog:roles,translation_role_pairs:translationPairs,reference_behaviors:template.reference.observedBehaviors,cues,user_texts:userTexts,capabilities:{word_splitting:cues.some(c=>c.granularity==='verified_word'),cross_cue_hold:context.allow_cross_cue_hold===true},limits:{single_page:false,paging_policy:'serialized_utf8_token_ceiling'}};
  const modelPages=semanticPages(modelInput,options.paginationBudget);
  const ledger={schema:'speaker-cut-caption-semantic-ledger/v1',template_sha256:modelInput.template_sha256,context,canonical_xml_sha256:sha256(xml),model_input:modelInput,model_pages:modelPages,main_windows:[...clock.windows],total_ms:clock.total_ms,subtitle_timing_adjustments:clock.subtitleTimingAdjustments,test_only:template.reference.kind==='synthetic'};
  return {ledger,pages:modelPages.map(input=>({input})),page:{input:modelPages[0]},summary:{helper_id:HELPER,cue_count:cues.length,page_count:modelPages.length,whole_cue_count:cues.filter(c=>c.granularity==='whole_cue').length,word_aligned_cue_count:cues.filter(c=>c.granularity==='verified_word').length,subtitle_timing_adjustment_count:clock.subtitleTimingAdjustments.length,live_verified:false,evaluation:'incomplete'}};
}

/** Model selects semantics only. All text slices and times are compiled from the frozen ledger. */
export function compileSemanticCandidate(template,ledger,evidence,xml,{expectedHelperId=HELPER,keywordAddressPolicy='legacy'}={}) {
  if(!['legacy','red_character_anchor_range'].includes(keywordAddressPolicy)||(keywordAddressPolicy!=='legacy'&&(expectedHelperId!=='plan_red_reference_layers'||template.id!=='kaipai_advanced_red')))fail('keyword_locator_policy_not_authorized');
  const keywordRangeResolutions=[],keywordRangeRejections=[];
  if(expectedHelperId!==HELPER&&!(expectedHelperId==='plan_red_reference_layers'&&template.id==='kaipai_advanced_red'))fail('unexpected_semantic_helper_contract');
  if(ledger.schema!=='speaker-cut-caption-semantic-ledger/v1'||ledger.canonical_xml_sha256!==sha256(xml)||ledger.template_sha256!==sha256(stable(template)))fail('stale_semantic_ledger');
  if(evidence?.schema!=='custom-agent.skill-model-evidence.v3'||evidence.helperId!==expectedHelperId||!jsonEq(evidence.input,ledger.model_input))fail('semantic_evidence_input_or_helper_mismatch');
  const result=evidence.result;strict(result,['schema','decisionComplete','cues','titles','user_labels'],'model_result');
  if(result.schema!=='studio.edit.speaker-cut.caption-layer-decisions.v1'||result.decisionComplete!==true||!Array.isArray(result.cues)||!Array.isArray(result.titles)||!Array.isArray(result.user_labels))fail('incomplete_semantic_decisions');
  const original=ledger.model_input.cues,byId=new Map(original.map(c=>[c.id,c])),currentCaption=ledger.context.source_mode==='official_current_caption_snapshot',currentRoot=parseCanonicalXml(xml),clock=timeline(currentRoot,{clipOfficialSubtitleTail:currentCaption}),currentSubtitles=new Map(descendants(currentRoot,'subtitle').map(node=>[node.attrs.id,node]));
  for(const cue of original){const node=currentSubtitles.get(cue.subtitle_id);if(!node)fail('recognized_subtitle_not_current');const time=clock.cueTime(node);if(time.start_ms!==cue.start_ms||time.end_ms!==cue.end_ms)fail('subtitle_time_changed');}
  if(result.cues.length!==original.length)fail('semantic_cue_coverage_incomplete');
  if(!jsonEq(clock.subtitleTimingAdjustments,ledger.subtitle_timing_adjustments??[]))fail('subtitle_timing_adjustment_changed');
  const sourceSpecs=original.map(c=>({key:'asr_'+c.id,kind:currentCaption?'current_caption':'asr',text:c.text,subtitle_id:c.subtitle_id,provenance:{caption_provenance_ref:ledger.context.caption_provenance_ref,canonical_xml_sha256:ledger.canonical_xml_sha256,...(currentCaption?{source_mode:'official_current_caption_snapshot',source_snapshot_ref:ledger.context.source_snapshot_ref}: {})}}));
  const events=[],analysis=[];let eventIndex=0;
  const push=(roleId,text,key,range,start,end,extra={})=>{
    const role=template.roles[roleId];if(!role)fail('unknown_semantic_role');
    const id='kp_'+template.id.slice(0,45)+'_'+String(++eventIndex).padStart(4,'0');
    events.push({id,role:roleId,text,source_key:key,source_range:range,start_ms:start,end_ms:end,...clock.anchors(start,end),probe_id:'probe_'+id,...extra});
  };
  const span=(cue,from,to)=>{const a=cue.units.findIndex(u=>u.id===from),b=cue.units.findIndex(u=>u.id===to);if(a<0||b<a)fail('semantic_unit_span_outside_cue');return {a,b,range:[cue.units[a].range[0],cue.units[b].range[1]],units:cue.units.slice(a,b+1)};};
  const keyword=(text,localStart,localEnd)=>{
    const value=text.slice(localStart,localEnd);let offset=0,count=0;while(offset<=localStart){const found=text.indexOf(value,offset);if(found<0||found>localStart)fail('keyword_occurrence_unrepresentable');count++;if(found===localStart)return {text:value,occurrence:count};offset=found+value.length;}fail('keyword_occurrence_unrepresentable');
  };
  for(let i=0;i<original.length;i++) {
    const decision=result.cues[i],cue=original[i];strict(decision,['cue_id','segments','reason'],'cue_decision');
    if(decision.cue_id!==cue.id||!Array.isArray(decision.segments)||!decision.segments.length||!nonempty(decision.reason))fail('semantic_cue_order_or_reason_missing');
    let at=0;
    for(const [segmentIndex,s] of decision.segments.entries()) {
      strict(s,['from_unit','to_unit','role_id','translation','keywords','emphasis','hold_to_cue_end','hold_through_cue_id'],'segment');
      const slice=span(cue,s.from_unit,s.to_unit);if(slice.a!==at)fail('semantic_unit_gap_overlap_or_reorder');at=slice.b+1;
      if(template.roles[s.role_id]?.source_kind!=='asr')fail('cn_role_must_use_asr');
      if(s.hold_to_cue_end!==undefined&&typeof s.hold_to_cue_end!=='boolean')fail('invalid_hold_flag');
      const start=slice.a===0?cue.start_ms:slice.units[0].start_ms;
      let end=s.hold_to_cue_end===true||slice.b===cue.units.length-1?cue.end_ms:slice.units.at(-1).end_ms;const extra={};
      if(s.hold_through_cue_id!==undefined) {
        if(ledger.model_input.capabilities.cross_cue_hold!==true)fail('cross_cue_hold_requires_lifecycle_extension');
        const to=byId.get(s.hold_through_cue_id),targetIndex=original.findIndex(c=>c.id===s.hold_through_cue_id);
        if(!to||targetIndex<=i||to.start_ms<cue.end_ms||to.end_ms<=cue.end_ms)fail('invalid_hold_through_cue');end=to.end_ms;extra.hold_through_source_key='asr_'+to.id;
      }
      const text=cue.text.slice(...slice.range),kw=[],keywordRanges=[];
      if(s.keywords!==undefined&&!Array.isArray(s.keywords))fail('keywords_must_be_array');
      for(const [keywordIndex,k] of (s.keywords??[]).entries()) {
        let a,b;
        if(keywordAddressPolicy==='red_character_anchor_range'){
          const reject=reason=>keywordRangeRejections.push({cueId:cue.id,segmentIndex,keywordIndex,reason,...(object(k)&&nonempty(k.from_anchor)?{fromAnchor:k.from_anchor}:{}),...(object(k)&&nonempty(k.to_anchor)?{toAnchor:k.to_anchor}:{})});
          if(!template.roles[s.role_id].keywordStyle){reject('keyword_style_unavailable');continue;}
          const resolved=resolveKeywordAnchorRange(cue,k);if(!resolved.ok){reject(resolved.reason);continue;}const range=resolved.range;
          if(range[0]<slice.range[0]||range[1]>slice.range[1]||!utf16Boundary(cue.text,range[0])||!utf16Boundary(cue.text,range[1])||!nonempty(cue.text.slice(range[0],range[1]))){reject('outside_final_segment');continue;}
          if(range[0]===slice.range[0]&&range[1]===slice.range[1]){reject('full_segment_keyword_disallowed');continue;}
          a=range[0]-slice.range[0];b=range[1]-slice.range[0];keywordRangeResolutions.push({cueId:cue.id,segmentIndex,keywordIndex,fromAnchor:k.from_anchor,toAnchor:k.to_anchor,rangeUtf16:[...range],finalSegmentSha256:sha256(text)});
        }else if(k?.text!==undefined) {
          if(!template.roles[s.role_id].keywordStyle)fail('keyword_style_missing');
          strict(k,['text','occurrence'],'exact_keyword');if(!nonempty(k.text)||!int(k.occurrence,1))fail('invalid_exact_keyword');
          let offset=0;for(let n=0;n<k.occurrence;n++){a=text.indexOf(k.text,offset);if(a<0)fail('keyword_not_in_final_segment');offset=a+k.text.length;}b=a+k.text.length;
        } else {
          if(!template.roles[s.role_id].keywordStyle)fail('keyword_style_missing');
          strict(k,['from_unit','to_unit'],'keyword');const ks=span(cue,k.from_unit,k.to_unit);if(ks.a<slice.a||ks.b>slice.b)fail('keyword_outside_segment');a=ks.range[0]-slice.range[0];b=ks.range[1]-slice.range[0];
        }
        if(keywordRanges.some(([start,end])=>a<end&&b>start)){
          if(keywordAddressPolicy==='red_character_anchor_range'){keywordRangeResolutions.pop();keywordRangeRejections.push({cueId:cue.id,segmentIndex,keywordIndex,reason:'overlapping_keyword',fromAnchor:k.from_anchor,toAnchor:k.to_anchor});continue;}
          fail('overlapping_static_keywords');
        }
        keywordRanges.push([a,b]);kw.push(keyword(text,a,b));
      }
      push(s.role_id,text,'asr_'+cue.id,slice.range,start,end,{...extra,...(kw.length?{keywords:kw}:{})});
      const requiredTranslationRole=ledger.model_input.translation_role_pairs[s.role_id];if(requiredTranslationRole&&s.translation?.role_id!==requiredTranslationRole)fail('required_bilingual_translation_missing_or_wrong_role');
      if(s.translation!==undefined) {
        strict(s.translation,['role_id','text'],'translation');if(template.roles[s.translation.role_id]?.source_kind!=='translation'||!nonempty(s.translation.text))fail('invalid_translation_role_or_text');
        const key=`translation_${cue.id}_${segmentIndex}`;sourceSpecs.push({key,kind:'translation',text:s.translation.text,parent_source_key:'asr_'+cue.id,model_output_key:'semantic_result'});
        push(s.translation.role_id,s.translation.text,key,[0,s.translation.text.length],start,end,extra);
      }
      for(const e of s.emphasis??[]) {
        strict(e,['role_id','from_unit','to_unit'],'emphasis');if(template.roles[e.role_id]?.source_kind!=='asr_emphasis')fail('invalid_emphasis_role');const es=span(cue,e.from_unit,e.to_unit);if(es.a<slice.a||es.b>slice.b)fail('emphasis_outside_segment');
        // An overlay's own onset follows its verified unit, not its parent segment.
        const emphasisStart=es.units[0].start_ms;
        const emphasisEnd=extra.hold_through_source_key||s.hold_to_cue_end===true?end:es.units.at(-1).end_ms;
        push(e.role_id,cue.text.slice(...es.range),'asr_'+cue.id,es.range,emphasisStart,emphasisEnd,extra);
      }
    }
    if(at!==cue.units.length)fail('semantic_unit_coverage_incomplete');analysis.push({cue_id:cue.id,reason:decision.reason,segment_count:decision.segments.length});
  }
  const titleRoles=new Set();for(const [i,t] of result.titles.entries()) {
    strict(t,['role_id','text','parent_cue_id','from_cue_id','to_cue_id','start_at_video_start'],'derived_title');
    if(template.roles[t.role_id]?.source_kind!=='derived_text'||!nonempty(t.text)||!byId.has(t.parent_cue_id)||typeof t.start_at_video_start!=='boolean')fail('derived_title_requires_source_and_role');
    if(titleRoles.has(t.role_id))fail('duplicate_derived_title_role');titleRoles.add(t.role_id);
    const first=byId.get(t.from_cue_id),last=byId.get(t.to_cue_id);if(!first||!last||last.end_ms<=first.start_ms)fail('invalid_title_cue_window');
    const key='title_'+i;sourceSpecs.push({key,kind:'derived_text',text:t.text,parent_source_key:'asr_'+t.parent_cue_id,model_output_key:'semantic_result'});
    push(t.role_id,t.text,key,[0,t.text.length],t.start_at_video_start?0:first.start_ms,last.end_ms);
  }
  for(const [i,u] of result.user_labels.entries()) {
    strict(u,['user_text_id','from_cue_id','to_cue_id'],'user_label');const source=ledger.model_input.user_texts.find(s=>s.id===u.user_text_id),first=byId.get(u.from_cue_id),last=byId.get(u.to_cue_id);
    if(!source||!first||!last||last.end_ms<=first.start_ms)fail('missing_true_user_text_or_window');const key='user_'+i;sourceSpecs.push({key,kind:'user_text',text:source.text,provenance:{user_evidence_ref:source.evidence_ref}});push(source.role_id,source.text,key,[0,source.text.length],first.start_ms,last.end_ms);
  }
  return {...(keywordRangeResolutions.length?{keyword_range_resolutions:keywordRangeResolutions}:{}),...(keywordRangeRejections.length?{keyword_range_rejections:keywordRangeRejections}:{}),...(clock.subtitleTimingAdjustments.length?{subtitle_timing_adjustments:clock.subtitleTimingAdjustments}:{}),schema:'speaker-cut-layer-event-candidate/v1',template_id:template.id,baseline:{canonical_draft_ref:ledger.context.canonical_draft_ref,canonical_xml_sha256:ledger.canonical_xml_sha256,...(currentCaption?{source_mode:'official_current_caption_snapshot',source_snapshot_ref:ledger.context.source_snapshot_ref,canonical_revision:ledger.context.canonical_revision}:{cleanup_result_ref:ledger.context.cleanup_result_ref}),runtime_fingerprint:ledger.context.runtime_fingerprint,ratio:ledger.context.ratio},events,source_specs:sourceSpecs,replace_subtitle_ids:original.map(c=>c.subtitle_id),semantic_analysis:analysis,model_input_sha256:sha256(stable(evidence.input)),model_result_sha256:sha256(stable(evidence.result)),test_only:ledger.test_only,requires_actual_artifact_bindings:true,evaluation:'incomplete',live_verified:false};
}

/** Bind only refs actually returned by the host after publishing the source specs. */
export function bindEventSources(candidate,bindings,publishedSourceRecords,modelEvidence,xml) {
  if(candidate.schema!=='speaker-cut-layer-event-candidate/v1'||candidate.baseline.canonical_xml_sha256!==sha256(xml))fail('stale_event_candidate');
  if(candidate.baseline.source_mode==='official_current_caption_snapshot')fail('current_caption_requires_direct_selection_compiler');
  strict(bindings,['source_refs','model_output_refs'],'artifact_bindings');
  if(!object(bindings.source_refs)||!object(bindings.model_output_refs)||!nonempty(bindings.model_output_refs.semantic_result))fail('real_artifact_binding_required');
  if(modelEvidence?.schema!=='custom-agent.skill-model-evidence.v3'||modelEvidence.helperId!==HELPER||sha256(stable(modelEvidence.input))!==candidate.model_input_sha256||sha256(stable(modelEvidence.result))!==candidate.model_result_sha256)fail('bound_model_evidence_changed');
  const sources=candidate.source_specs.map(s=>{
    const ref=bindings.source_refs[s.key];if(!nonempty(ref)||!jsonEq(publishedSourceRecords[s.key],s))fail('source_artifact_not_published_or_changed');
    return {ref,kind:s.kind,text:s.text,...(s.subtitle_id?{subtitle_id:s.subtitle_id}:{}),...(s.parent_source_key?{parent_asr_ref:bindings.source_refs[s.parent_source_key]}:{}),...(s.kind==='derived_text'?{model_output_ref:bindings.model_output_refs.semantic_result}:{})};
  });
  if(new Set(sources.map(s=>s.ref)).size!==sources.length)fail('artifact_refs_must_be_distinct');
  const events=candidate.events.map(e=>{const {source_key,hold_through_source_key,...rest}=e;return {...rest,source_ref:bindings.source_refs[source_key],...(hold_through_source_key?{hold_through_source_ref:bindings.source_refs[hold_through_source_key]}:{})};});
  return {schema:'speaker-cut-semantic-pipeline-result/v1',layer_input:{schema:'hub-cleaned-layer-input/v1',...candidate.baseline,sources,events,replace_subtitle_ids:candidate.replace_subtitle_ids},semantic_analysis:candidate.semantic_analysis,test_only:candidate.test_only,execution_allowed:false,ready_for_resource_and_layout_validation:!candidate.test_only,live_verified:false,evaluation:'incomplete',next_steps:['Resolve actual template/animation resources','Official isolated probe and measured layout','Official DraftEditing apply/current XML readback','Both-ratio render and Hub review']};
}
const jsonEq=(a,b)=>stable(a)===stable(b);
