import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
export const sha=value=>createHash('sha256').update(typeof value==='string'?value:JSON.stringify(value)).digest('hex');
const fail=m=>{throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const overlap=(a,b)=>a.startMs<b.endMs&&b.startMs<a.endMs;
const readRow=r=>({nativeId:r.id,type:r.type,text:['text','subtitle'].includes(r.type)?JSON.parse(r.attributes.content).text:null,startMs:r.timeline['start.ms'],endMs:r.timeline['end.ms'],layer:r.layout?.layer});
const fingerprint=node=>{const n=structuredClone(node);delete n.id;delete n.sourceRef;delete n.layoutMetrics;delete n.layerIntent;return sha(n);};
/** Mathematical occupancy/ordering only. Does not claim native track move support. */
export function budgetIntervals(rows,{maxTextTracks=8}={}) {
  if(!Number.isSafeInteger(maxTextTracks)||maxTextTracks<1)fail('invalid_track_budget');
  const items=rows.filter(r=>['text','subtitle'].includes(r.type));
  if(new Set(items.map(r=>r.key)).size!==items.length||items.some(r=>!Number.isSafeInteger(r.startMs)||!Number.isSafeInteger(r.endMs)||r.startMs<0||r.endMs<=r.startMs||!Number.isFinite(r.layer)))fail('invalid_interval_or_layer');
  const events=items.flatMap(r=>[[r.startMs,1],[r.endMs,-1]]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let active=0,peak=0;for(const [,d]of events){active+=d;peak=Math.max(peak,active);}
  const sorted=[...items].sort((a,b)=>a.layer-b.layer||a.key.localeCompare(b.key)),rank=new Map(),ambiguous=[];
  for(let i=0;i<sorted.length;i++){const a=sorted[i];let level=1;for(let j=0;j<i;j++){const b=sorted[j];if(overlap(a,b)){if(a.layer===b.layer)ambiguous.push([a.key,b.key]);level=Math.max(level,rank.get(b.key)+1);}}rank.set(a.key,level);}
  const lanes=Math.max(0,...rank.values());
  return{method:'half_open_intervals_and_observed_layer_order',simultaneousPeak:peak,orderedMinimumLanes:lanes,maxTextTracks,withinBudget:lanes<=maxTextTracks,ambiguousLayerPairs:ambiguous,assignment:Object.fromEntries(rank),trackMovesExecuted:false};
}
export async function createReusePlanner({skillDirectory}) {
  const {parseCanonicalXml,descendants}=await import(pathToFileURL(skillDirectory+'/scripts/semantic-pipeline/lib/vendor/xml-read.mjs'));
  return function planReuse({snapshot,currentXml,sourceSnapshot,semanticOutput,nativeIdentityMap=null,nativeRead,nativeSummary=null,previousOwnership=null,previousPlan=null,maxTextTracks=8}) {
    const draft=snapshot?.draft,source=sourceSnapshot?.baseline??(snapshot?.draft?{draftRef:snapshot.draft.current_draft_ref,canonicalRevision:snapshot.draft.canonical_revision,inputHash:snapshot.draft.input_hash}:null),output=semanticOutput,plan=output?.plan,candidate=output?.candidate;
    if(draft?.status!=='applied'||!draft.source_snapshot_ref||!draft.canonical_revision||!draft.xml_ref||!source||(sourceSnapshot!==null&&sourceSnapshot!==undefined&&sourceSnapshot.schema!=='custom-agent.source-snapshot.v1'))fail('official_applied_snapshot_required');
    if(draft.current_draft_ref!==source.draftRef||draft.canonical_revision!==source.canonicalRevision||plan?.draftRef!==source.draftRef||candidate?.baseline.canonical_draft_ref!==source.draftRef)fail('draft_scope_or_revision_mismatch');
    const {planHash,...planBody}=plan;if(sha(planBody)!==planHash||candidate.baseline.canonical_xml_sha256!==sha(currentXml)||plan.contentHash!==sha(output.content))fail('stale_or_modified_semantic_plan');
    if(nativeRead?.identity?.draftRef!==source.draftRef||!Array.isArray(nativeRead.rows))fail('fresh_native_read_scope_required');
    const memberships=readTrackMembership(nativeSummary,nativeRead);const rows=nativeRead.rows.map(r=>({...readRow(r),trackId:memberships.map.get(r.id)})),nativeById=new Map(rows.map(r=>[r.nativeId,r]));if(nativeById.size!==rows.length)fail('duplicate_native_ids');
    const root=parseCanonicalXml(currentXml),all=[];const walk=n=>{if(n.attrs?.id)all.push(n);n.children?.forEach(walk);};walk(root);
    const xmlById=new Map(all.map(n=>[n.attrs.id,n]));if(xmlById.size!==all.length)fail('duplicate_xml_ids');
    const canonicalText=id=>{const node=xmlById.get(id);if(!node||!['subtitle','text'].includes(node.tag))fail('caption_xml_type_required');const contents=node.children.filter(n=>n.tag==='content');if(contents.length!==1||contents[0].children.length!==1||contents[0].children[0].tag!=='sub'||contents[0].children[0].children.length)fail('single_plain_sub_content_required_no_multisub_flattening');const times=node.children.filter(n=>n.tag==='time');if(times.length!==1||times[0].attrs.start===undefined)fail('absolute_existing_caption_time_required');const startMs=Number(times[0].attrs.start),endMs=startMs+Number(times[0].attrs.duration);return{xmlId:id,type:node.tag,text:contents[0].children[0].attrs.text??'',startMs,endMs};};
    const blockers=['formal_scoped_mutation_and_canonical_refresh_not_connected'];if(!memberships.known)blockers.push('native_track_membership_unknown_summary_required');
    const mappings=new Map();
    if(nativeIdentityMap){
      if(nativeIdentityMap.draftRef!==source.draftRef||nativeIdentityMap.canonicalRevision!==source.canonicalRevision||nativeIdentityMap.sourceSnapshotRef!==draft.source_snapshot_ref||!nativeIdentityMap.evidenceRef||!Array.isArray(nativeIdentityMap.entries))fail('native_identity_evidence_scope_mismatch');
      const used=new Set(),usedXml=new Set();for(const m of nativeIdentityMap.entries){if(usedXml.has(m.xmlId)||used.has(m.nativeId))fail('nonbijective_native_identity');usedXml.add(m.xmlId);if(!['text','subtitle'].includes(xmlById.get(m.xmlId)?.tag)){const other=nativeById.get(m.nativeId);if(!other||other.type!==xmlById.get(m.xmlId)?.tag)fail('nontext_native_identity_mismatch');used.add(m.nativeId);continue;}const c=canonicalText(m.xmlId),r=nativeById.get(m.nativeId);if(!r||c.text!==r.text||c.startMs!==r.startMs||c.endMs!==r.endMs)fail('native_identity_content_or_time_mismatch');mappings.set(m.xmlId,{...m,canonical:c,native:r});used.add(m.nativeId);}
    }else blockers.push('official_xml_to_native_identity_mapping_missing');
    const previous=new Map();
    if(previousOwnership){
      if(previousOwnership.schema!=='red-template-applied-ownership/v1'||previousOwnership.draftRef!==source.draftRef||!previousOwnership.appliedReceiptRef||!previousOwnership.sourcePlanHash||!Array.isArray(previousOwnership.nodes))fail('applied_ownership_required');
      const {planHash:oldHash,...oldBody}=previousPlan??{};if(!oldHash||sha(oldBody)!==oldHash||oldHash!==previousOwnership.sourcePlanHash||previousPlan.draftRef!==source.draftRef)fail('previous_applied_plan_hash_mismatch');
      const used=new Set();for(const old of previousOwnership.nodes){if(previous.has(old.identityKey)||used.has(old.nativeId))fail('duplicate_owned_binding');const oldNode=previousPlan.nodes.find(n=>n.id===old.logicalNodeId);if(!oldNode||fingerprint(oldNode)!==old.desiredNodeHash||oldNode.text!==old.expectedText||oldNode.startMs!==old.startMs||oldNode.endMs!==old.endMs)fail('ownership_not_in_previous_plan');const m=mappings.get(old.xmlId);if(!m||m.nativeId!==old.nativeId||m.native.type!==(old.nativeType??old.type)||m.native.text!==old.expectedText||m.native.startMs!==old.startMs||m.native.endMs!==old.endMs)fail('owned_node_changed_or_unbound');const currentRaw=nativeRead.rows.find(r=>r.id===old.nativeId);if(!old.nativeReadSha256||old.nativeReadSha256!==nativeOwnedRowHash(currentRaw))fail('owned_native_style_layout_changed_or_unproven');previous.set(old.identityKey,old);used.add(old.nativeId);}
    }
    const specs=new Map(candidate.source_specs.map(s=>[s.key,s]));
    const identities=new Map(),desired=[];
    const cnEvents=candidate.events.filter(e=>e.role.startsWith('cn_'));
    for(const e of cnEvents){const s=specs.get(e.source_key);if(!['asr','current_caption'].includes(s?.kind)||!s.subtitle_id)fail('explicit_source_subtitle_identity_required');const id='caption:'+s.subtitle_id+':'+e.source_range.join('-');identities.set(e.id+'_cn',{key:id+':cn',xmlId:s.subtitle_id,language:'cn',sourceRange:e.source_range,sourceText:s.text});identities.set(e.id+'_en',{key:id+':en',language:'en'});}
    for(const e of candidate.events){const s=specs.get(e.source_key);if(s?.kind==='derived_text'){identities.set(e.id,{key:'title:'+e.role});identities.set(e.id+'_rear_line',{key:'line:'+e.role});}if(e.role==='keyword_overlay'){const parent=specs.get(e.source_key);identities.set(e.id,{key:'decoration:cross:'+parent.subtitle_id+':'+e.source_range.join('-')});}}
    const operations=[],seen=new Set();let newLayer=Math.max(0,...rows.map(r=>r.layer??0));
    for(const node of plan.nodes){const identity=identities.get(node.id);if(!identity||seen.has(identity.key))fail('unmapped_or_duplicate_desired_identity');seen.add(identity.key);const old=previous.get(identity.key),desiredHash=fingerprint(node);let mapping,targetType,operation,reason;
      if(old){mapping=mappings.get(old.xmlId);targetType=mapping.canonical.type;operation=old.desiredNodeHash===desiredHash?'retain':'update_owned';reason='exact_applied_ownership';}
      else if(identity.language==='cn'){
        const current=canonicalText(identity.xmlId);mapping=mappings.get(identity.xmlId);targetType=current.type;
        if(identity.sourceRange[0]!==0||identity.sourceRange[1]!==current.text.length||node.text!==current.text){operation='blocked_reuse';reason='one_existing_caption_requires_verified_split_without_recreation';blockers.push(reason+':'+identity.xmlId);}
        else{operation='update_existing_cn';reason='exact_canonical_caption_id';}
      }else{operation='add_owned';targetType=node.role.startsWith('en_')?'subtitle':'text';reason='new_packaging_identity';}
      if(mapping){if(targetType==='subtitle')blockers.push('typed_subtitle_rich_update_unverified:'+identity.key);if(node.startMs!==mapping.native.startMs||node.endMs!==mapping.native.endMs)blockers.push('typed_timing_update_unverified:'+identity.key);}
      else if(operation!=='add_owned')blockers.push('native_id_not_bound:'+identity.key);
      if(operation==='add_owned'&&targetType==='subtitle')blockers.push('typed_subtitle_add_and_track_placement_unverified:'+identity.key);
      const layer=mapping?.native.layer??++newLayer;
      desired.push({key:identity.key,type:targetType,startMs:node.startMs,endMs:node.endMs,layer,trackId:mapping?.native.trackId,nativeId:mapping?.nativeId});
      operations.push({identityKey:identity.key,logicalNodeId:node.id,operation,reason,targetType,nativeType:mapping?.native.type??null,xmlId:old?.xmlId??identity.xmlId??null,nativeId:mapping?.nativeId??null,expectedBefore:mapping?.canonical??null,desiredNodeHash:desiredHash,desired:node,trackPolicy:mapping?'preserve_current_membership':'reuse_nonoverlapping_lane_candidate',executable:false});
    }
    for(const [key,old]of previous)if(!seen.has(key)){if(key.endsWith(':cn')){blockers.push('original_cn_removal_forbidden:'+key);operations.push({identityKey:key,operation:'retain_original_cn',nativeId:old.nativeId,executable:false});}else operations.push({identityKey:key,operation:'remove_owned',nativeId:old.nativeId,expectedBefore:old,executable:false});}
    const touched=new Set(operations.filter(o=>o.operation!=='retain_original_cn').map(o=>o.nativeId).filter(Boolean)),untouched=rows.filter(r=>['text','subtitle'].includes(r.type)&&!touched.has(r.nativeId)).map(r=>({...r,key:'untouched:'+r.nativeId}));
    // An unresolved existing CN is already represented by an untouched actual row; avoid inventing a duplicate for the budget.
    const budgetRows=[...untouched,...desired.filter(d=>d.nativeId||operations.find(o=>o.identityKey===d.key)?.operation==='add_owned')];
    const budget=budgetIntervals(budgetRows,{maxTextTracks});if(!budget.withinBudget)blockers.push('ordered_text_lane_budget_exceeded');if(budget.ambiguousLayerPairs.length)blockers.push('overlapping_equal_layer_order_unresolved');
    if(operations.some(o=>o.operation==='add_owned'))blockers.push('track_placement_and_layer_preservation_unverified');
    const trackSlots=new Map();for(const row of budgetRows.filter(r=>r.trackId)){if(!trackSlots.has(row.trackId))trackSlots.set(row.trackId,[]);trackSlots.get(row.trackId).push(row);}
    const fixedTrackConflicts=[];for(const [trackId,list]of trackSlots)for(let i=0;i<list.length;i++)for(let j=0;j<i;j++)if(overlap(list[i],list[j]))fixedTrackConflicts.push({trackId,keys:[list[i].key,list[j].key]});
    const proposedTrackByKey={};let newTracks=0;
    for(const row of budgetRows.filter(r=>!r.trackId).sort((a,b)=>a.startMs-b.startMs||a.layer-b.layer)){let choice=[...trackSlots].find(([,list])=>list.every(other=>!overlap(row,other)))?.[0];if(!choice){choice='candidate-new-text-track-'+(++newTracks);trackSlots.set(choice,[]);}trackSlots.get(choice).push(row);proposedTrackByKey[row.key]=choice;}
    budget.trackMembershipKnown=memberships.known;budget.currentTextTrackCount=memberships.known?new Set(rows.filter(r=>['text','subtitle'].includes(r.type)).map(r=>r.trackId)).size:null;
    budget.preservedMembershipTrackCount=memberships.known?trackSlots.size:null;budget.newTrackCandidates=newTracks;budget.proposedTrackByKey=proposedTrackByKey;budget.fixedTrackConflicts=fixedTrackConflicts;
    if(fixedTrackConflicts.length)blockers.push('existing_track_interval_conflict_requires_verified_move');
    if(memberships.known&&trackSlots.size>maxTextTracks)blockers.push('preserved_membership_track_budget_exceeded_no_automatic_move');
    const layerChecks=[];for(const node of plan.nodes.filter(n=>n.layerIntent?.behindLogicalId)){const a=operations.find(o=>o.logicalNodeId===node.id),b=operations.find(o=>o.logicalNodeId===node.layerIntent.behindLogicalId),da=desired.find(d=>d.key===a?.identityKey),db=desired.find(d=>d.key===b?.identityKey);const passed=!!da&&!!db&&da.layer<db.layer;layerChecks.push({behind:node.id,inFront:node.layerIntent.behindLogicalId,passed});if(!passed)blockers.push('existing_title_rear_line_order_requires_verified_layer_update');}
    budget.layerChecks=layerChecks;
    const mainFingerprint=sha(nativeRead.rows.filter(r=>!['text','subtitle'].includes(r.type)));
    const result={schema:'red-template-reuse-diff/v1',draftRef:source.draftRef,baseline:{sourceSnapshotBodyRead:sourceSnapshot!==null&&sourceSnapshot!==undefined,sourceSnapshotRef:draft.source_snapshot_ref,canonicalRevision:source.canonicalRevision,xmlSha256:sha(currentXml),nativeReadSha256:sha(nativeRead),sourcePlanHash:planHash,mainFingerprint},operations,budget,untouchedNativeIds:rows.filter(r=>!touched.has(r.nativeId)).map(r=>r.nativeId),counts:Object.fromEntries(['update_existing_cn','add_owned','update_owned','retain','remove_owned','blocked_reuse'].map(kind=>[kind,operations.filter(o=>o.operation===kind).length])),blockers:[...new Set(blockers)],executionAllowed:false,mainTrackMutation:false,ownershipStatus:'not_applied_do_not_promote_to_ownership_ledger'};
    return {...result,diffHash:sha(result)};
  };
}
/** Normalize the observed official id_map.json array, not time-based matching.
 * sourceSnapshotRef is separately read from the SDK draft snapshot; the archived
 * workspace state does not carry it and this function never fabricates one. */
export function normalizeOfficialIdMap({workspaceState,idMap,currentXml,evidenceRef,sourceSnapshotRef}) {
  const d=workspaceState?.draft;
  if(workspaceState?.schema!=='custom-agent.editing-workspace-state.v1'||d?.status!=='applied'||!d.current_draft_ref||!d.canonical_revision||!workspaceState.refs?.id_map_ref||!evidenceRef)fail('official_workspace_mapping_evidence_required');
  if(d.canonical_xml_sha256!=='sha256:'+sha(currentXml))fail('official_mapping_xml_hash_mismatch');
  if(!Array.isArray(idMap)||idMap.some(m=>typeof m.seg_id!=='string'||!m.seg_id||typeof m.xml_id!=='string'||!m.xml_id)||new Set(idMap.map(m=>m.xml_id)).size!==idMap.length||new Set(idMap.map(m=>m.seg_id)).size!==idMap.length)fail('invalid_official_id_map');
  return{draftRef:d.current_draft_ref,canonicalRevision:d.canonical_revision,sourceSnapshotRef:sourceSnapshotRef??null,evidenceRef,officialIdMapRef:workspaceState.refs.id_map_ref,workspaceStateHash:sha(workspaceState),idMapHash:sha(idMap),entries:idMap.map(m=>({xmlId:m.xml_id,nativeId:m.seg_id})),bindingState:sourceSnapshotRef?'requires_matching_sdk_snapshot_and_native_read':'archived_mapping_only_sdk_source_snapshot_ref_missing',freshNativeRead:false};
}

export function nativeOwnedRowHash(row) {
  const normalize=x=>Array.isArray(x)?x.map(normalize):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,normalize(x[k])])):x;
  const data=structuredClone(row);if(data?.attributes?.content)data.attributes.content=JSON.parse(data.attributes.content);return sha(normalize(data));
}
export function readTrackMembership(summary,full) {
  if(!summary)return{known:false,map:new Map()};
  if(summary.identity?.draftRef!==full.identity?.draftRef||!Array.isArray(summary.rows))fail('native_summary_scope_mismatch');
  const map=new Map(),ids=new Set(full.rows.map(r=>r.id));
  for(const track of summary.rows.filter(r=>r.type==='track')){if(!Array.isArray(track.attributes?.segments))fail('native_track_segments_required');for(const id of track.attributes.segments){if(!ids.has(id)||map.has(id))fail('native_track_membership_not_exact');map.set(id,track.id);}}
  if(full.rows.some(r=>!map.has(r.id)))fail('native_track_membership_incomplete');return{known:true,map};
}
