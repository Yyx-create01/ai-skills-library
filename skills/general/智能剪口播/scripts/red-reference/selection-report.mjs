import {createHash} from 'node:crypto';
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const descriptions={
 animation_resource_pending:'原生动效未映射到此正式 Selection，不能称动态一致。',
 keyword_field_not_supported:'局部字号/描边等字段缺失；保留原句内已支持的关键词颜色和粗体。',
 keyword_size_omission_changes_anchor_alignment:'省略局部放大会影响边侧锚点，需实帧检查。',
 line_geometry_pending:'标题后线非等比缩放未映射，线条几何待校准。',
 numeric_mapping_render_pending:'字号/位置/描边/阴影数值采用当前映射，仍需实帧校准。',
 physical_track_placement_pending:'物理轨道、实际层级须正式回读，计划数量不能替代。',
 reference_title_timing_preset:'标题与后线采用参考开场时间窗；原模型时间决策完整保留在明细。',
 unsupported_node_transform:'部分原生变换字段未映射，具体字段见明细。',
 whole_cue_layout_adaptation:'为完整保留长句，使用模板既有长句档或居中布局；不做内容驱动缩放，可读性待校准。',
 title_separator_layout:'使用模型原文的明确分隔符布局为两行；原文映射见明细。',
 title_width_overflow_allowed:'标题保持模型原文和模板字号；测宽超出参考预算但不阻塞，须实帧检查裁切或遮挡。',
 existing_cn_timing_adjusted:'复用中文字幕正文和ID不变，时间按当前红白计划更新；前后时段见明细。',
 unsupported_global_style:'存在未映射的全句样式字段，必须先读对应明细。',
};
/** Only partitions report data; never compiles or alters Selection or a draft. */
export function splitSelectionReport(report){
 const {manifest,fidelityLosses,...base}=report;
 if(!Array.isArray(manifest)||!Array.isArray(fidelityLosses))throw Error('selection_report_details_required');
 const binding={sourceSnapshotRef:base.sourceSnapshotRef,sourcePlanHash:base.sourcePlanHash,currentXmlSha256:base.currentXmlSha256,selectionSha256:base.selectionSha256};
 const manifestDetail={schema:'red-selection-manifest/v1',binding,manifest};
 const fidelityDetail={schema:'red-selection-fidelity/v1',binding,fidelityLosses};
 const grouped=new Map();for(const loss of fidelityLosses){if(!grouped.has(loss.code))grouped.set(loss.code,{code:loss.code,count:0,nodes:new Set(),example:loss});const g=grouped.get(loss.code);g.count++;if(loss.nodeId!==null&&loss.nodeId!==undefined)g.nodes.add(loss.nodeId);}
 const fidelityLossSummary=[...grouped.values()].map(g=>{const detail=String(g.example.detail??'');return{code:g.code,count:g.count,affectedNodeCount:g.nodes.size,summary:descriptions[g.code]??'未归类效果差距：应用前必须读取完整对应明细。',example:{nodeId:g.example.nodeId??null,detail:detail.slice(0,240),truncated:detail.length>240},readBeforeApply:!descriptions[g.code]||g.code==='unsupported_global_style'};});
 const roleCounts={};for(const row of manifest)roleCounts[row.role]=(roleCounts[row.role]??0)+1;
 const titleWindows=manifest.filter(r=>/^title_/.test(r.role)).map(({nodeId,xmlId,role,startMs,endMs})=>({nodeId,xmlId,role,startMs,endMs}));
 const summary={...base,reportSchema:'red-selection-summary/v2',fidelityLossCount:fidelityLosses.length,fidelityLossSummary,executionSummary:{manifestCount:manifest.length,roleCounts,originalCnXmlIds:manifest.filter(r=>r.role.startsWith('cn_')).map(r=>r.xmlId),titleWindows},detailPayloadSha256:{manifest:hash(manifestDetail),fidelity:hash(fidelityDetail)},readPolicy:{default:'Use the resumable red_batch_state as the single DraftEditing script_ref. Do not read or replay individual Selection batches. DraftEditing verifies canonical progress and applies every missing batch serially; final delivery requires script_execution.deliveryComplete=true and delivery_receipt_ref.',manifest:'Read red_selection_manifest when comparing the verified final readback by IDs/text/times/fonts/ranges, diagnosing a node, or establishing rerun ownership. Final claims require the relevant complete manifest evidence.',fidelity:'All loss codes/counts are listed here. Read red_selection_fidelity before applying if readBeforeApply=true, a specific field/value/node must be reviewed, or before any fidelity acceptance claim. Do not claim full fidelity from this summary.',blocked:'Read blockers first. Missing batch state stays blocked; do not infer a ref or use an old Selection.'}};
 return{summary,manifestDetail,fidelityDetail};
}
