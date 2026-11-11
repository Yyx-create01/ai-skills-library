import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import {isAbsolute,relative,resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {compileSkillModelSequenceBinding} from '../../../_lib/skill-model-sequence-binding.mjs';
const hash=x=>createHash('sha256').update(typeof x==='string'||Buffer.isBuffer(x)?x:JSON.stringify(x)).digest('hex');
const fail=m=>{throw Error(m);};
const clone=x=>structuredClone(x);
export const RED_REFERENCE_HELPER='plan_red_reference_layers';
export const RED_REFERENCE_RATIOS=Object.freeze(['9:16','16:9','3:4']);
export const RED_NEGATION_CROSS_SIZE_SCALE=2/3;
export const scaleRedNegationCrossSize=size=>Math.floor(size*RED_NEGATION_CROSS_SIZE_SCALE*1e6)/1e6;

// Keep visual line breaks out of the frozen caption text. Each display line
// carries an exact source range, so the native plan can prove lossless coverage.
export function chooseRedCaptionLineBreak(value,measure,budget,protectedRanges=[],language='cn'){
  if(typeof value!=='string'||value.length<4||!(budget>0))return null;
  const boundaries=[];let offset=0;for(const character of value){offset+=character.length;if(offset<value.length)boundaries.push(offset);}
  const candidates=boundaries.filter(at=>{
    if(protectedRanges.some(range=>range.start<at&&at<range.end))return false;
    const left=value.slice(0,at),right=value.slice(at);
    if(!left.trim()||!right.trim()||[...left].length<2||[...right].length<2)return false;
    if(language==='en'&&!/\s/u.test(value[at-1])&&!/\s/u.test(value[at]))return false;
    return true;
  }).map(at=>{const left=measure(value.slice(0,at)),right=measure(value.slice(at));return{at,left,right,score:Math.max(left,right)+Math.abs(left-right)*0.18+(language==='cn'&&/[，。；：！？]/u.test(value[at-1])?-12:0)};});
  candidates.sort((a,b)=>a.score-b.score||a.at-b.at);
  return (candidates.find(candidate=>candidate.left<=budget&&candidate.right<=budget)??candidates[0])?.at??null;
}

export const redShadowColorForText=color=>{
  if(!/^#[0-9A-Fa-f]{6}$/.test(color))fail('red_shadow_text_color_invalid');
  const [red,green,blue]=[1,3,5].map(offset=>Number.parseInt(color.slice(offset,offset+2),16));
  return(0.2126*red+0.7152*green+0.0722*blue)/255>=0.5?'#000000':'#FFFFFF';
};
const redShadowStyle=(style,{accent=false,shadowColor}={})=>{const color=accent?'#C53832':style.color;return{...style,color,outlineWidth:0,shadow:true,shadowColor:shadowColor??redShadowColorForText(color),shadowAlpha:0.82,shadowDistance:3,shadowDiffuse:0.012};};

export function loadRedReferenceMetricFonts({skillDirectory,manifestPath=new URL('./red-reference-manifest.json',import.meta.url)}){
  const manifest=JSON.parse(fs.readFileSync(manifestPath,'utf8')),root=resolve(skillDirectory),assets={};
  for(const lang of ['cn','en']){
    const assetRelativePath=manifest.metricFontRelativePaths?.[lang];
    if(typeof assetRelativePath!=='string'||!assetRelativePath||isAbsolute(assetRelativePath))fail('bundled_metric_font_path_invalid:'+lang);
    const path=resolve(root,assetRelativePath),scoped=relative(root,path);
    if(!scoped||scoped==='..'||scoped.startsWith('../')||isAbsolute(scoped))fail('bundled_metric_font_path_outside_skill:'+lang);
    const buffer=fs.readFileSync(path),sha256=hash(buffer);
    if(sha256!==manifest.fontFileSha256?.[lang])fail('bundled_metric_font_hash_mismatch:'+lang);
    assets[lang]={path,buffer,sha256,relativePath:assetRelativePath};
  }
  return assets;
}

export function filterRedCrossCueHolds(ledger,evidence){
  const filtered=clone(evidence),sourceCues=ledger?.model_input?.cues,decisions=filtered?.result?.cues;
  if(!Array.isArray(sourceCues)||!Array.isArray(decisions))fail('red_cross_cue_hold_filter_input_invalid');
  const sourceById=new Map(sourceCues.map((cue,index)=>[cue.id,{cue,index}])),capabilityEnabled=ledger.model_input?.capabilities?.cross_cue_hold===true;
  const retained=[],rejections=[];
  for(const decision of decisions){
    const source=sourceById.get(decision.cue_id);if(!source||!Array.isArray(decision.segments))fail('red_cross_cue_hold_filter_cue_invalid');
    for(const [segmentIndex,segment]of decision.segments.entries()){
      if(segment.hold_through_cue_id===undefined)continue;
      const targetId=segment.hold_through_cue_id,target=sourceById.get(targetId),entry={cueId:decision.cue_id,segmentIndex,targetCueId:targetId};let reason;
      if(targetId===decision.cue_id)reason='self_target_noop';
      else if(!capabilityEnabled)reason='cross_cue_hold_not_enabled';
      else if(!target)reason='target_cue_missing';
      else if(target.index<=source.index)reason='target_not_later';
      else if(target.cue.start_ms<source.cue.end_ms||target.cue.end_ms<=source.cue.end_ms)reason='target_overlaps_source';
      if(reason){delete segment.hold_through_cue_id;rejections.push({...entry,reason});}
      else retained.push({...entry,targetStartMs:target.cue.start_ms,targetEndMs:target.cue.end_ms});
    }
  }
  return{evidence:filtered,audit:{schema:'red-cross-cue-hold-filter/v1',policy:'remove_invalid_or_unavailable_optional_hold_without_changing_caption_evidence',capabilityEnabled,
    originalCount:retained.length+rejections.length,retainedCount:retained.length,filteredCount:rejections.length,retained,rejections,
    rawResultSha256:hash(evidence.result),filteredResultSha256:hash(filtered.result),rawEvidenceEdited:false,derivedEvidenceFiltered:rejections.length>0}};
}

export function filterRedNegationCrosses(ledger,evidence,policy={maxPerSegment:1,maxPerVideo:3}){
  const filtered=clone(evidence),pages=ledger?.model_pages;
  if(!Array.isArray(pages)||!filtered?.result?.cues)fail('red_negation_cross_filter_input_invalid');
  const pageByCue=new Map(),sourceCueById=new Map((ledger.model_input?.cues??[]).map(cue=>[cue.id,cue]));
  for(const [pageIndex,page]of pages.entries()){
    const budget=page.pagination?.negationCrossBudget;
    if(!Number.isSafeInteger(budget)||budget<0)fail('red_negation_cross_page_budget_invalid');
    for(const cue of page.cues??[]){if(pageByCue.has(cue.id))fail('red_negation_cross_cue_page_ambiguous');pageByCue.set(cue.id,{pageIndex,budget});}
  }
  const candidates=[];
  for(const [cueIndex,cue]of filtered.result.cues.entries()){
    const sourceCue=sourceCueById.get(cue.cue_id),page=pageByCue.get(cue.cue_id);
    if(!sourceCue||!page)fail('red_negation_cross_cue_page_missing');
    for(const [segmentIndex,segment]of cue.segments.entries()){
      const original=[...(segment.emphasis??[])];segment.emphasis=[];
      for(const [emphasisIndex,emphasis]of original.entries()){
        if(emphasis.role_id!=='negation_cross')fail('red_only_negation_cross_is_decoration');
        const units=sourceCue.units??[],from=units.findIndex(unit=>unit.id===emphasis.from_unit),to=units.findIndex(unit=>unit.id===emphasis.to_unit);
        const valid=from>=0&&to>=from;
        candidates.push({cueIndex,segmentIndex,emphasisIndex,cueId:cue.cue_id,pageIndex:page.pageIndex,pageBudget:page.budget,
          emphasis,segment,valid,startMs:valid?units[from].start_ms:null,endMs:valid?units[to].end_ms:null});
      }
    }
  }
  const sortableTime=value=>Number.isFinite(value)?value:Number.MAX_SAFE_INTEGER;
  candidates.sort((a,b)=>sortableTime(a.startMs)-sortableTime(b.startMs)||sortableTime(a.endMs)-sortableTime(b.endMs)||a.cueIndex-b.cueIndex||a.segmentIndex-b.segmentIndex||a.emphasisIndex-b.emphasisIndex);
  const pageUsed=new Map(),segmentUsed=new Set(),windows=[],retained=[],rejections=[];
  for(const candidate of candidates){
    const segmentKey=`${candidate.cueIndex}:${candidate.segmentIndex}`;
    const rejection={cueId:candidate.cueId,pageIndex:candidate.pageIndex,segmentIndex:candidate.segmentIndex,emphasisIndex:candidate.emphasisIndex,
      fromUnit:candidate.emphasis.from_unit,toUnit:candidate.emphasis.to_unit};
    let reason;
    if(!candidate.valid)reason='invalid_source_unit_range';
    else if((segmentUsed.has(segmentKey)?1:0)>=policy.maxPerSegment)reason='segment_budget_exceeded';
    else if((pageUsed.get(candidate.pageIndex)??0)>=candidate.pageBudget)reason='page_budget_exceeded';
    else if(retained.length>=policy.maxPerVideo)reason='video_budget_exceeded';
    else if(candidate.valid&&windows.some(window=>candidate.startMs<window.endMs&&window.startMs<candidate.endMs))reason='overlap_with_retained_cross';
    if(reason){rejections.push({...rejection,reason});continue;}
    candidate.segment.emphasis.push(candidate.emphasis);segmentUsed.add(segmentKey);
    pageUsed.set(candidate.pageIndex,(pageUsed.get(candidate.pageIndex)??0)+1);
    windows.push({startMs:candidate.startMs,endMs:candidate.endMs});
    retained.push({...rejection,startMs:candidate.startMs,endMs:candidate.endMs});
  }
  return{evidence:filtered,audit:{schema:'red-negation-cross-filter/v1',policy:'keep_earliest_non_overlapping_within_segment_page_and_video_budgets',
    maxPerSegment:policy.maxPerSegment,maxPerVideo:policy.maxPerVideo,originalCount:candidates.length,retainedCount:retained.length,
    filteredCount:rejections.length,retained,rejections,rawResultSha256:hash(evidence.result),filteredResultSha256:hash(filtered.result),rawEvidenceEdited:false,derivedEvidenceFiltered:rejections.length>0}};
}

export function repairRedGenericCauseKeywords(ledger,evidence){
  const filtered=clone(evidence),sources=new Map((ledger?.model_input?.cues??[]).map(cue=>[cue.id,cue])),corrections=[];
  for(const decision of filtered?.result?.cues??[]){
    const source=sources.get(decision.cue_id),segment=decision.segments?.[0];
    if(!source||source.granularity!=='whole_cue'||decision.segments.length!==1||!Array.isArray(segment?.keywords)||!source.text.endsWith('的主要原因'))continue;
    const stem=[...source.text.slice(0,-'的主要原因'.length)];if(stem.length<2)continue;
    let start=stem.length-2;
    if(['不','没','无'].includes(stem[start-1]))start--;
    else if(stem.slice(start-2,start).join('')==='没有')start-=2;
    const focus=stem.slice(start).join('');if(!focus||start<0)continue;
    const anchors=source.keyword_anchors,from=anchors[start],to=anchors[stem.length-1];
    if(!from||!to)continue;
    const suspect=segment.keywords.some(keyword=>{
      const first=anchors.findIndex(anchor=>anchor.id===keyword?.from_anchor),last=anchors.findIndex(anchor=>anchor.id===keyword?.to_anchor);
      return first>=0&&last>=first&&(last-first+1>=anchors.length-2||source.text.slice(anchors[first].range[0],anchors[last].range[1]).includes('主要原'));
    });
    if(!suspect)continue;
    const originalKeywords=clone(segment.keywords),replacement=[{from_anchor:from.id,to_anchor:to.id}];
    segment.keywords=replacement;
    corrections.push({cueId:source.id,reason:'near_whole_cause_phrase_to_local_focus',originalKeywords,replacement,focus,sourceTextSha256:hash(source.text)});
  }
  return{evidence:filtered,audit:{schema:'red-keyword-quality-repair/v1',policy:'only_repair_near_whole_cause_suffix_on_single_whole_cue',corrections,rawResultSha256:hash(evidence.result),filteredResultSha256:hash(filtered.result),rawEvidenceEdited:false}};
}
/** Offline only. Caller supplies current, host-owned XML/word records and model evidence.
 * Reuses the installed semantic schema/compiler; never executes a native command. */
export async function createRedReferenceAdapter({skillDirectory,manifestPath=new URL('./red-reference-manifest.json',import.meta.url)}) {
  const manifest=JSON.parse(fs.readFileSync(manifestPath,'utf8'));
  let metricFontAssets;
  const bundledMetricFonts=()=>metricFontAssets??=(loadRedReferenceMetricFonts({skillDirectory,manifestPath}));
  const tasks=JSON.parse(fs.readFileSync(skillDirectory+'/model-tasks.json','utf8')),task=tasks.tasks?.[RED_REFERENCE_HELPER];
  if(task?.prompt!=='model/plan-red-reference-layers.md'||task?.schema!=='model/plan-red-reference-layers.schema.json')fail('red_model_task_contract_invalid');
  const pageBudget=task.paginationBudget;
  if(!pageBudget||!Number.isSafeInteger(pageBudget.maximumInputTokens)||pageBudget.maximumInputTokens<1
    ||!Number.isSafeInteger(pageBudget.maximumOutputTokens)||pageBudget.maximumOutputTokens<1
    ||!Number.isSafeInteger(pageBudget.maximumCuesPerPage)||pageBudget.maximumCuesPerPage<1)fail('red_model_pagination_budget_invalid');
  // Local page-sizing targets only; the model request carries no token cap.
  const paginationBudget={maximumInputTokens:pageBudget.maximumInputTokens,maximumOutputTokens:pageBudget.maximumOutputTokens,maximumCuesPerPage:pageBudget.maximumCuesPerPage};
  const expectedContract={version:tasks.version,promptHash:hash(fs.readFileSync(skillDirectory+'/'+task.prompt)),schemaHash:hash(JSON.parse(fs.readFileSync(skillDirectory+'/'+task.schema,'utf8')))};
  for(const [path,expected]of Object.entries(manifest.dependencies))if(hash(fs.readFileSync(skillDirectory+'/'+path))!==expected)fail('dependency_changed:'+path);
  const {prepareSemantics,compileSemanticCandidate,mergeSemanticPageEvidence,validateSemanticPageEvidence}=await import(pathToFileURL(skillDirectory+'/scripts/semantic-pipeline/lib/pipeline.mjs'));
  const {compileNativeNodePlan}=await import(pathToFileURL(skillDirectory+'/scripts/templates/native-template.mjs'));
  const {parseSfntFont,measureRichText}=await import(pathToFileURL(skillDirectory+'/scripts/templates/native-font-metrics.mjs'));
  const originalProfile=JSON.parse(fs.readFileSync(skillDirectory+'/scripts/templates/native-profiles/kaipai_advanced_red.json'));
  const semanticTemplate=JSON.parse(fs.readFileSync(skillDirectory+'/scripts/templates/catalog/kaipai_advanced_red.json'));
  // The semantic roles are identical across portrait canvases. Geometry is
  // compiled from the native profile below, so 3:4 inherits only the role
  // catalog while keeping its own deterministic native layout.
  if(!semanticTemplate.ratios['3:4']){
    semanticTemplate.ratios['3:4']=clone(semanticTemplate.ratios['9:16']);
    semanticTemplate.ratios['3:4'].width=1080;
    semanticTemplate.ratios['3:4'].height=1440;
  }
  semanticTemplate.reference.observedBehaviors.push('红白：普通重点只复制当前cue keyword_anchors中的首尾字符锚点，且必须是segment严格子范围，保留“白色主句＋局部红色重点”；正文由脚本从冻结原文切出，不输出关键词文字或手算下标；非法或整段全覆盖关键词只过滤并审计，不阻断其它包装。negation_cross仅表示明确否定/纠错的可选×，不是重要词标签；默认0，全片最多3且不重叠。可用*_long保留完整长句；时码只来自真实单位。标题文案由模型提炼，0/1/2条依用户语义；开场窗口由参考preset统一。');
  semanticTemplate.roles.negation_cross=clone(semanticTemplate.roles.keyword_overlay);
  delete semanticTemplate.roles.keyword_overlay;
  for(const layout of Object.values(semanticTemplate.ratios)){layout.roles.negation_cross=clone(layout.roles.keyword_overlay);delete layout.roles.keyword_overlay;}
  const decorationPolicy={role:'negation_cross',meaning:'optional explicit negation or correction cross glyph; never generic emphasis',maxPerSegment:1,maxPerVideo:3,maxConcurrent:1,default:'none',inlineKeywordsCreateSegments:false};
  // Existing role/schema shapes. Explicit *_long roles let Editing choose a complete-sentence style.
  for(const side of ['left','right','center'])for(const lang of ['cn','en']){
    const key=lang+'_'+side;semanticTemplate.roles[key+'_long']=clone(semanticTemplate.roles[key]);
    for(const ratio of Object.values(semanticTemplate.ratios))ratio.roles[key+'_long']=clone(ratio.roles[key]);
  }
  function prepare({currentXml,context,alignedWords=null,sourceWordRecords={}}) {
    if(!RED_REFERENCE_RATIOS.includes(context.ratio)||!semanticTemplate.ratios[context.ratio]||!originalProfile.ratios[context.ratio])fail('red_reference_ratio_unsupported');
    if(alignedWords)for(const cue of alignedWords.cues)for(const word of cue.words){
      const record=sourceWordRecords[word.source_word_ref];
      if(!record||record.text!==word.text||record.start_ms!==word.start_ms||record.end_ms!==word.end_ms)fail('source_word_record_mismatch');
    }
    const prepared=prepareSemantics(semanticTemplate,currentXml,context,alignedWords,{paginationBudget});
    prepared.ledger.model_input.decoration_policy=clone(decorationPolicy);
    prepared.ledger.model_input.title_timing_policy=clone(manifest.titleTimingPolicy);
    prepared.ledger.model_input.role_catalog.negation_cross.semantic_purpose=decorationPolicy.meaning;
    prepared.ledger.model_input.role_catalog.negation_cross.resource_purpose='existing observed cross glyph, not a generic keyword text overlay';
    for(const page of prepared.ledger.model_pages){page.decoration_policy=clone(decorationPolicy);page.title_timing_policy=clone(manifest.titleTimingPolicy);page.role_catalog.negation_cross.semantic_purpose=decorationPolicy.meaning;page.role_catalog.negation_cross.resource_purpose='existing observed cross glyph, not a generic keyword text overlay';}
    prepared.pages=prepared.ledger.model_pages.map(input=>({input}));prepared.page=prepared.pages[0];
    return {...prepared,summary:{...prepared.summary,helper_id:RED_REFERENCE_HELPER}};
  }
  const pageContract=page=>({...expectedContract,...compileSkillModelSequenceBinding(task.sequenceBinding,page).contract});
  function validateEvidencePage(prepared,evidence,index){return validateSemanticPageEvidence(prepared.ledger,evidence,index,{expectedHelperId:RED_REFERENCE_HELPER,expectedContract:pageContract(prepared.ledger.model_pages[index]),keywordAddressPolicy:'red_character_anchor_range'});}
  function mergeEvidence(prepared,evidences){
    evidences.forEach((evidence,index)=>validateEvidencePage(prepared,evidence,index));
    return mergeSemanticPageEvidence(prepared.ledger,evidences,{expectedHelperId:RED_REFERENCE_HELPER,expectedContract,keywordAddressPolicy:'red_character_anchor_range'});
  }
  function filterEvidence(prepared,evidence){
    const holds=filterRedCrossCueHolds(prepared.ledger,evidence),decorations=filterRedNegationCrosses(prepared.ledger,holds.evidence,decorationPolicy),keywords=repairRedGenericCauseKeywords(prepared.ledger,decorations.evidence);
    return{evidence:keywords.evidence,holdAudit:holds.audit,decorationAudit:decorations.audit,keywordAudit:keywords.audit,audit:decorations.audit};
  }
  function compile(input) {
    const allowed=['currentXml','context','alignedWords','sourceWordRecords','evidence','bindings','decorationChoices'];
    if(!input||Object.keys(input).some(k=>!allowed.includes(k)))fail('unsupported_adapter_input_field');
    const {currentXml,context,evidence,bindings,decorationChoices={}}=input;
    if(evidence?.helperId!==RED_REFERENCE_HELPER||Object.entries(expectedContract).some(([k,v])=>evidence.contract?.[k]!==v))fail('red_model_evidence_contract_mismatch');
    if(!bindings?.draftRef)fail('explicit_target_native_draft_required');
    const prepared=prepare(input),filtered=filterEvidence(prepared,evidence),candidate=compileSemanticCandidate(semanticTemplate,prepared.ledger,filtered.evidence,currentXml,{expectedHelperId:RED_REFERENCE_HELPER,keywordAddressPolicy:'red_character_anchor_range'});
    const acceptedDecorationIds=new Set(candidate.events.filter(event=>event.role==='negation_cross').map(event=>event.id));
    const activeDecorationChoices=Object.fromEntries(Object.entries(decorationChoices).filter(([id])=>acceptedDecorationIds.has(id)));
    const ignoredDecorationChoiceIds=Object.keys(decorationChoices).filter(id=>!acceptedDecorationIds.has(id)).sort();
    if(ignoredDecorationChoiceIds.length)filtered.audit.ignoredDecorationChoiceIds=ignoredDecorationChoiceIds;
    const specs=new Map(candidate.source_specs.map(s=>[s.key,s]));
    const content={sourceRef:context.caption_provenance_ref,draftRef:bindings.draftRef,durationMs:prepared.ledger.total_ms,phrases:[],sourceCues:[],titles:[],decorations:[]};
    const roleFor={},phraseEvents=new Map(),usedTranslations=new Set(),usedDecor=new Set();
    for(let i=0;i<candidate.events.length;i++){
      const e=candidate.events[i],role=semanticTemplate.roles[e.role],source=specs.get(e.source_key);
      if(role.source_kind==='asr'){
        const en=candidate.events[i+1];if(!en||en.role!=='en_'+e.role.slice(3)||en.start_ms!==e.start_ms||en.end_ms!==e.end_ms||specs.get(en.source_key)?.parent_source_key!==e.source_key)fail('translation_pair_changed');
        usedTranslations.add(en.id);
        const keywords=(e.keywords??[]).map(k=>{let start=-1,offset=0;for(let n=0;n<k.occurrence;n++){start=e.text.indexOf(k.text,offset);if(start<0)fail('keyword_not_in_phrase');offset=start+k.text.length;}return{start,end:start+k.text.length,text:k.text};});
        const p={id:e.id,text:e.text,translation:en.text,startMs:e.start_ms,endMs:e.end_ms,side:e.role.replace(/^cn_/,'').replace(/_long$/,''),keywords,sourceRef:context.caption_provenance_ref};
        content.phrases.push(p);roleFor[p.id]=e.role;phraseEvents.set(e.id,e);
      }else if(role.source_kind==='derived_text'){
        if(!['title_top','title_bottom'].includes(e.role))fail('unsupported_title_role');
        content.titles.push({id:e.id,text:e.text,startMs:e.start_ms,endMs:e.end_ms,sourceRef:context.caption_provenance_ref,derivedFrom:specs.get(source.parent_source_key)?.text,role:e.role});
      }else if(role.source_kind==='asr_emphasis'){
        // Cross is an explicit semantic choice, never a generic keyword overlay.
        if(e.role!=='negation_cross')fail('red_only_negation_cross_is_decoration');
        if(activeDecorationChoices[e.id]!=='cross')fail('explicit_observed_decoration_choice_required');usedDecor.add(e.id);
        content.decorations.push({id:e.id,kind:'cross',startMs:e.start_ms,endMs:e.end_ms,semanticRef:context.caption_provenance_ref+'#'+e.source_key});
      }else if(role.source_kind!=='translation')fail('unsupported_semantic_role');
    }
    if(candidate.events.some(e=>semanticTemplate.roles[e.role].source_kind==='translation'&&!usedTranslations.has(e.id)))fail('unpaired_translation');
    const orderedCross=[...content.decorations].sort((a,b)=>a.startMs-b.startMs),postCompileRejections=[];
    const retainedCross=[];
    for(const event of orderedCross){const previous=retainedCross.at(-1);if(previous&&event.startMs<previous.endMs){postCompileRejections.push({eventId:event.id,reason:'compiled_overlap_with_retained_cross',retainedEventId:previous.id,startMs:event.startMs,endMs:event.endMs});continue;}retainedCross.push(event);}
    content.decorations=retainedCross;
    if(postCompileRejections.length){filtered.audit.postCompileRejections=postCompileRejections;filtered.audit.filteredCount+=postCompileRejections.length;filtered.audit.retainedCount=content.decorations.length;}
    content.titles.sort((a,b)=>['title_top','title_bottom'].indexOf(a.role)-['title_top','title_bottom'].indexOf(b.role));
    if(content.titles.length===1&&content.titles[0].role!=='title_top')fail('title_bottom_requires_top');
    const titleTimingDecisions=content.titles.map(t=>({sourceEventId:t.id,modelWindow:{startMs:t.startMs,endMs:t.endMs},presetWindow:{startMs:0,endMs:Math.min(manifest.titleTimingPolicy.endMs,content.durationMs)},evidence:manifest.titleTimingPolicy.evidence,reason:'user_selected_reference_opening_title_window_not_asr_timing'}));
    for(const t of content.titles){t.startMs=0;t.endMs=Math.min(manifest.titleTimingPolicy.endMs,content.durationMs);}
    for(const cue of prepared.ledger.model_input.cues)content.sourceCues.push({id:cue.id,text:cue.text,phraseIds:content.phrases.filter(p=>phraseEvents.get(p.id).source_key==='asr_'+cue.id).map(p=>p.id)});
    const metricAssets=bundledMetricFonts(),fonts={};for(const lang of ['cn','en']){const ref=originalProfile.fonts[lang];if(bindings.fonts?.[lang]&&bindings.fonts[lang]!==ref)fail('reference_font_override_not_allowed');fonts[ref]=parseSfntFont(metricAssets[lang].buffer,{fontId:ref});}
    // Build reference nodes directly, then reuse the shared validated command compiler.
    // Calling the generic red builder first would reject whole cues before choosing long styles.
    const ratio=context.ratio,nodes=[],profile=clone(originalProfile),layout=profile.ratios[ratio];
    profile.version='reference-recovery-proposal.4';profile.ratios={[ratio]:layout};
    const policy={schema:'red-whole-cue-fit/v1',fullWidthFraction:.90,extraWidthReservePx:24,renderVerified:false};
    profile.wholeCueFit=policy;
    const round=x=>Math.floor(x*1e6)/1e6;
    const window=p=>({startMs:p.startMs,endMs:p.endMs,durationMs:p.endMs-p.startMs});
    const metricsFor=(value,font,style,ranges)=>measureRichText(value,{fonts,defaultStyle:{font,size:style.size},ranges:ranges.map(r=>({...r,...r.style})),pxPerNativeSize:layout.pxPerNativeSize});
    // Union advance and available glyph ink; reserve padding, do not pretend native stroke is px.
    const envelope=m=>Math.max(m.advancePx,...m.lines.map(l=>l.inkRightPx??m.advancePx))-Math.min(0,...m.lines.map(l=>l.inkLeftPx??0));
    const decisions=[];
    for(const p of content.phrases){
      const originalSide=p.side,group=layout.groups[originalSide];if(!group)fail('invalid_phrase_side');
      const makePair=mode=>['cn','en'].map(lang=>{const proto=manifest.prototypes[mode],style=redShadowStyle(proto[lang].style),scale=mode==='long'?(lang==='cn'?0.75:5/6):1;style.size=round((lang==='cn'?layout.cnSize:layout.enSize)*scale);const keywordStyle=redShadowStyle(proto.keyword,{accent:true});keywordStyle.size=round(layout.keywordSize*(mode==='long'?0.75:1));const ranges=lang==='cn'?p.keywords.map(k=>({...k,style:clone(keywordStyle)})):[];
        const node={id:p.id+'_'+lang,role:lang+'_'+originalSide,text:lang==='cn'?p.text:p.translation,sourceRef:p.sourceRef,...window(p),font:proto[lang].font,style,ranges,motion:clone(originalProfile.motion)};
        return{lang,node,metric:metricsFor(node.text,node.font,style,ranges)};});
      let mode=roleFor[p.id].endsWith('_long')?'long':'short',pair=makePair(mode),side=originalSide,fit=1,reason='reference_role';
      const sideBudget=group.maxWidth*layout.width-policy.extraWidthReservePx;
      if(mode==='short'&&pair.some(v=>envelope(v.metric)>sideBudget)){mode='long';pair=makePair(mode);reason='measured_long_role';}
      let budget=sideBudget;
      if(pair.some(v=>envelope(v.metric)>budget)){
        side='center';budget=policy.fullWidthFraction*layout.width-policy.extraWidthReservePx;
        reason=pair.some(v=>envelope(v.metric)>budget)?'measured_two_line_layout':'measured_full_width';
      }
      const cn=pair.find(v=>v.lang==='cn'),en=pair.find(v=>v.lang==='en');
      const cnHeight=layout.cnHeightPx*(mode==='long'?.75:1),enHeight=layout.enHeightPx*(mode==='long'?5/6:1),lineGapPx=8,bilingualGapPx=10;
      const cnY=ratio==='9:16'?(mode==='short'?{left:-.279167,right:-.482293,center:-.33}:{left:-.2662,right:-.4693,center:-.33})[originalSide]:round(1-2*(group.cnTop+cnHeight/(2*layout.height)));
      const splitFor=({lang,node,metric})=>{
        if(envelope(metric)<=budget&&(lang!=='cn'||mode!=='long'||envelope(metric)<=budget*.72))return[{...node}];
        const source=lang==='cn'?p.text:p.translation,protectedRanges=lang==='cn'?p.keywords:[];
        const at=chooseRedCaptionLineBreak(source,value=>envelope(metricsFor(value,node.font,node.style,[])),budget,protectedRanges,lang);
        if(at===null)return[{...node}];
        return[[0,at],[at,source.length]].map(([start,end],index)=>{
          const ranges=lang==='cn'?node.ranges.filter(k=>k.start>=start&&k.end<=end).map(k=>({...k,start:k.start-start,end:k.end-start})):[];
          return{...node,id:index?node.id+'_2':node.id,text:source.slice(start,end),sourcePhraseId:p.id,language:lang,sourceTextRange:[start,end],ranges};
        });
      };
      const cnLines=splitFor(cn),enLines=splitFor(en),cnLineAdvance=cnHeight+lineGapPx,enLineAdvance=enHeight+5;
      const displaySide=cnLines.length>1?'center':side;
      const lastCnY=cnY-2*(cnLines.length-1)*cnLineAdvance/layout.height;
      const firstEnY=lastCnY-2*(cnHeight/2+enHeight/2+bilingualGapPx)/layout.height;
      const colorFragments=(node,metric,center)=>{
        if(!node.ranges.length)return[node];
        const spans=[];let cursor=0;
        for(const range of [...node.ranges].sort((a,b)=>a.start-b.start)){
          if(cursor<range.start)spans.push({start:cursor,end:range.start,style:node.style});
          spans.push({start:range.start,end:range.end,style:range.style});cursor=range.end;
        }
        if(cursor<node.text.length)spans.push({start:cursor,end:node.text.length,style:node.style});
        const baseStart=node.sourceTextRange?.[0]??0;
        return spans.map(({start,end,style},index)=>{
          const left=metric.glyphs.find(glyph=>glyph.startUtf16===start)?.xPx;
          if(left===undefined)fail('red_color_fragment_boundary_missing');
          const text=node.text.slice(start,end),fragmentStyle={...style,alignment:1},fragmentMetric=metricsFor(text,node.font,fragmentStyle,[]);
          return{...node,id:index?node.id+'_f'+index:node.id,text,sourcePhraseId:p.id,language:'cn',sourceTextRange:[baseStart+start,baseStart+end],
            style:fragmentStyle,ranges:[],position:{x:round(center+(2*left+fragmentMetric.advancePx-metric.advancePx)/layout.width),y:node.position.y,estimated:true},
            layoutMetrics:{...node.layoutMetrics,advancePx:fragmentMetric.advancePx,inkEnvelopePx:envelope(fragmentMetric)}};
        });
      };
      for(const [lang,parts]of [['cn',cnLines],['en',enLines]])for(const [index,node]of parts.entries()){
        const metric=metricsFor(node.text,node.font,node.style,lang==='cn'?node.ranges:[]),center=parts.length>1||displaySide==='center'?0:displaySide==='left'?2*group.edge+metric.advancePx/layout.width-1:2*group.edge-metric.advancePx/layout.width-1;
        node.role=lang+'_'+(parts.length>1?'center':displaySide);
        node.style={...node.style,...(parts.length>1||displaySide==='center'?{alignment:1}:{})};
        node.position={x:round(center),y:round((lang==='cn'?cnY-2*index*cnLineAdvance/layout.height:firstEnY-2*index*enLineAdvance/layout.height)),estimated:true};
        node.layoutMetrics={method:'sfnt_advance',advancePx:metric.advancePx,inkEnvelopePx:envelope(metric),widthBudgetPx:budget,fitScale:fit,pixelFactor:layout.pxPerNativeSize,renderVerified:false};
        nodes.push(...(lang==='cn'?colorFragments(node,metric,center):[node]));
      }
      decisions.push({phraseId:p.id,mode,reason,originalSide,resolvedSide:side,fitScale:fit,cnLines:cnLines.length,enLines:enLines.length,sourceEventId:p.id,holdEndMs:p.endMs});
    }
    const titleLayoutDecisions=[];
    if(content.titles.length===1){
      const t=content.titles[0],proto=manifest.prototypes.title1,titleStyle={...proto.style,size:layout.titleSizes[0]};
      if(envelope(metricsFor(t.text,proto.font,titleStyle,[]))>layout.width*layout.maxTitleWidth){
        const delimiter=' · ',at=t.text.indexOf(delimiter);
        if(at>0&&at===t.text.lastIndexOf(delimiter)&&at+delimiter.length<t.text.length){const first=t.text.slice(0,at+delimiter.length),second=t.text.slice(at+delimiter.length);content.titles=[{...t,text:first},{...t,id:t.id+'_layout_line2',role:'title_bottom',text:second}];titleLayoutDecisions.push({sourceEventId:t.id,originalText:t.text,outputIds:content.titles.map(t=>t.id),outputTexts:[first,second],separator:delimiter,separatorPreservedOn:'first_line',reason:'explicit_semantic_separator_layout_only',renderVerified:false});}
      }
    }
    for(const [i,t]of content.titles.entries()){
      const tp=manifest.prototypes['title'+(i+1)],titleStyle={...redShadowStyle(tp.style,{accent:true}),size:layout.titleSizes[i]},titlePosition=layout.titles[i];
      const metric=metricsFor(t.text,tp.font,titleStyle,[]),titleBudget=layout.width*layout.maxTitleWidth;if(envelope(metric)>titleBudget)titleLayoutDecisions.push({sourceEventId:t.id,originalText:t.text,outputIds:[t.id],outputTexts:[t.text],reason:'measured_title_overflow_allowed',measuredWidthPx:envelope(metric),widthBudgetPx:titleBudget,renderVerified:false});
      nodes.push({id:t.id,role:'title_'+(i+1),text:t.text,sourceRef:t.sourceRef,derivedFrom:t.derivedFrom,...window(t),font:tp.font,style:titleStyle,position:clone(titlePosition),ranges:[],staticScaleY:layout.titleScaleY[i]});
    }
    for(const event of content.decorations){const p=manifest.prototypes.cross,crossStyle={...redShadowStyle(p.style,{accent:true}),size:scaleRedNegationCrossSize(layout.cross.size)};nodes.push({id:event.id,role:'cross',text:'×',sourceRef:event.semanticRef,...window(event),font:p.font,style:crossStyle,position:{x:layout.cross.x,y:layout.cross.y},ranges:[]});}
    const limitations=['Measured over-width captions may use two source-range-backed display lines. Native render, clipping, shadow and line spacing still require frame verification; extremely long unbreakable text may remain over budget.','Offline proposal only; no Hub/native write. Existing ASR replacement/native ownership remains unbound unless caller explicitly supplies ownedNativeIds and exact expectedOriginalTexts; do not apply this plan through the adapter.',`${ratio} uses a deterministic platform layout; 16:9 and 3:4 remain pending real-render calibration.`,'Current reference is mixed short/long styles; geometry derives from role anchors and new text metrics, not literal UUID copying.','Hold uses existing semantic event end; historical focus/hold splits and staggered focus transitions are not reproduced.','Live extract contains no keyframe curves. Existing native motion and historical title/line scales remain candidate reconstruction, not current visual equivalence.','Observed decoration catalog contains only the × text glyph; external stickers remain unresolved.'];
    const plan=compileNativeNodePlan({templateId:'kaipai_advanced_red',profile,ratio,content,bindings,nodes,limitations});
    plan.limitations=plan.limitations.filter(message=>!message.startsWith('Each title rear-line is created before its title;'));
    plan.recovery={...(candidate.keyword_range_resolutions?.length?{keywordRangeResolutions:candidate.keyword_range_resolutions}:{}),...(candidate.keyword_range_rejections?.length?{keywordRangeRejections:candidate.keyword_range_rejections}:{}),...(candidate.subtitle_timing_adjustments?.length?{subtitleTimingAdjustments:candidate.subtitle_timing_adjustments}:{}),manifestSha256:hash(fs.readFileSync(manifestPath)),metricFontEvidence:Object.fromEntries(['cn','en'].map(lang=>[lang,{relativePath:metricAssets[lang].relativePath,sha256:metricAssets[lang].sha256,font:originalProfile.fonts[lang],usage:['subtitle_width','title_layout','long_sentence_preset']}])),semanticInputHash:candidate.model_input_sha256,semanticResultHash:candidate.model_result_sha256,styleDecisions:decisions,titleLayoutDecisions,titleTimingDecisions,titleLinePolicy:'none_on_all_title_rows',bilingualGapPx:10,keywordQualityRepair:filtered.keywordAudit,crossCueHoldFiltering:filtered.holdAudit,decorationPolicy,decorationFiltering:filtered.decorationAudit,decorationSizeScale:RED_NEGATION_CROSS_SIZE_SCALE,sourceCuesPreserved:true,nativeWrite:false,visualEvaluation:'pending'};
    delete plan.planHash;plan.planHash=hash(plan);
    return{content,plan,candidate,crossCueHoldFiltering:filtered.holdAudit,decorationFiltering:filtered.decorationAudit,losses:limitations,executionAllowed:false};
  }
  return{prepare,validateEvidencePage,mergeEvidence,filterEvidence,compile,semanticTemplate,manifest};
}
