import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createRedReferenceAdapter,RED_REFERENCE_HELPER} from './red-semantic-adapter.mjs';
import {compileRedSupportedSelection} from './red-supported-selection.mjs';
import {splitSelectionReport} from './selection-report.mjs';
import {compileSelectionBatchState,inspectSelectionBatchState} from './selection-batches.mjs';
import {selectionReadMetadata} from '../lib/selection-read-windows.mjs';
import {createReusePlanner,normalizeOfficialIdMap} from './identity-diff.mjs';
import {compileSemanticCandidate} from '../semantic-pipeline/lib/pipeline.mjs';
import {parseCanonicalXml,descendants} from '../semantic-pipeline/lib/vendor/xml-read.mjs';
export const redReferenceOperations=['red_reference_prepare','red_reference_compile','red_reference_apply_batches'];
const supportedCanvasRatios=new Map([
 ['1080x1920','9:16'],
 ['1920x1080','16:9'],
 ['1080x1440','3:4'],
]);
export function redReferenceRatioForCanvas(width,height){
 if(!Number.isSafeInteger(width)||!Number.isSafeInteger(height))return null;
 return supportedCanvasRatios.get(`${width}x${height}`)??null;
}
export function selectRedReferenceSubtitleTimeline(rows,explicitIds){
 if(!Array.isArray(rows)||!rows.length||rows.some(row=>typeof row?.id!=='string'||!row.id||!Number.isSafeInteger(row.start_ms)||row.start_ms<0||!Number.isSafeInteger(row.duration_ms)||row.duration_ms<1)||new Set(rows.map(row=>row.id)).size!==rows.length)fail('red_reference_subtitle_timeline_invalid');
 const byId=new Map(rows.map(row=>[row.id,row]));
 if(explicitIds!==undefined){
  if(!Array.isArray(explicitIds)||!explicitIds.length||new Set(explicitIds).size!==explicitIds.length||explicitIds.some(id=>!byId.has(id)))fail('red_reference_explicit_subtitle_ids_invalid');
  const selected=explicitIds.map(id=>byId.get(id));if(selected.some((row,index)=>index>0&&row.start_ms<selected[index-1].start_ms))fail('subtitle_input_order_not_timeline_order');
  return{subtitleIds:[...explicitIds],policy:'explicit',ignoredParallelSubtitleCount:0};
 }
 const runs=[];let current=[];
 for(const row of rows){if(current.length&&row.start_ms<current.at(-1).start_ms){runs.push(current);current=[];}current.push(row);}if(current.length)runs.push(current);
 if(runs.length===1)return{subtitleIds:runs[0].map(row=>row.id),policy:'single_timeline',ignoredParallelSubtitleCount:0};
 const signature=run=>run.map(row=>`${row.start_ms}:${row.duration_ms}`);
 const base=signature(runs[0]);if(runs.slice(1).some(run=>JSON.stringify(signature(run))!==JSON.stringify(base)))fail('red_reference_ambiguous_subtitle_tracks');
 return{subtitleIds:runs[0].map(row=>row.id),policy:'parallel_primary_timeline',ignoredParallelSubtitleCount:rows.length-runs[0].length};
}
const skillDirectory=fileURLToPath(new URL('../../',import.meta.url));
const manifest=JSON.parse(fs.readFileSync(new URL('./red-reference-manifest.json',import.meta.url),'utf8'));
const hash=x=>createHash('sha256').update(typeof x==='string'||Buffer.isBuffer(x)?x:JSON.stringify(x)).digest('hex');
const fail=m=>{throw Error(m);};
function runRedReferenceBatchProgress(runtime){
 const args=runtime.arguments,refs=runtime.execution.input_refs??{};
 if(Object.keys(args).some(key=>!['operation'].includes(key))||args.operation!=='red_reference_apply_batches'||Object.keys(refs).some(key=>key!=='batch_state'))fail('red_batch_progress_arguments_invalid');
 if(typeof refs.batch_state!=='string'||!refs.batch_state)fail('red_batch_state_ref_required');
 const state=runtime.readJsonRef(refs.batch_state),snapshot=runtime.readSnapshot(),draft=snapshot?.draft;
 if(draft?.status!=='applied'||!draft.current_draft_ref||!draft.xml_ref)fail('red_batch_applied_draft_required');
 const currentXml=runtime.readTextRef(draft.xml_ref),progress=inspectSelectionBatchState({state,currentXml,currentDraftRef:draft.current_draft_ref});
 const writeJson=(id,value)=>({output_id:id,type:'text',format:'json',title:id,ref:runtime.writeJson(id+'.json',value)});
 if(progress.deliveryComplete){
  const receipt={schema:'speaker-cut-red-delivery-receipt/v1',deliveryComplete:true,currentDraftRef:draft.current_draft_ref,canonicalRevision:draft.canonical_revision??null,planHash:state.planHash,stateSha256:state.stateSha256,batchCount:state.batchCount,verifiedBatchCount:progress.verifiedBatchCount,expectedNodeCount:state.expectedNodeCount,expectedRoleCounts:state.expectedRoleCounts??{},verifiedNodeCount:progress.verifiedNodeCount,verifiedAt:new Date().toISOString()};
  const output=writeJson('red_delivery_receipt',receipt);
  return{status:'ready',outputs:[output],summary:{operation:args.operation,deliveryComplete:true,redDeliveryReceiptOutputId:output.output_id,batchCount:state.batchCount,verifiedBatchCount:progress.verifiedBatchCount,expectedNodeCount:state.expectedNodeCount,expectedRoleCounts:state.expectedRoleCounts??{},verifiedNodeCount:progress.verifiedNodeCount,current_draft_ref:draft.current_draft_ref,next_step:'Red packaging delivery is verified complete. SubmitResult may use the latest current_draft_ref only after reading this receipt.'}};
 }
 if(progress.unsafePartialBatch){
  const status=progress.statuses[progress.nextBatchIndex],reason='The current red packaging batch was only partially applied or its canonical readback does not match the frozen batch.';
  return{status:'blocked',error_code:'red_batch_readback_mismatch',reason,retryable:false,summary:{operation:args.operation,deliveryComplete:false,error_code:'red_batch_readback_mismatch',reason,retryable:false,batchIndex:status.index,batchNumber:status.index+1,batchCount:state.batchCount,completedNodeIds:status.completed,missingNodeIds:status.missing,pendingReplacementNodeIds:status.pending,mismatchedNodeIds:status.mismatched,mismatchDetails:status.mismatchDetails,current_draft_ref:draft.current_draft_ref,next_step:'Stop without replaying appendXml, compiling a substitute, or submitting a partial result.'}};
 }
 const batch=state.batches[progress.nextBatchIndex],selectionMetadata=selectionReadMetadata(batch.selectionExpression),selectionOutput={output_id:'draftediting_selection_batch',type:'text',format:'text',title:`Red Selection batch ${batch.index+1}/${state.batchCount}`,ref:runtime.writeText(`red-supported-batch-${String(batch.index+1).padStart(3,'0')}.selection`,batch.selectionExpression)};
 return{status:'ready',outputs:[selectionOutput],summary:{operation:args.operation,deliveryComplete:false,batchIndex:batch.index,batchNumber:batch.index+1,batchCount:state.batchCount,batchSelectionSha256:batch.selectionSha256,batchExpectedNodeCount:batch.expectedNodes.length,verifiedBatchCount:progress.verifiedBatchCount,verifiedNodeCount:progress.verifiedNodeCount,selectionOutputId:selectionOutput.output_id,source_snapshot_ref:batch.index===0?state.sourceSnapshotRef:null,...selectionMetadata,evidenceHandoff:{policy:'verify_current_draft_then_publish_exact_next_batch',nextOperation:{arguments:{operation:'red_reference_apply_batches'},exactInputRefKeys:['batch_state'],inputRefRecipe:{batch_state:{source:'existing_input_ref',ref:refs.batch_state}}}},next_step:`Read only draftediting_selection_batch ${batch.index+1}/${state.batchCount} completely and submit it once through DraftEditing${batch.index===0?' with the compile source_snapshot_ref':' against the latest current draft without reusing the original source_snapshot_ref'}. After success, call RunProcessorScript red_reference_apply_batches again with the same batch_state ref; Processor reads and verifies the canonical current draft, so do not call Read for the current draft XML between batches. Do not read future batches, synthesize missing nodes, or call SubmitResult while deliveryComplete is false.`}};
}
export async function runRedReferenceProcessor(runtime){
 if(runtime.arguments?.operation==='red_reference_apply_batches')return runRedReferenceBatchProgress(runtime);
 const args=runtime.arguments,refs=runtime.execution.input_refs??{},compiling=args.operation==='red_reference_compile';
 if(!redReferenceOperations.includes(args.operation)||Object.keys(args).some(k=>!['operation','source_mode','subtitle_ids','allow_cross_cue_hold',...(compiling?['max_text_tracks']:['page'])].includes(k)))fail('red_reference_arguments_invalid');
 const pageIndex=compiling?null:(args.page??0);if(!compiling&&(!Number.isSafeInteger(pageIndex)||pageIndex<0))fail('red_reference_page_invalid');
 if(args.max_text_tracks!==undefined&&(!Number.isSafeInteger(args.max_text_tracks)||args.max_text_tracks<1||args.max_text_tracks>64))fail('red_reference_track_budget_invalid');
 const allowed=['context','caption_provenance','cleanup_result','word_alignment','source_word_records','prepared',...(compiling?['decoration_choices','workspace_state','id_map','native_full','native_summary','previous_ownership','previous_plan','selection_ownership']:[])];
 if(Object.keys(refs).some(k=>!allowed.includes(k)&&!/^r\d{3}$/u.test(k)))fail('red_reference_input_fields_invalid');
 if(!compiling&&pageIndex===0&&refs.prepared)fail('red_reference_first_page_must_create_prepared');
 if(!compiling&&pageIndex>0&&!refs.prepared)fail('red_reference_prepared_handoff_required');
 if(compiling&&!refs.prepared)fail('red_reference_prepared_handoff_required');
 const required=k=>{if(typeof refs[k]!=='string'||!refs[k])fail('red_reference_input_required:'+k);return refs[k];};
 const read=k=>runtime.readJsonRef(required(k));
 const handedOff=refs.prepared?read('prepared'):null;
 if(handedOff&&handedOff.schema!=='speaker-cut-red-reference-prepared/v1')fail('red_reference_prepared_schema_invalid');
 const handedOffMode=handedOff?.ledger?.context?.source_mode==='official_current_caption_snapshot'?'official_current_caption_snapshot':handedOff?'asr':null;
 const sourceMode=handedOffMode??args.source_mode??'official_current_caption_snapshot';
 if(!['asr','official_current_caption_snapshot'].includes(sourceMode)||args.source_mode!==undefined&&args.source_mode!==sourceMode)fail('red_reference_source_mode_invalid');
 const snapshot=runtime.readSnapshot(),draft=snapshot?.draft;
 if(!(sourceMode==='official_current_caption_snapshot'?['applied','empty'].includes(draft?.status):draft?.status==='applied')||!draft.current_draft_ref||!draft.xml_ref||!draft.source_snapshot_ref||!draft.canonical_revision||!draft.input_hash)fail('red_reference_official_applied_snapshot_required');
 const currentXml=runtime.readTextRef(draft.xml_ref),sourceSnapshot=null;
 const currentResourceMap=draft.resource_map_ref?runtime.readJsonRef(draft.resource_map_ref):[];
 const officialBaseline={draftRef:draft.current_draft_ref,canonicalRevision:draft.canonical_revision,inputHash:draft.input_hash,currentXmlSha256:hash(currentXml),resourceMapHash:hash(currentResourceMap)};
 const tree=parseCanonicalXml(currentXml);const mains=tree.children.filter(n=>n.tag==='main');if(mains.length!==1||!mains[0].children.length)fail('red_reference_nonempty_official_main_required');
 const canvasRatio=redReferenceRatioForCanvas(Number(tree.attrs.width),Number(tree.attrs.height));if(!canvasRatio)fail('red_reference_requires_supported_platform_canvas');
 if(args.allow_cross_cue_hold!==undefined&&typeof args.allow_cross_cue_hold!=='boolean')fail('red_reference_hold_flag_invalid');
 if(sourceMode==='asr'&&(args.subtitle_ids!==undefined||args.allow_cross_cue_hold!==undefined))fail('red_asr_mode_uses_context_flags');
 if(sourceMode==='official_current_caption_snapshot'&&args.subtitle_ids===undefined&&!handedOff?.ledger?.context?.subtitle_ids&&tree.children.filter(n=>n.tag==='multi').some(n=>n.children.some(c=>c.attrs.id?.startsWith('red_supported_'))))fail('red_reapplication_requires_explicit_original_caption_ids');
 const frozenSubtitleIds=sourceMode==='official_current_caption_snapshot'?handedOff?.ledger?.context?.subtitle_ids:undefined;
 const frozenHold=sourceMode==='official_current_caption_snapshot'?handedOff?.ledger?.context?.allow_cross_cue_hold:undefined;
 if(frozenSubtitleIds&&args.subtitle_ids!==undefined&&hash(args.subtitle_ids)!==hash(frozenSubtitleIds))fail('red_reference_frozen_source_arguments_mismatch');
 if(frozenHold!==undefined&&args.allow_cross_cue_hold!==undefined&&args.allow_cross_cue_hold!==frozenHold)fail('red_reference_frozen_source_arguments_mismatch');
 const subtitles=descendants(tree,'subtitle');
 const subtitleRows=subtitles.map(node=>{const times=node.children.filter(child=>child.tag==='time'),time=times[0],start=Number(time?.attrs.start),duration=Number(time?.attrs.duration);if(times.length!==1||!Number.isSafeInteger(start)||!Number.isSafeInteger(duration))fail('red_reference_subtitle_timeline_invalid');return{id:node.attrs.id,start_ms:start,duration_ms:duration};});
 const subtitleSelection=sourceMode==='official_current_caption_snapshot'?selectRedReferenceSubtitleTimeline(subtitleRows,frozenSubtitleIds??args.subtitle_ids):null;
 let context=sourceMode==='asr'?read('context'):{source_mode:sourceMode,source_snapshot_ref:draft.source_snapshot_ref,canonical_revision:draft.canonical_revision,canonical_draft_ref:draft.current_draft_ref,caption_provenance_ref:draft.source_snapshot_ref,ratio:canvasRatio,subtitle_ids:subtitleSelection.subtitleIds,allow_cross_cue_hold:frozenHold??args.allow_cross_cue_hold??false};
 if(sourceMode!=='asr'&&['context','caption_provenance','cleanup_result','word_alignment','source_word_records'].some(k=>refs[k]))fail('red_current_caption_uses_official_snapshot_only');
 if(context.canonical_draft_ref!==draft.current_draft_ref||context.ratio!==canvasRatio)fail('red_reference_context_scope_mismatch');
 // Current native compiler inserts newlines between sub nodes: do not flatten rich runs.
 for(const id of context.subtitle_ids??[]){const n=subtitles.find(n=>n.attrs.id===id),content=n?.children.filter(n=>n.tag==='content');if(!content||content.length!==1||content[0].children.length!==1||content[0].children[0].tag!=='sub')fail('red_reference_single_sub_caption_required');}
 const provenance=sourceMode==='asr'?runtime.readTextRef(required('caption_provenance')):JSON.stringify(officialBaseline),cleanup=sourceMode==='asr'?runtime.readTextRef(required('cleanup_result')):null;
 if(!provenance?.trim()||(sourceMode==='asr'&&!cleanup?.trim()))fail('red_reference_existing_asr_and_cleanup_evidence_required');
 const alignedWords=refs.word_alignment?read('word_alignment'):null,sourceWordRecords=refs.source_word_records?read('source_word_records'):{};
 if(!!refs.word_alignment!==!!refs.source_word_records)fail('red_reference_word_alignment_and_sources_required_together');
 if(alignedWords&&!context.word_alignment_ref)fail('red_reference_word_alignment_ref_required');
 const adapter=await createRedReferenceAdapter({skillDirectory});let input={currentXml,context,alignedWords,sourceWordRecords},prepared=adapter.prepare(input);
 const evidenceKey=index=>'r'+String(index).padStart(3,'0'),rKeys=Object.keys(refs).filter(k=>/^r\d{3}$/u.test(k)).sort();
 const scope={officialDraftStatus:draft.status,preparedState:draft.status==='applied'?'prepared_from_applied':'prepared_not_applied',currentDraftRef:draft.current_draft_ref,canonicalRevision:draft.canonical_revision,sourceSnapshotRef:draft.source_snapshot_ref,inputHash:draft.input_hash,resourceMapHash:hash(currentResourceMap),currentXmlSha256:hash(currentXml),contextHash:hash(sourceMode==='official_current_caption_snapshot'?Object.fromEntries(Object.entries(context).filter(([k])=>!['source_snapshot_ref','caption_provenance_ref'].includes(k))):context),provenanceHash:hash(provenance),cleanupHash:hash(cleanup),wordAlignmentHash:hash(alignedWords),sourceWordRecordsHash:hash(sourceWordRecords),referenceManifestHash:hash(manifest)};
 const comparableScope=value=>Object.fromEntries(Object.entries(value).filter(([k])=>!['sourceSnapshotRef','officialDraftStatus','preparedState'].includes(k)));
 let frozen={schema:'speaker-cut-red-reference-prepared/v1',scope,ledger:prepared.ledger};
 if(!compiling&&pageIndex>0){
  const old=handedOff;if(old.schema!==frozen.schema||hash(comparableScope(old.scope))!==hash(comparableScope(scope)))fail('red_reference_prepared_source_changed');
  if(sourceMode==='official_current_caption_snapshot'){context=old.ledger.context;input={...input,context};prepared=adapter.prepare(input);}
  if(hash(old.ledger)!==hash(prepared.ledger))fail('red_reference_prepared_ledger_changed');frozen=old;
 }
 const pageCount=prepared.pages.length;if(!compiling&&pageIndex>=pageCount)fail('red_reference_page_out_of_range');
 const expectedPrepareKeys=compiling?[]:Array.from({length:pageIndex},(_,index)=>evidenceKey(index));
 if(!compiling&&(rKeys.length!==expectedPrepareKeys.length||rKeys.some((key,index)=>key!==expectedPrepareKeys[index])))fail('red_reference_previous_page_evidence_required');
 if(!compiling)for(let index=0;index<pageIndex;index++)adapter.validateEvidencePage(prepared,read(evidenceKey(index)),index);
 const out=(id,value)=>({output_id:id,type:'text',format:'json',title:id,ref:runtime.writeJson(id+'.json',value)});
 const summary={operation:args.operation,officialDraftStatus:draft.status,preparedState:scope.preparedState,source_snapshot_ref:draft.source_snapshot_ref,current_draft_ref:draft.current_draft_ref,canvasRatio,actualDraftApplied:false,executionAllowed:false,visualEvaluation:'pending',sourceMode,subtitleTimingAdjustmentCount:prepared.summary.subtitle_timing_adjustment_count,...(subtitleSelection?{subtitleTrackSelection:subtitleSelection.policy,ignoredParallelSubtitleCount:subtitleSelection.ignoredParallelSubtitleCount}: {})};
 if(!compiling){
  const frozenArguments=sourceMode==='asr'?{source_mode:'asr'}:{};
  const currentKey=evidenceKey(pageIndex),nextPage=pageIndex+1,preparedOutput=out('red_prepared',frozen),pageOutput=out('page',prepared.pages[pageIndex].input),nextArguments=nextPage<pageCount?{operation:'red_reference_prepare',page:nextPage,...frozenArguments}:{operation:'red_reference_compile',...frozenArguments},nextResultKeys=Array.from({length:nextPage},(_,index)=>evidenceKey(index)),sourceRefKeys=sourceMode==='asr'?['context','caption_provenance','cleanup_result',...(refs.word_alignment?['word_alignment','source_word_records']:[])]:[];
  const inputRefRecipe={prepared:{source:'processor_output',output_id:'red_prepared',ref:preparedOutput.ref},...Object.fromEntries(sourceRefKeys.map(key=>[key,{source:'existing_input_ref',ref:refs[key]}])),...Object.fromEntries(nextResultKeys.map(key=>[key,key===currentKey?{source:'current_skill_model_result_ref'}:{source:'existing_input_ref',ref:refs[key]}]))};
  return{status:'ready',outputs:[preparedOutput,pageOutput],summary:{...summary,helper_id:RED_REFERENCE_HELPER,cue_count:prepared.ledger.model_input.cues.length,pageIndex,pageCount,wordAlignedCueCount:prepared.summary.word_aligned_cue_count,evidenceHandoff:{policy:'strict_serial_pages',sourceConfiguration:'reuse_complete_frozen_context_from_prepared',currentPageResultKey:currentKey,completedResultKeys:expectedPrepareKeys,nextOperation:{arguments:nextArguments,exactInputRefKeys:['prepared',...sourceRefKeys,...nextResultKeys],inputRefRecipe}},next_step:`Call SkillModel ${RED_REFERENCE_HELPER} with this exact page only. After it returns ${currentKey}, call RunProcessorScript with exactly the nextOperation arguments and input_refs keys; prepared must use the red_prepared ref above and restores the complete frozen source configuration, ${currentKey} must use that SkillModel result_ref, and no subtitle_ids, source_snapshot, or other guessed fields are allowed.`}};
 }
 const old=handedOff;if(old.schema!==frozen.schema||hash(comparableScope(old.scope))!==hash(comparableScope(scope)))fail('red_reference_prepared_source_changed');
 if(sourceMode==='official_current_caption_snapshot'){input={...input,context:old.ledger.context};prepared=adapter.prepare(input);}
 if(hash(old.ledger)!==hash(prepared.ledger))fail('red_reference_prepared_ledger_changed');
 const expectedCompileKeys=Array.from({length:prepared.pages.length},(_,index)=>evidenceKey(index));if(rKeys.length!==expectedCompileKeys.length||rKeys.some((key,index)=>key!==expectedCompileKeys[index]))fail('red_reference_all_page_evidence_required');
 const rawEvidenceTexts=expectedCompileKeys.map(key=>runtime.readTextRef(required(key))),pageEvidences=rawEvidenceTexts.map((text,index)=>{try{return JSON.parse(text);}catch{fail('red_reference_page_evidence_json_invalid:'+index);}}),evidence=adapter.mergeEvidence(prepared,pageEvidences);
 const filteredPreview=adapter.filterEvidence(prepared,evidence);
 const semanticCandidate=compileSemanticCandidate(adapter.semanticTemplate,prepared.ledger,filteredPreview.evidence,currentXml,{expectedHelperId:RED_REFERENCE_HELPER,keywordAddressPolicy:'red_character_anchor_range'});
 const decorationChoices=refs.decoration_choices?read('decoration_choices'):Object.fromEntries(semanticCandidate.events.filter(e=>e.role==='negation_cross').map(e=>[e.id,'cross']));
 const compiled=adapter.compile({...input,evidence,bindings:{draftRef:draft.current_draft_ref},decorationChoices});
 const group=['workspace_state','id_map','native_full','native_summary'],present=group.filter(k=>refs[k]);
 if(present.length&&present.length!==group.length)fail('red_reference_identity_evidence_group_incomplete');
 if(!!refs.previous_ownership!==!!refs.previous_plan)fail('red_reference_previous_ownership_and_plan_required_together');
 if(refs.previous_ownership&&!present.length)fail('red_reference_previous_ownership_requires_current_identity');
 let reuse={schema:'red-template-reuse-binding-needed/v1',executionAllowed:false,status:'awaiting_official_identity_and_native_reads',requiredInputs:group,existingCnPolicy:'reuse exact canonical IDs; never time-match or blindly add all CN',sourceSubtitleIds:context.subtitle_ids,blockers:['official_identity_and_native_evidence_not_supplied','formal_scoped_mutation_and_canonical_refresh_not_connected']};
 if(present.length&&draft.status==='applied'){const identityMap=normalizeOfficialIdMap({workspaceState:read('workspace_state'),idMap:read('id_map'),currentXml,evidenceRef:refs.id_map,sourceSnapshotRef:draft.source_snapshot_ref});const planner=await createReusePlanner({skillDirectory});reuse=planner({snapshot,currentXml,sourceSnapshot,semanticOutput:compiled,nativeIdentityMap:identityMap,nativeRead:read('native_full'),nativeSummary:read('native_summary'),previousOwnership:refs.previous_ownership?read('previous_ownership'):null,previousPlan:refs.previous_plan?read('previous_plan'):null,maxTextTracks:args.max_text_tracks??8});}
 const resourceMap=currentResourceMap;
 const resourceRows=Array.isArray(resourceMap)?resourceMap:[];
 const allowedFonts=new Set([manifest.prototypes.short.cn.font,manifest.prototypes.short.en.font]);
 const fontBindings={sourceSnapshotRef:draft.source_snapshot_ref,resource_map:resourceRows,font_bindings:resourceRows.filter(r=>r.type==='font'&&allowedFonts.has(r.lyra_resource)&&(!draft.available_blueprint_refs||draft.available_blueprint_refs.includes(r.asset_id))).map(r=>({resource_id:String(r.resource_id),blueprint_ref:r.asset_id,evidence_source:draft.resource_map_ref,resolved_resource:{resource_id:String(r.resource_id),blueprint_ref:r.asset_id}}))};
 const specs=new Map(compiled.candidate.source_specs.map(s=>[s.key,s]));
 const captionBindings=compiled.candidate.events.filter(e=>e.role.startsWith('cn_')).map(e=>{const node=compiled.plan.nodes.find(n=>n.id===e.id+'_cn');return{nodeId:node.id,xmlId:specs.get(e.source_key)?.subtitle_id,text:e.text,startMs:node.startMs,endMs:node.endMs};});
 const selection=compileRedSupportedSelection({plan:compiled.plan,currentXml,fontBindings,captionBindings:refs.selection_ownership?{captions:captionBindings,ownedNodes:read('selection_ownership')}:captionBindings,sourceSnapshotRef:draft.source_snapshot_ref});
 let selectionMetadata={},selectionOutput=[],batchStateOutput=null,batchState=null;
 if(selection.selection_expression){try{batchState=compileSelectionBatchState({selection:selection.selection_expression,currentDraftRef:draft.current_draft_ref,sourceSnapshotRef:draft.source_snapshot_ref,planHash:compiled.plan.planHash,manifest:selection.manifest});const first=batchState.batches[0];selectionMetadata=selectionReadMetadata(first.selectionExpression);batchStateOutput=out('red_batch_state',batchState);selectionOutput=[{output_id:'draftediting_selection_batch',type:'text',format:'text',title:`Red Selection batch 1/${batchState.batchCount}`,ref:runtime.writeText('red-supported-batch-001.selection',first.selectionExpression)}];}catch(error){selection.blockers.push(error.message);selection.report.status='blocked';selection.selection_expression=null;}}
 const keywordLocatorReport={schema:'red-keyword-range-report/v3',policy:'model_character_anchor_range_to_frozen_source_text_filter_invalid',rawEvidenceRefs:expectedCompileKeys.map(key=>refs[key]),rawEvidenceSha256:hash(rawEvidenceTexts),modelResultSha256:compiled.candidate.model_result_sha256,evidenceEdited:false,resolutions:compiled.candidate.keyword_range_resolutions??[],rejections:compiled.candidate.keyword_range_rejections??[],qualityCorrections:compiled.plan.recovery.keywordQualityRepair.corrections,executionAllowed:false};
 const holdFilteringReport={...compiled.crossCueHoldFiltering,rawEvidenceRefs:expectedCompileKeys.map(key=>refs[key]),rawEvidenceSha256:hash(rawEvidenceTexts),executionAllowed:false};
 const decorationFilteringReport={...compiled.decorationFiltering,rawEvidenceRefs:expectedCompileKeys.map(key=>refs[key]),rawEvidenceSha256:hash(rawEvidenceTexts),crossSizeScale:compiled.plan.recovery.decorationSizeScale,executionAllowed:false};
 const fullSelectionReport={...selection.report,fidelityLosses:selection.fidelityLosses,blockers:selection.blockers,manifest:selection.manifest,officialDraftStatus:draft.status,preparedState:scope.preparedState,actualDraftApplied:false};
 const parts=splitSelectionReport(fullSelectionReport),manifestOutput=out('red_selection_manifest',parts.manifestDetail),fidelityOutput=out('red_selection_fidelity',parts.fidelityDetail);
 const selectionReport={...parts.summary,detailArtifacts:{manifest:{outputId:manifestOutput.output_id,ref:manifestOutput.ref},fidelity:{outputId:fidelityOutput.output_id,ref:fidelityOutput.ref}},selectionArtifact:selectionOutput.length?{outputId:selectionOutput[0].output_id,ref:selectionOutput[0].ref}:null,batchStateArtifact:batchStateOutput?{outputId:batchStateOutput.output_id,ref:batchStateOutput.ref}:null};
 return{status:'ready',outputs:[...selectionOutput,...(batchStateOutput?[batchStateOutput]:[]),out('red_keyword_locator',keywordLocatorReport),out('red_cross_cue_hold_filter',holdFilteringReport),out('red_negation_cross_filter',decorationFilteringReport),out('red_selection_report',selectionReport),manifestOutput,fidelityOutput,out('red_content',compiled.content),out('red_native_plan',compiled.plan),out('red_semantic_candidate',compiled.candidate),out('red_reuse',reuse),out('red_scope',scope)],summary:{...summary,keywordRangeResolutionCount:keywordLocatorReport.resolutions.length,keywordRangeRejectionCount:keywordLocatorReport.rejections.length,keywordLocatorReportOutputId:'red_keyword_locator',crossCueHoldOriginalCount:holdFilteringReport.originalCount,crossCueHoldRetainedCount:holdFilteringReport.retainedCount,crossCueHoldFilteredCount:holdFilteringReport.filteredCount,crossCueHoldFilterOutputId:'red_cross_cue_hold_filter',negationCrossOriginalCount:decorationFilteringReport.originalCount,negationCrossRetainedCount:decorationFilteringReport.retainedCount,negationCrossFilteredCount:decorationFilteringReport.filteredCount,negationCrossFilterOutputId:'red_negation_cross_filter',negationCrossSizeScale:decorationFilteringReport.crossSizeScale,rawModelEvidenceSha256:keywordLocatorReport.rawEvidenceSha256,selectionStatus:selection.report.status,selectionOutputId:selectionOutput.length?'draftediting_selection_batch':null,batchStateOutputId:batchStateOutput?.output_id??null,draftEditingScriptOutputId:batchStateOutput?.output_id??null,batchIndex:batchState?0:null,batchNumber:batchState?1:null,batchCount:batchState?.batchCount??0,deliveryComplete:false,selectionBlockers:selection.blockers,fidelityLossCount:selection.fidelityLosses.length,...selectionMetadata,planHash:compiled.plan.planHash,nodeCount:compiled.plan.nodes.length,reuseStatus:reuse.status??'strict_diff_prepared_execution_blocked',nativeReuseBlockers:reuse.blockers,richRangesRetained:true,nativeMotionRetained:true,evidenceHandoff:batchStateOutput?{policy:'draftediting_controlled_script',nextOperation:{tool:'DraftEditing',arguments:{script_ref:batchStateOutput.ref},exactInputRefKeys:['script_ref']}}:null,next_step:batchStateOutput?`Submit the complete red_batch_state ref once as DraftEditing script_ref. DraftEditing validates the trusted Skill artifact, canonical readback, hashes, the ${batchState.batchCount} batch boundaries, and applies every missing batch serially; do not Read or replay individual Selection batches.`:'Read red_selection_report blockers and complete native plan; bind missing actual resources or resolve source issues. Do not use stale XML or claim applied.'}};
}
