import assert from "node:assert/strict";
import test from "node:test";
import { analysisResult } from "../lib/cleanup.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { semanticEvidence } from "./semantic-fixture.mjs";
import { recoveryIds } from "./recovery-fixture.mjs";

function fixture(native = true) {
  const nativeSentence = { id: "original-0", index: 0, text: "失败起句失败尾句", startMs: 100, endMs: 1600, wordCount: 2 };
  const transcript = { schema: "custom-agent.media-index.transcript.v1", assetId: "asset", durationMs: 3000,
    segments: [
      { text: "失败起句", startMs: 100, endMs: 600, words: [{ text: "失败起句", startMs: 100, endMs: 600 }], nativeSentence },
      { text: "失败尾句", startMs: 1100, endMs: 1600, words: [{ text: "失败尾句", startMs: 1100, endMs: 1600 }], nativeSentence },
      { text: "完整讲法", startMs: 2100, endMs: 2600, words: [{ text: "完整讲法", startMs: 2100, endMs: 2600 }],
        nativeSentence: { id: "original-1", index: 1, text: "完整讲法", startMs: 2100, endMs: 2600, wordCount: 1 } },
    ] };
  if (!native) for (const segment of transcript.segments) delete segment.nativeSentence;
  const store = new Map([["snapshot", { asset_id: "asset" }], ["draftXml", "<draft><main/><multi/></draft>"],
    ["map", [{ asset_id: "blueprint", metadata: { assetLibraryAssetId: "asset", duration_us: 3000000 } }]]]);
  const baseline = { current_draft_ref: "draft", input_hash: "frozen", resource_map_ref: "map", xml_ref: "draftXml", source_snapshot_ref: "artifact://fixture/snapshot" };
  let serial = 0, ledgerRef;
  const put = value => { const ref = "artifact://fixture/" + (++serial); store.set(ref, value); return ref; };
  async function call(operation, values, extra = {}) {
    const input_refs = { ...(ledgerRef ? { ledger: ledgerRef, source_snapshot: "snapshot" } : {}) };
    values.forEach((value, index) => { input_refs["r" + String(index).padStart(3, "0")] = put(value); });
    const output = await runCleanupProcessor({ arguments: { operation, ...extra }, execution: { input_refs },
      readSnapshot: () => ({ draft: baseline }), readJsonRef: ref => store.get(ref), readTextRef: ref => store.get(ref),
      writeJson: (_, value) => put(value), writeText: (_, value) => put(value) });
    const ledger = output.outputs.find(item => item.output_id === "source_ledger");
    if (ledger) ledgerRef = ledger.ref;
    return { output, values: Object.fromEntries(output.outputs.map(item => [item.output_id, store.get(item.ref)])) };
  }
  return { transcript, call };
}

