import { analysisResult, deletionValidationResult, retainedReviewResult } from "../lib/cleanup.mjs";
import { draftInput, draftSelection } from "../lib/draft-input.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { selectionReadMetadata } from "../lib/selection-read-windows.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { processorFixture } from "./processor-fixture.mjs";

const blueprintRef = '原素材_😀_&amp;_&quot;_${notExecuted}_`_\\';

function evidence(input, cuts = []) {
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: flowContract(input.flow, input.stage).helperId, input,
    result: { schema: flowContract(input.flow, input.stage).outputSchema, flow: input.flow, stage: input.stage,
      reviewComplete: true, cuts, pauseCuts: [],
      ...(input.stage === "final" ? { restorations: [] } : {}) } };
}

export async function rawSelectionFixture(count = 173) {
  const segments = Array.from({ length: count }, (_, index) => {
    const startMs = index * 3000;
    return { startMs, endMs: startMs + 2000, text: `正文${index}呃`, words: [
      { text: `正文${index}`, startMs, endMs: startMs + 1000 },
      { text: "呃", startMs: startMs + 1000, endMs: startMs + 2000 },
    ] };
  });
  const transcript = { schema: "custom-agent.media-index.transcript.v1", assetId: "fixture", durationMs: count * 3000, segments };
  const firstHighInput = analysisResult([transcript]);
  const refs = Array.from({ length: firstHighInput.pageCount }, (_, page) => {
    const input = page === 0 ? firstHighInput : analysisResult([transcript], page);
    return { schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", input,
      result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline", pauseDeletions: [], spokenDeletions: [] } };
  });
  const options = { flow: "local", flows: ["local"] }, initial = [];
  for (let page = 0, countPages = 1; page < countPages; page += 1) {
    const input = deletionValidationResult(refs, page, options);
    countPages = input.pageCount;
    const [first, last] = input.editableWords.map(id => Number(id.slice(1)));
    const cuts = Array.from({ length: count - 1 }, (_, index) => (index + 1) * 2)
      .filter(id => id >= first && id <= last).map(id => ({ from: `w${id}`, to: `w${id}`, kind: "filler" }));
    initial.push(evidence(input, cuts));
  }
  refs.push(...initial);
  const terminal = [];
  for (let page = 0, countPages = 1; page < countPages; page += 1) {
    const input = retainedReviewResult(refs, page, options);
    countPages = input.pageCount;
    terminal.push(evidence(input));
  }
  refs.push(...terminal);
  const ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "assets", nativeSentenceRows: [],
    baseline: { input_hash: "fixture", current_draft_ref: "draft", source_snapshot_ref: "artifact://fixture/snapshot" },
    assets: [{ assetId: "fixture", blueprintRef }], targetDraftWasEmpty: true };
  const { runtime, store } = processorFixture(refs, { operation: "finalize" }, ledger);
  const output = await runCleanupProcessor(runtime);
  const state = store.get(output.outputs.find(item => item.output_id === "cut_draft_state").ref);
  return { selection: state.selectionExpression, summary: { ...output.summary, ...selectionReadMetadata(state.selectionExpression) },
    plan: store.get(output.outputs.find(item => item.output_id === "final_plan").ref) };
}

export function draftSelectionFixture(count = 173, formatClip = xml => xml) {
  const extra = '<transform fit="contain" title="原样😀 &amp; &quot; ${notExecuted} ` \\path"></transform>';
  const clip = (id, duration, speed = 1) => formatClip(`<video id="${id}" ref="asset"><time material_start="0" duration="${duration}" speed="${speed}"/>${extra}</video>`);
  const xml = `<draft><main>${clip("long", count * 3000 / 2, 2)}${clip("remove", 1000)}${clip("untouched", 1000)}<image id="photo" ref="picture"><time duration="1000"/></image></main><multi/></draft>`;
  const ledger = draftInput(xml, [{ asset_id: "asset", metadata: { assetLibraryAssetId: "fixture" } }],
    { input_hash: "fixture", current_draft_ref: "draft", source_snapshot_ref: "artifact://fixture/snapshot" });
  const cuts = Array.from({ length: count - 1 }, (_, index) => ({
    assetId: ledger.clips[0].instanceId, startMs: index * 3000 + 1000, endMs: index * 3000 + 2000,
  }));
  cuts.push({ assetId: ledger.clips[1].instanceId, startMs: 0, endMs: 1000 });
  const prepared = draftSelection(ledger, { exclusionLedger: cuts });
  return { ...prepared, summary: selectionReadMetadata(prepared.selection), ledger, extra, count };
}
