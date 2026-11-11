import { analysisResult, semanticUnitsResult, deletionValidationResult, retainedReviewResult, finalizeResult } from "./cleanup.mjs";
import { draftInput, instanceTranscripts, draftSelection } from "./draft-input.mjs";
import { escapeXml } from "./xml-source.mjs";
import { rawAsset, rawTranscripts } from "./raw-input.mjs";
import { orderXmlEvidence } from "./xml-evidence-order.mjs";
import { selectionXmlLiteral } from "./selection-literal.mjs";
import { selectionReadMetadata } from "./selection-read-windows.mjs";
import { topicOperations } from "./topic-protocol.mjs";
import { prepareTopicCut } from "./topic-cut.mjs";
import { manuscriptText } from "./topic-catalog.mjs";
import { freezeTranscriptEvidence, requireTranscriptEvidence, validateEvidenceSlots } from "./processor-input-binding.mjs";
import { compileCutDraftState, CUT_DRAFT_STATE_OUTPUT_ID } from "./cut-draft-state.mjs";

export const operations = ["prepare_source", "analyze", "prepare_semantic_units", "prepare_deletion_validation", "prepare_retained_review", "finalize", ...topicOperations];
const longSilencePolicies = ["auto_remove_over_2000", "query_controlled"];

export async function runCleanupProcessor(runtime) {
  const args = runtime.arguments, refs = runtime.execution.input_refs ?? {}, snapshot = runtime.readSnapshot();
  if (!operations.includes(args.operation)) throw new Error("Unsupported speaker-cut helper operation");
  const topicOperation = topicOperations.includes(args.operation);
  const allowed = args.operation === "prepare_source" ? ["operation", "input_type", "draftRef", "cut_mode", "long_silence_policy"]
    : args.operation === "finalize" ? ["operation"] : args.operation === "analyze" || topicOperation ? ["operation", "page"]
      : args.operation === "prepare_semantic_units" ? ["operation", "page", "flows"] : ["operation", "page", "flow", "flows"];
  const topicKeys = Object.keys(refs).filter(key => /^t\d{3}$/u.test(key) || ["topic_plan", "topic_review"].includes(key));
  const malformedReviewKeys = Object.keys(refs).filter(key => /^r/iu.test(key) && !/^r\d{3}$/u.test(key));
  if (malformedReviewKeys.length) throw new Error(`processor_input_ref_key_must_be_decimal_rNNN:${malformedReviewKeys.join(",")}`);
  if (Object.keys(args).some(key => !allowed.includes(key)) || Object.keys(refs).some(key => !["ledger", "source_snapshot"].includes(key)
    && !/^r\d{3}$/u.test(key) && !topicKeys.includes(key)) || (topicKeys.length && !topicOperation && args.operation !== "finalize")) throw new Error("processor_fields_unsupported");
  const ordered = Object.keys(refs).filter(key => /^r\d{3}$/u.test(key)).sort();
  if (ordered.some((key, index) => key !== `r${String(index).padStart(3, "0")}`)) throw new Error("processor_input_ref_order_has_gaps");
  const received = ordered.map(k => runtime.readJsonRef(refs[k]));
  validateEvidenceSlots(args.operation, ordered, received, []);
  const evidenceOrder = topicOperation || ["prepare_semantic_units", "prepare_deletion_validation", "prepare_retained_review", "finalize"].includes(args.operation)
    ? orderXmlEvidence(received) : { values: received, reordered: [] };
  const values = evidenceOrder.values;
  const output = (id, value, format = "json") => ({ output_id: id, type: "text", format, title: id,
    ref: format === "json" ? runtime.writeJson(`${id}.json`, value) : runtime.writeText(`${id}.txt`, value) });
  if (args.operation === "prepare_source") {
    let ledger;
    const cutMode = args.cut_mode ?? "clean_cut";
    if (!["clean_cut", "topic_cut"].includes(cutMode)) throw new Error("cut_mode_invalid");
    if (cutMode === "topic_cut" && args.input_type !== "assets") throw new Error("topic_cut_requires_raw_assets");
    if (cutMode === "topic_cut" && args.long_silence_policy !== undefined) throw new Error("long_silence_policy_not_supported_for_topic_cut");
    const longSilencePolicy = args.long_silence_policy ?? "auto_remove_over_2000";
    if (!longSilencePolicies.includes(longSilencePolicy)) throw new Error("long_silence_policy_invalid");
    if (args.input_type === "draft") {
      if (!authorizedDraftHandoff(snapshot, args.draftRef)) throw new Error("draft_handoff_ref_mismatch");
      const draftXml = runtime.readTextRef(snapshot.draft.xml_ref);
      const resourceMap = bindDraftTranscriptResources(draftXml, runtime.readJsonRef(snapshot.draft.resource_map_ref), values);
      ledger = draftInput(draftXml, resourceMap, snapshot.draft);
      if (values.length) ledger = freezeTranscriptEvidence(ledger, instanceTranscripts(ledger, values));
    } else if (args.input_type === "assets") {
      const map = runtime.readJsonRef(snapshot.draft.resource_map_ref);
      if (!values.length || values.some(v => v.schema !== "custom-agent.media-index.transcript.v1")) throw new Error("raw_input_requires_full_transcripts");
      if (cutMode === "topic_cut" && values.some(value => map.find(resource => resource.metadata?.assetLibraryAssetId === value.assetId)?.type !== "video")) {
        throw new Error("topic_cut_requires_video_resources");
      }
      const draftXml = runtime.readTextRef(snapshot.draft.xml_ref);
      const projected = cutMode === "clean_cut" ? projectAssetInputOntoCurrentDraft(draftXml, map, snapshot.draft, values) : undefined;
      if (projected) ledger = freezeTranscriptEvidence(projected, instanceTranscripts(projected, values));
      else {
        if (!emptyDraftXml(draftXml)) throw new Error("asset_input_conflicts_with_existing_draft_use_draft_input");
        const assets = values.map(v => rawAsset(v, map));
        ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "assets", assets, assetIds: assets.map(a => a.assetId),
          baseline: snapshot.draft, targetDraftWasEmpty: true };
        ledger = freezeTranscriptEvidence(ledger, rawTranscripts(ledger, values));
      }
    } else throw new Error("explicit_input_type_required");
    if (args.cut_mode !== undefined) ledger.cutMode = cutMode;
    if (cutMode === "clean_cut") ledger.longSilencePolicy = longSilencePolicy;
    return { status: "ready", outputs: [output("source_ledger", ledger)],
      summary: { assetIds: ledger.assetIds, ledgerBinding: { outputId: "source_ledger" },
        effectiveInputType: ledger.mode, ...(ledger.inputProjection ? { inputProjection: ledger.inputProjection } : {}),
        ...(cutMode === "clean_cut" ? { longSilencePolicy } : {}),
        source_snapshot_ref: ledger.baseline.source_snapshot_ref, no_effect: !ledger.assetIds.length } };
  }
  if (!refs.ledger) throw new Error("source_ledger_required");
  const ledger = runtime.readJsonRef(refs.ledger);
  if (ledger.schema !== "studio.edit.speaker-cut.input-ledger.v1" || !["assets", "draft"].includes(ledger.mode)) throw new Error("source_ledger_schema_invalid");
  if (!["clean_cut", "topic_cut"].includes(ledger.cutMode ?? "clean_cut")) throw new Error("cut_mode_invalid");
  const longSilencePolicy = ledger.longSilencePolicy ?? "query_controlled";
  if (!longSilencePolicies.includes(longSilencePolicy)) throw new Error("long_silence_policy_invalid");
  if (ledger.cutMode === "topic_cut" && longSilencePolicy === "auto_remove_over_2000") throw new Error("long_silence_policy_not_supported_for_topic_cut");
  if ((topicOperation || topicKeys.length) && ledger.cutMode !== "topic_cut") throw new Error("topic_evidence_not_allowed_in_clean_cut");
  validateEvidenceSlots(args.operation, [], [], topicKeys.map(key => [key, runtime.readJsonRef(refs[key])]));
  if (!refs.source_snapshot || ledger.baseline.input_hash !== snapshot.draft.input_hash
    || ledger.baseline.current_draft_ref !== snapshot.draft.current_draft_ref) throw new Error("source_snapshot_changed_or_missing");
  if (args.operation !== "analyze") requireTranscriptEvidence(ledger);
  let result, refreshedLedger, topic;
  if (topicOperation || (args.operation === "finalize" && ledger.cutMode === "topic_cut")) {
    const keys = topicKeys.filter(key => /^t\d{3}$/u.test(key)).sort();
    if (keys.some((key, i) => key !== `t${String(i).padStart(3, "0")}`)) throw new Error("topic_input_ref_order_has_gaps");
    topic = prepareTopicCut(ledger, values, { recalls: keys.map(key => runtime.readJsonRef(refs[key])),
      plan: refs.topic_plan ? runtime.readJsonRef(refs.topic_plan) : undefined,
      review: refs.topic_review ? runtime.readJsonRef(refs.topic_review) : undefined }, args.operation, args.page ?? 0);
    if (topicOperation) return { status: "ready", outputs: [output("page", topic.page),
      output("cleanup_plan", topic.cleanup), output("topic_catalog", topic.catalog)],
      summary: { operation: args.operation, cutMode: "topic_cut", pageIndex: topic.page.pageIndex,
        pageCount: topic.page.pageCount, ledgerBinding: { inputKey: "ledger" },
        cleanupEvidenceCount: values.length, topicRecallEvidenceCount: keys.length,
        source_snapshot_ref: ledger.baseline.source_snapshot_ref, actualDraftApplied: false } };
  }
  if (args.operation === "analyze") {
    const transcripts = ledger.mode === "draft" ? instanceTranscripts(ledger, values) : rawTranscripts(ledger, values);
    if (ledger.mode === "draft" && !transcripts.length) return { status: "no_effect", summary: { no_effect: true, source_snapshot_ref: ledger.baseline.source_snapshot_ref } };
    const frozenLedger = freezeTranscriptEvidence(ledger, transcripts);
    result = analysisResult(transcripts, args.page ?? 0);
    if (frozenLedger !== ledger) refreshedLedger = output("source_ledger", frozenLedger);
  } else if (args.operation === "prepare_semantic_units") result = semanticUnitsResult(values, args.page ?? 0, { ...args, nativeSentenceRows: ledger.nativeSentenceRows });
  else if (args.operation === "prepare_deletion_validation") result = deletionValidationResult(values, args.page ?? 0, { ...args, nativeSentenceRows: ledger.nativeSentenceRows });
  else if (args.operation === "prepare_retained_review") result = retainedReviewResult(values, args.page ?? 0, { ...args, nativeSentenceRows: ledger.nativeSentenceRows });
  else {
    result = topic?.plan ?? finalizeResult(values, { nativeSentenceRows: ledger.nativeSentenceRows, longSilencePolicy });
    const prepared = ledger.mode === "draft" ? draftSelection(ledger, result) : rawSelection(ledger, result);
    const selectionMetadata = prepared.selection ? selectionReadMetadata(prepared.selection) : {};
    const cutMode = ledger.cutMode ?? "clean_cut";
    const cutDraftState = prepared.selection ? compileCutDraftState({
      selection: prepared.selection,
      currentDraftRef: ledger.baseline.current_draft_ref,
      sourceSnapshotRef: ledger.baseline.source_snapshot_ref,
      cutMode,
      finalPlan: result,
    }) : undefined;
    const cutDraftStateOutput = cutDraftState ? output(CUT_DRAFT_STATE_OUTPUT_ID, cutDraftState) : undefined;
    return { status: "ready", outputs: [output("final_plan", result), output("deletion_report", {
      repetitionCoverage: result.repetitionCoverage, deletions: prepared.report,
      plannedActions: result.decisions, restorations: result.finalReviewRestorations,
      automaticCleanup: result.automaticCleanup,
      semanticBoundaryFiltering: result.semanticBoundaryFiltering,
      ...(topic ? { topicOmissions: result.topicOmissions, omittedUnits: topic.manuscript.omissions,
        topicUnavailable: topic.manuscript.unavailable, topicStatus: topic.manuscript.status } : {}),
    }),
      ...(cutDraftStateOutput ? [cutDraftStateOutput] : []),
      ...(topic ? [output("manuscript", topic.manuscript), output("manuscript_text", manuscriptText(topic.manuscript), "text"),
        output("source_map", { schema: "studio.edit.speaker-cut.topic-source-map.v1", snapshotId: topic.catalog.snapshotId,
          entries: topic.manuscript.sourceMap })] : [])],
      summary: { source_snapshot_ref: ledger.baseline.source_snapshot_ref, no_effect: !prepared.selection,
        ...(prepared.selection ? {
          selectionTextChars: selectionMetadata.selectionTextChars,
          selectionLineCount: selectionMetadata.selectionLineCount,
          cutDraftStateOutputId: CUT_DRAFT_STATE_OUTPUT_ID,
          draftEditingScriptOutputId: CUT_DRAFT_STATE_OUTPUT_ID,
          deliveryComplete: false,
          evidenceHandoff: { policy: "draftediting_controlled_script", nextOperation: {
            tool: "DraftEditing", arguments: { script_ref: cutDraftStateOutput.ref }, exactInputRefKeys: ["script_ref"],
          } },
          next_step: `Submit the complete ${CUT_DRAFT_STATE_OUTPUT_ID} ref once as DraftEditing script_ref; do not Read or reconstruct the embedded Selection.`,
        } : {}),
        selectionApplicationPolicy: { attemptLimit: 1, source: "trusted_processor_script_artifact", onSafetyRejection: "stop_without_rewrite",
          existingDraftIdentity: ledger.mode === "draft" ? "preserve_original_main_track_ids" : "frozen_empty_draft" },
        ...(topic ? { cutMode: "topic_cut", topicStatus: topic.manuscript.status,
          missingTopics: topic.manuscript.missingTopics, topicIssues: topic.manuscript.issues,
          unavailableSourceCount: topic.manuscript.unavailable.length, outputDurationMs: topic.manuscript.durationMs } : {}),
        authorizedDeletionCount: result.appliedDeletionCount, actualDraftApplied: false,
        repetitionCoverage: result.repetitionCoverage,
        highRecallDuplicateCandidateCount: result.highRecallDataFiltering.length,
        semanticBoundaryNoopCount: result.semanticBoundaryFiltering.length,
        evidenceReferenceReordering: evidenceOrder.reordered } };
  }
  return { status: "ready", outputs: [output("page", result), ...(refreshedLedger ? [refreshedLedger] : [])], summary: { operation: args.operation, pageIndex: result.pageIndex,
    ledgerBinding: refreshedLedger ? { outputId: "source_ledger" } : { inputKey: "ledger" },
    pageCount: result.pageCount, flow: result.flow, stage: result.stage, analysisId: result.analysisId,
    evidenceHandoff: pageEvidenceHandoff(args.operation, values, result),
    evidenceReferenceReordering: evidenceOrder.reordered } };
}

