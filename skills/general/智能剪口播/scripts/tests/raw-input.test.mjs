import test from "node:test";
import assert from "node:assert/strict";
import { rawAsset, rawTranscripts } from "../lib/raw-input.mjs";
import { analysisResult, deletionValidationResult, retainedReviewResult, finalizeResult, nativeSentenceRows } from "../lib/cleanup.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { draftSelection } from "../lib/draft-input.mjs";
import { processorFixture } from "./processor-fixture.mjs";

function fixture() {
  const transcript = { schema: "custom-agent.media-index.transcript.v1", assetId: "asset",
    durationMs: 2029, segments: [{ text: "完整正文", startMs: 100, endMs: 1900,
      words: [{ text: "完整", startMs: 100, endMs: 900 }, { text: "正文", startMs: 1000, endMs: 1900 }] }] };
  const resources = [{ asset_id: "video1", metadata: { assetLibraryAssetId: "asset", duration_us: 2000000 } }];
  return { transcript, resources };
}
test("raw source window uses executable resource duration without changing source words", () => {
  const { transcript, resources } = fixture(), original = structuredClone(transcript);
  const asset = rawAsset(transcript, resources);
  const [scoped] = rawTranscripts({ assetIds: ["asset"], assets: [asset] }, [transcript]);
  assert.deepEqual(scoped.sourceWindow, { startMs: 0, endMs: 2000 });
  assert.deepEqual(scoped.segments, original.segments);
  assert.deepEqual(transcript, original);
  const page = analysisResult([scoped], 0);
  assert.deepEqual(page.assets[0].ranges, [{ startMs: 0, endMs: 2000 }]);
});
test("project path transcripts bind through the frozen project artifact identity", () => {
  const { transcript, resources } = fixture();
  transcript.assetId = "artifact://source_video1";
  delete resources[0].metadata.assetLibraryAssetId;
  resources[0].metadata.projectArtifactRef = transcript.assetId;
  const asset = rawAsset(transcript, resources);
  assert.equal(asset.assetId, transcript.assetId);
  assert.equal(asset.blueprintRef, "video1");
});
test("partial boundary speech remains verbatim and read-only, fully unavailable speech fails", () => {
  const { transcript, resources } = fixture();
  transcript.segments[0].words.at(-1).endMs = 2010;
  const asset = rawAsset(transcript, resources);
  const [scoped] = rawTranscripts({ assetIds: ["asset"], assets: [asset] }, [transcript]);
  assert.equal(asset.readonlyBoundaryUnitCount, 1);
  assert.deepEqual(scoped.segments.at(-1), { text: "正文", startMs: 1000, endMs: 2000, words: [] });
  assert.equal(scoped.segments.map(s => s.text).join(""), transcript.segments[0].text);
  transcript.segments[0].words.at(-1).startMs = 2001;
  assert.throws(() => rawAsset(transcript, resources), /speech_outside/);
  delete resources[0].metadata.duration_us;
  assert.throws(() => rawAsset(transcript, resources), /duration_missing/);
});
test("shorter transcript coverage is not expanded and stale raw ledgers cannot run", () => {
  const { transcript, resources } = fixture(); resources[0].metadata.duration_us = 3000000;
  const asset = rawAsset(transcript, resources);
  assert.equal(asset.sourceWindow.endMs, 2029);
  assert.throws(() => rawTranscripts({ assetIds: ["asset"], assets: [{}] }, [transcript]), /window_missing/);
  assert.throws(() => rawTranscripts({ assetIds: ["other"], assets: [asset] }, [transcript]), /order_changed/);
});

