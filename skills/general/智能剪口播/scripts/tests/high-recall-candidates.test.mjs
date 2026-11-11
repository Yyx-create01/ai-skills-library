import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { deduplicateHighRecallCandidates } from "../lib/high-recall-candidates.mjs";
import { analysisResult, deletionValidationResult, retainedReviewResult, finalizeResult } from "../lib/cleanup.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { testSemanticEvidence } from "./semantic-fixture.mjs";

const cut = (from, to = from, reason = "meaningless_hesitation") => ({ startUnitId: from, endUnitId: to, reasonCode: reason });

test("high recall folds only identical candidates, preserving first occurrence and raw input", () => {
  const a = cut("w1"), b = cut("w2");
  const source = [a, b, { reasonCode: a.reasonCode, endUnitId: a.endUnitId, startUnitId: a.startUnitId }, a];
  const before = JSON.stringify(source);
  const result = deduplicateHighRecallCandidates([], source);
  assert.deepEqual(result.deletions, [a, b]);
  assert.deepEqual(result.duplicates.map(d => [d.array, d.index, d.retainedIndex]), [
    ["spokenDeletions", 2, 0], ["spokenDeletions", 3, 0],
  ]);
  assert.equal(JSON.stringify(source), before);
});

test("nested hesitation, overlapping ranges and different reason codes remain independent", () => {
  const source = [cut("w1", "w5", "redundant_failed_take"), cut("w2"), cut("w1", "w5", "verbal_mistake"), cut("w4", "w6")];
  assert.deepEqual(deduplicateHighRecallCandidates([], source), { deletions: source, duplicates: [] });
});

test("pause deduplication records indexes from its own array and does not mix candidate kinds", () => {
  const pause = cut("p0a0g1", "p0a0g1", "removable_pause"), word = cut("p0a0w1");
  const result = deduplicateHighRecallCandidates([pause, pause], [word, word]);
  assert.deepEqual(result.deletions, [pause, word]);
  assert.deepEqual(result.duplicates.map(d => [d.array, d.index, d.retainedIndex]), [
    ["pauseDeletions", 1, 0], ["spokenDeletions", 1, 0],
  ]);
});

test("different instance/page IDs and reversed endpoints are not semantically corrected", () => {
  const source = [cut("p0a0w1", "p0a0w2"), cut("p1a0w1", "p1a0w2"), cut("p0a1w1", "p0a1w2"), cut("p0a0w2", "p0a0w1")];
  assert.deepEqual(deduplicateHighRecallCandidates([], source).deletions, source);
});

function fixture() {
  const rows = [["完整", "讲法"], ["完整", "讲法"], ["呃", "检查"]];
  const input = analysisResult([{ schema: "custom-agent.media-index.transcript.v1", assetId: "fixture", durationMs: 5000,
    segments: rows.map((row, i) => ({ text: row.join(""), startMs: i * 1000 + 100, endMs: i * 1000 + 600,
      words: row.map((text, j) => ({ text, startMs: i * 1000 + 100 + j * 250, endMs: i * 1000 + 350 + j * 250 })) })) }]);
  const [a, b] = input.assets[0].utterances[0][4].map(w => w[0]);
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", query: "剪口播", input,
    result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline",
      spokenDeletions: [cut(a, b, "redundant_failed_take")], pauseDeletions: [{ gapUnitId: input.assets[0].gaps[0][0] }] } };
}

function run(high) {
  const refs = [high], inputs = [], flows = ["repetition", "local"];
  refs.push(...testSemanticEvidence([high], { flows }).map(e => ({ ...e, query: high.query })));
  for (const flow of flows) for (const stage of ["initial", "final"]) {
    const prepare = stage === "initial" ? deletionValidationResult : retainedReviewResult;
    const input = prepare(refs, 0, { flow, flows });
    inputs.push(input);
    const contract = flowContract(flow, stage);
    refs.push({ schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, query: high.query, input,
      result: { schema: contract.outputSchema, flow, stage, reviewComplete: true,
        ...(stage === "final" ? { restorations: [] } : {}),
        ...(flow === "repetition" ? { unitCuts: [] } : {
          cuts: stage === "initial" ? [{ from: "w5", to: "w5", kind: "filler" }] : [], pauseCuts: [],
        }) } });
  }
  return { inputs, final: finalizeResult(refs) };
}

test("deduplication leaves both XML flows and final intervals identical, with a separate audit", () => {
  const high = fixture(), duplicate = structuredClone(high);
  duplicate.result.spokenDeletions.push({ ...duplicate.result.spokenDeletions[0] });
  duplicate.result.pauseDeletions.push({ ...duplicate.result.pauseDeletions[0] });
  const before = JSON.stringify(duplicate), baseline = run(high), actual = run(duplicate);
  assert.deepEqual(actual.inputs, baseline.inputs);
  assert.equal(actual.final.highRecallDataFiltering.length, 2);
  assert(actual.final.highRecallDataFiltering.every(x => x.reason === "duplicate_high_recall_candidate" && x.pageIndex === 0));
  const { highRecallDataFiltering: ignoredA, ...a } = actual.final;
  const { highRecallDataFiltering: ignoredB, ...b } = baseline.final;
  assert.deepEqual(a, b);
  assert.equal(JSON.stringify(duplicate), before);
  assert.equal(actual.final.appliedDeletionCount, 1);
});

test("missing fields and invalid categories remain errors; exact dedup is not a repair bypass", () => {
  const missing = fixture(); delete missing.result.spokenDeletions[0].reasonCode;
  assert.throws(() => deletionValidationResult([missing], 0, { flow: "local", flows: ["local"] }), /invalid deletion/);
  const wrong = fixture(); wrong.result.spokenDeletions[0].reasonCode = "removable_pause";
  assert.throws(() => deletionValidationResult([wrong], 0, { flow: "local", flows: ["local"] }), /cannot use/);
});

test("schema permits idempotent enumeration but retains required fields and bounded arrays", () => {
  const schema = JSON.parse(readFileSync(new URL("../../model/review-deletions.schema.json", import.meta.url)));
  for (const key of ["spokenDeletions", "pauseDeletions"]) {
    assert.notEqual(schema.properties[key].uniqueItems, true);
    assert.equal(schema.properties[key].maxItems, 2048);
    assert.equal(schema.properties[key].items.additionalProperties, false);
    assert(schema.required.includes(key));
  }
});