function pageEvidenceHandoff(operation, values, result) {
  const chainCount = operation === "analyze" ? 0 : values.length;
  const key = index => `r${String(index).padStart(3, "0")}`;
  const stageResultKeys = Array.from({ length: result.pageCount }, (_, page) => key(chainCount + page));
  const requiredCarryRefKeys = ["ledger", "source_snapshot"];
  const stagePageInputRefKeys = [...requiredCarryRefKeys, ...Array.from({ length: values.length }, (_, index) => key(index))];
  const nextStageChainKeys = Array.from({ length: chainCount + result.pageCount }, (_, index) => key(index));
  return {
    stageInputRule: "reuse_frozen_chain_for_every_page_then_append_all_stage_results",
    requiredCarryRefKeys,
    stagePageInputRefKeys,
    chainCountBeforeStage: chainCount,
    currentPageResultKey: stageResultKeys[result.pageIndex],
    stageResultKeys,
    nextStageChainKeys,
    nextStageInputRefKeys: [...requiredCarryRefKeys, ...nextStageChainKeys],
  };
}

function authorizedDraftHandoff(snapshot, draftRef) {
  if (!draftRef || typeof draftRef !== "string") return false;
  const current = snapshot?.draft?.current_draft_ref;
  if (draftRef === current) return true;
  const declared = new Set([
    snapshot?.draft?.source_draft_ref,
    ...(Array.isArray(snapshot?.assets) ? snapshot.assets.filter(asset => asset?.kind === "draft").flatMap(asset => [
      asset?.ref, asset?.metadata?.draftRef, asset?.metadata?.lyraDraftRef, asset?.metadata?.originalRef,
    ]) : []),
  ].filter(value => typeof value === "string" && value));
  if (!declared.has(draftRef) || typeof current !== "string") return false;
  return new RegExp(`^${escapeRegExp(draftRef)}-revision-[a-f0-9]{12}$`, "iu").test(current);
}