for (const durationUs of [2000000, 2000500, 3000000]) test(`empty reviews preserve frozen resource/transcript end through final Selection (${durationUs}us)`, async () => {
  const { transcript, resources } = fixture();
  resources[0].metadata.duration_us = durationUs;
  const asset = rawAsset(transcript, resources), expectedEnd = Math.min(durationUs / 1000, transcript.durationMs);
  const ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "assets", assets: [asset], assetIds: ["asset"],
    baseline: { input_hash: "fixture", source_snapshot_ref: "artifact://fixture/snapshot" }, targetDraftWasEmpty: true };
  const analysis = analysisResult(rawTranscripts(ledger, [transcript]));
  ledger.nativeSentenceRows = nativeSentenceRows(rawTranscripts(ledger, [transcript]));
  const refs = [{ schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", input: analysis,
    result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline", spokenDeletions: [], pauseDeletions: [] } }];
  for (const [stage, prepare] of [["initial", deletionValidationResult], ["final", retainedReviewResult]]) {
    const input = prepare(refs, 0, { flow: "local", flows: ["local"] }), contract = flowContract("local", stage);
    refs.push({ schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, input,
      result: { schema: contract.outputSchema, flow: "local", stage, reviewComplete: true, cuts: [], pauseCuts: [],
        ...(stage === "final" ? { restorations: [] } : {}) } });
  }
  const preview = finalizeResult(refs);
  assert.equal(preview.outputDurationMs, expectedEnd);
  assert.deepEqual(preview.exclusionLedger, []);
  assert.deepEqual(preview.automaticCleanup, []);
  const { runtime, store } = processorFixture(refs, { operation: "finalize" }, ledger);
  const output = await runCleanupProcessor(runtime);
  const final = store.get(output.outputs.find(item => item.output_id === "final_plan").ref);
  const state = store.get(output.outputs.find(item => item.output_id === "cut_draft_state").ref), selection = state.selectionExpression;
  assert.deepEqual(final, preview);
  assert.deepEqual(final.semanticBoundaryFiltering, [], "local-only output has no semantic no-ops");
  assert.equal(output.summary.semanticBoundaryNoopCount, 0);
  assert(selection.includes(`material_start="0" duration="${expectedEnd}"`));
  assert.equal((selection.match(/draft.apply\(\)/g) ?? []).length, 1);
  assert.equal(state.currentDraftRef, null);
});

test("asset input on its existing main-track draft preserves the original clip identity", async () => {
  const { transcript, resources } = fixture();
  const baseline = { input_hash: "fixture", current_draft_ref: "draft://fixture", source_snapshot_ref: "artifact://snapshot",
    xml_ref: "input://draft", resource_map_ref: "input://resources" };
  const p = processorFixture([transcript], { operation: "prepare_source", input_type: "assets", cut_mode: "clean_cut" });
  p.store.set("input://draft", '<draft><main><video id="v1" ref="video1"><time material_start="0" duration="2000" speed="1"/></video></main><multi/></draft>');
  p.store.set("input://resources", resources);
  p.runtime.readSnapshot = () => ({ draft: baseline });
  const output = await runCleanupProcessor(p.runtime);
  const ledger = p.store.get(output.outputs.find(item => item.output_id === "source_ledger").ref);
  assert.equal(ledger.mode, "draft");
  assert.equal(ledger.inputProjection, "assets_to_existing_draft");
  assert.equal(ledger.clips[0].id, "v1");
  assert.deepEqual(ledger.assetIds, ["asset"]);
  assert.equal(typeof ledger.transcriptFingerprint, "string");
  const prepared = draftSelection(ledger, { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 200, endMs: 400 }] });
  assert(!prepared.selection.includes('select("draft").replaceChildrenXml'));
  assert(prepared.selection.includes('select("[id=\\"v1\\"]").replaceWithXml'));
  assert(prepared.selection.includes('<video id="v1"'));
  assert(!prepared.selection.includes('.remove();'));
  assert.deepEqual(output.summary, { assetIds: ["asset"], ledgerBinding: { outputId: "source_ledger" },
    effectiveInputType: "draft", inputProjection: "assets_to_existing_draft", longSilencePolicy: "auto_remove_over_2000",
    source_snapshot_ref: "artifact://snapshot", no_effect: false });
});

test("prepare_source freezes the Clean Cut long-silence policy and validates explicit overrides", async () => {
  const { transcript, resources } = fixture();
  const baseline = { input_hash: "fixture", current_draft_ref: "draft://fixture", source_snapshot_ref: "artifact://snapshot",
    xml_ref: "input://draft", resource_map_ref: "input://resources" };
  const prepare = async long_silence_policy => {
    const p = processorFixture([transcript], { operation: "prepare_source", input_type: "assets",
      ...(long_silence_policy ? { long_silence_policy } : {}) });
    p.store.set("input://draft", "<draft><main/><multi/></draft>"); p.store.set("input://resources", resources);
    p.runtime.readSnapshot = () => ({ draft: baseline });
    const output = await runCleanupProcessor(p.runtime);
    return { output, ledger: p.store.get(output.outputs.find(item => item.output_id === "source_ledger").ref) };
  };
  const automatic = await prepare();
  assert.equal(automatic.ledger.longSilencePolicy, "auto_remove_over_2000");
  assert.equal(automatic.output.summary.longSilencePolicy, "auto_remove_over_2000");
  const controlled = await prepare("query_controlled");
  assert.equal(controlled.ledger.longSilencePolicy, "query_controlled");
  await assert.rejects(() => prepare("remove_everything"), /long_silence_policy_invalid/);
});

test("asset input cannot replace an unrelated or unsupported non-empty draft", async () => {
  const { transcript, resources } = fixture();
  const baseline = { input_hash: "fixture", current_draft_ref: "draft://fixture", source_snapshot_ref: "artifact://snapshot",
    xml_ref: "input://draft", resource_map_ref: "input://resources" };
  const p = processorFixture([transcript], { operation: "prepare_source", input_type: "assets", cut_mode: "clean_cut" });
  p.store.set("input://resources", resources);
  p.runtime.readSnapshot = () => ({ draft: baseline });
  p.store.set("input://draft", '<draft><main><image id="photo" ref="picture"><time duration="1000"/></image></main><multi/></draft>');
  await assert.rejects(() => runCleanupProcessor(p.runtime), /does_not_match_current_draft/);
  p.store.set("input://draft", '<draft><main><video id="v1" ref="video1"><time material_start="0" duration="2000" speed="1"/></video><transition/></main><multi/></draft>');
  await assert.rejects(() => runCleanupProcessor(p.runtime), /not_safe_for_projection/);
});