for (const [native, recover] of [[true, false], [false, false], [true, true]]) test(`private ledger round-trips all four stages without changing high recall (native=${native}, recover=${recover})`, async () => {
  const { transcript, call } = fixture(native);
  const prepared = await call("prepare_source", [transcript], { input_type: "assets" });
  const analyzed = await call("analyze", [transcript], { page: 0 });
  assert.deepEqual(prepared.output.summary.ledgerBinding, { outputId: "source_ledger" });
  assert.deepEqual(analyzed.output.summary.ledgerBinding, { inputKey: "ledger" });
  assert.deepEqual(analyzed.output.summary.evidenceHandoff.requiredCarryRefKeys, ["ledger", "source_snapshot"]);
  assert.deepEqual(analyzed.output.summary.evidenceHandoff.stagePageInputRefKeys, ["ledger", "source_snapshot", "r000"]);
  assert.deepEqual(analyzed.output.summary.evidenceHandoff.nextStageInputRefKeys, ["ledger", "source_snapshot", "r000"]);
  assert(!analyzed.output.outputs.some(item => item.output_id === "source_ledger"));
  assert.equal(prepared.values.source_ledger.nativeSentenceRows.length, 3);
  assert(!JSON.stringify(analyzed.values.page).includes("nativeSentence"));
  assert.deepEqual(analyzed.values.page, analysisResult([transcript]));
  const refs = [{ schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", input: analyzed.values.page,
    result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline", spokenDeletions: [], pauseDeletions: [] } }];
  const organized = await call("prepare_semantic_units", refs, { flows: ["repetition", "local"], page: 0 });
  assert.equal(organized.values.page.sourceXml.includes("<asr_sentence"), native);
  refs.push(semanticEvidence(organized.values.page, [{ from: "w1", to: "w2" }, { from: "w3", to: "w3" }]));
  for (const flow of ["repetition", "local"]) for (const stage of ["initial", "final"]) {
    const { values } = await call(stage === "initial" ? "prepare_deletion_validation" : "prepare_retained_review", refs,
      { flow, flows: ["repetition", "local"], page: 0 });
    const input = values.page, { analysisId, baseSnapshotId, snapshotId, pageIndex, pageCount } = input;
    if (flow === "repetition") {
      assert(!/<word\b|<short_fragment\b/.test(input.sourceXml ?? input.retainedXml));
      if (stage === "final") assert(!/<word\b|<short_fragment\b/.test(input.recoveryXml));
      assert.deepEqual(input.editableUnits, ["u1", "u2"]);
    } else {
      assert.equal((input.sourceXml ?? input.retainedXml).includes('<word id="w1"/>'), recover);
      if (recover) assert(!(input.sourceXml ?? input.retainedXml).includes('<word id="w3"/>'));
    }
    const contract = flowContract(flow, stage);
    refs.push({ schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, input, result: {
      schema: contract.outputSchema, flow, stage, reviewComplete: true,
      ...(stage === "final" ? { restorations: flow === "repetition" && recover
        ? [{ id: recoveryIds(input)[0], reason: "missing_information" }] : [] } : {}),
      ...(flow === "repetition" ? { unitCuts: stage === "initial" ? [{ from: "u1", to: "u1", kind: "retake" }]
        : recover ? [{ from: "u2", to: "u2", kind: "repeat" }] : [] }
        : { cuts: [], pauseCuts: [] }),
    } });
  }
  const { output, values } = await call("finalize", refs);
  assert.equal(output.summary.repetitionCoverage.status, "available");
  assert.equal(output.summary.repetitionCoverage.nativeBoundaryEvidenceMissing, native ? 0 : 3);
  assert.deepEqual(values.deletion_report.repetitionCoverage, values.final_plan.repetitionCoverage);
  assert.deepEqual(values.deletion_report.plannedActions, values.final_plan.decisions);
  assert.deepEqual(values.deletion_report.restorations, values.final_plan.finalReviewRestorations);
  assert.deepEqual(values.deletion_report.automaticCleanup, values.final_plan.automaticCleanup);
  assert.deepEqual(values.deletion_report.semanticBoundaryFiltering, values.final_plan.semanticBoundaryFiltering);
  assert.deepEqual(values.final_plan.semanticBoundaryFiltering, []);
  assert.equal(output.summary.semanticBoundaryNoopCount, 0);
  assert.equal(values.deletion_report.restorations.length, recover ? 1 : 0);
  assert(values.deletion_report.plannedActions.filter(action => !action.automaticRule)
    .every(action => action.originStage === (recover ? "final" : "initial")));
  assert.equal(values.final_plan.appliedDeletionCount, 1);
  const selection = values.cut_draft_state.selectionExpression;
  const selectionRuns = [...selection.matchAll(/material_start="(\d+)" duration="(\d+)"/g)]
    .map(([, start, duration]) => ({ startMs: Number(start), durationMs: Number(duration) }));
  assert.deepEqual(selectionRuns, values.final_plan.retainedRunPages.flatMap(page => page.runs)
    .map(({ startMs, durationMs }) => ({ startMs, durationMs })));
  assert.equal((selection.match(/draft.apply\(\)/g) ?? []).length, 1);
});

test("analyze does not rotate raw ledgers and rejects changed transcript facts before writing a page", async () => {
  const { transcript, call } = fixture();
  const source = await call("prepare_source", [transcript], { input_type: "assets" });
  const first = await call("analyze", [transcript], { page: 0 });
  const second = await call("analyze", [transcript], { page: 0 });
  assert.deepEqual(second.values.page, first.values.page);
  assert.deepEqual(second.output.summary.ledgerBinding, { inputKey: "ledger" });
  assert(!JSON.stringify(second.output.summary).includes("output://"));
  assert.equal(typeof source.values.source_ledger.transcriptFingerprint, "string");
  const changed = structuredClone(transcript);
  changed.segments[0].words[0].text = "不同正文";
  await assert.rejects(() => call("analyze", [changed], { page: 0 }), /source_transcript_evidence_changed/);
});