function bindDraftTranscriptResources(xml, resourceMap, transcripts) {
  if (!Array.isArray(resourceMap)) throw new Error("draft_resource_map_missing");
  const videoRefs = [...new Set([...xml.matchAll(/<video\b[^>]*\bref\s*=\s*(["'])(.*?)\1/gu)].map(match => match[2]))];
  const unresolved = videoRefs.filter(ref => {
    const resource = resourceMap.find(item => item?.asset_id === ref || item?.ref === ref);
    return !resource?.metadata?.assetLibraryAssetId;
  });
  if (!unresolved.length || !transcripts.length) return resourceMap;
  if (transcripts.some(value => value?.schema !== "custom-agent.media-index.transcript.v1")) {
    throw new Error("draft_input_requires_full_transcripts");
  }
  const additions = new Map();
  for (const ref of unresolved) {
    const target = resourceMap.find(item => item?.asset_id === ref || item?.ref === ref);
    const candidates = transcripts.flatMap(transcript => resourceMap.filter(item =>
      item?.type === "video" && item?.metadata?.assetLibraryAssetId === transcript.assetId
      && compatibleMediaFacts(target, item, transcript)).map(item => ({ item, transcript })));
    if (candidates.length !== 1) throw new Error("draft_asset_mapping_missing_or_ambiguous");
    additions.set(ref, candidates[0].transcript.assetId);
  }
  return resourceMap.map(item => {
    const id = additions.get(item?.asset_id) ?? additions.get(item?.ref);
    return id ? { ...item, metadata: { ...(item.metadata ?? {}), assetLibraryAssetId: id } } : item;
  });
}

function compatibleMediaFacts(target, candidate, transcript) {
  if (!target || target.type !== "video") return false;
  const targetDuration = mediaDurationMs(target.metadata), candidateDuration = mediaDurationMs(candidate.metadata);
  if (![targetDuration, candidateDuration, transcript?.durationMs].every(Number.isFinite)
    || Math.abs(targetDuration - candidateDuration) > 1 || Math.abs(targetDuration - transcript.durationMs) > 1) return false;
  return ["width", "height"].every(key => target.metadata?.[key] === undefined || candidate.metadata?.[key] === undefined
    || Number(target.metadata[key]) === Number(candidate.metadata[key]));
}

function mediaDurationMs(metadata) {
  if (Number.isFinite(Number(metadata?.duration_ms))) return Number(metadata.duration_ms);
  if (Number.isFinite(Number(metadata?.duration_us))) return Number(metadata.duration_us) / 1000;
  return NaN;
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/gu, "\\$&");
}

function rawSelection(ledger, result) {
  if (ledger.targetDraftWasEmpty !== true) throw new Error("raw_selection_requires_frozen_empty_draft");
  const runs = result.retainedRunPages.flatMap(p => p.runs);
  if (!runs.length) throw new Error("raw_input_has_no_retained_content");
  const xml = runs.map((run, i) => {
    const asset = ledger.assets.find(a => a.assetId === run.assetId);
    if (!asset) throw new Error("raw_output_unknown_asset");
    return `<video id="clean_${i + 1}" ref="${escapeXml(asset.blueprintRef).replaceAll('"', "&quot;")}"><time material_start="${run.startMs}" duration="${run.durationMs}" speed="1"></time><transform fit="contain"></transform></video>`;
  });
  return { selection: `draft.select("draft").replaceChildrenXml(${selectionXmlLiteral(["<main>", ...xml, "</main><multi></multi>"])});\ndraft.apply();`, report: result.exclusionLedger };
}

function projectAssetInputOntoCurrentDraft(xml, resourceMap, snapshot, transcripts) {
  if (emptyDraftXml(xml)) return undefined;
  let ledger;
  try { ledger = draftInput(xml, resourceMap, snapshot); }
  catch { throw new Error("asset_input_existing_draft_is_not_safe_for_projection"); }
  const transcriptIds = transcripts.map(value => value.assetId);
  if (JSON.stringify(ledger.assetIds) !== JSON.stringify(transcriptIds)) {
    throw new Error("asset_input_does_not_match_current_draft_use_explicit_draft");
  }
  return { ...ledger, inputProjection: "assets_to_existing_draft" };
}

function emptyDraftXml(xml) {
  if (typeof xml !== "string") throw new Error("draft_xml_missing");
  if (!/^\s*<draft\b/u.test(xml) || !/<\/draft\s*>\s*$/u.test(xml)) throw new Error("draft_structure_unsupported");
  const main = /<main\b[^>]*>([\s\S]*?)<\/main\s*>/u.exec(xml);
  const multi = /<multi\b[^>]*>([\s\S]*?)<\/multi\s*>/u.exec(xml);
  const selfClosingMain = /<main\b[^>]*\/\s*>/u.test(xml);
  const selfClosingMulti = /<multi\b[^>]*\/\s*>/u.test(xml);
  if (!main && !selfClosingMain) throw new Error("draft_structure_unsupported");
  const remaining = xml.replace(main?.[0] ?? /<main\b[^>]*\/\s*>/u, "")
    .replace(multi?.[0] ?? (selfClosingMulti ? /<multi\b[^>]*\/\s*>/u : /$^/u), "")
    .replace(/^\s*<draft\b[^>]*>/u, "").replace(/<\/draft\s*>\s*$/u, "").trim();
  return !(main?.[1].trim()) && !(multi?.[1].trim()) && !remaining;
}
