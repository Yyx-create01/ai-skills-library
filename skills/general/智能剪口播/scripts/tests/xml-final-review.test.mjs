import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import Ajv from "ajv";
import { createXmlSource, renderSourceXml, retainedPauses, subtractIntervals } from "./semantic-fixture.mjs";
import { buildXmlPages, fitsXmlPage } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { createRecoveryBlocks } from "../lib/xml-final-review.mjs";
import { flowContract, isXmlPlan } from "../lib/xml-flow-contract.mjs";
import { estimateEvidenceTokens } from "../lib/deletion-review-budget.mjs";
import { restoreAll, recoveryIds } from "./recovery-fixture.mjs";

const cut = (from, to = from, kind = "misspeak") => ({ from, to, kind });
const ranges = entries => entries.map(({ assetId, startMs, endMs }) => [assetId, startMs, endMs]);
function evidence(input, additions = {}, restorations = []) {
  const contract = flowContract(input.flow, input.stage);
  const { flow, stage, analysisId, baseSnapshotId, snapshotId, pageIndex, pageCount } = input;
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, input,
    result: { schema: contract.outputSchema, flow, stage, reviewComplete: true,
      ...(flow === "repetition" ? { unitCuts: [] } : { cuts: [], pauseCuts: [] }), ...additions,
      ...(stage === "final" ? { restorations } : {}) } };
}
function fixture(flow = "local", count = 4) {
  const asset = { assetId: "asset", ranges: [{ startMs: 0, endMs: count * 1000 }], utterances: Array.from({ length: count }, (_, i) => ({
    nativeSentence: { id: "native" + i, index: i, text: "我完成", wordCount: 2 }, text: "我完成", startMs: i * 1000 + 300, endMs: i * 1000 + 600,
    words: [{ unitId: "a" + i, text: "我", startMs: i * 1000 + 300, endMs: i * 1000 + 450 },
      { unitId: "b" + i, text: "完成", startMs: i * 1000 + 450, endMs: i * 1000 + 600 }],
  })) };
  const analysis = { analysisId: "gap_review_fixture", assets: [asset] }, source = createXmlSource(analysis);
  const basis = { flow, flows: [flow], exclusions: [], snapshotId: source.snapshotId };
  const pages = buildXmlPages(source, { basis });
  const initial = additions => {
    const evidences = [evidence(pages[0].input, additions)];
    return { evidences, compiled: compileXmlPlans(source, pages, evidences) };
  };
  return { analysis, source, basis, pages, initial };
}
const finish = (source, pages, recover = false) => compileXmlPlans(source, pages,
  pages.map(page => evidence(page.input, {}, recover ? restoreAll(page.input) : [])));

test("empty final delta inherits all initial cuts without a checklist or reauthorization", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1")], pauseCuts: ["p2"] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial }), input = pages[0].input;
  for (const field of ["sourceXml", "reviewItems", "initialPlan", "decisions"]) assert(!Object.hasOwn(input, field));
  assert.deepEqual(recoveryIds(input), ["d1", "d2"]);
  assert(!input.retainedXml.includes('<word id="w1"/>'));
  assert(Object.keys(input).indexOf("retainedXml") < Object.keys(input).indexOf("recoveryXml"));
  const out = finish(f.source, pages);
  assert.deepEqual(ranges(out.exclusions), ranges(initial.compiled.exclusions));
  assert.deepEqual(out.finalReviewRestorations, []);
  assert(out.entries.filter(e => !e.automaticRule).every(e => e.originStage === "initial" && e.initialDeletionBlock && e.initialPageIndex === 0));
  assert.equal(out.actionCount, 2);
  assert.equal(renderSourceXml(f.source, pages[0], { exclusions: out.exclusions, pauses: retainedPauses(f.source, out.exclusions),
    preview: true, shortFragments: pages[0].shortFragments }), input.retainedXml);
});

test("exceptional recovery and a new cut change only the named initial block", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1"), cut("w3")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial });
  const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, { cuts: [cut("w5")] }, [{ id: "d2", reason: "broken_sentence" }])]);
  assert.deepEqual(ranges(out.exclusions), [["asset", 0, 450], ["asset", 2300, 2450]]);
  assert.deepEqual(out.finalReviewRestorations.map(r => [r.id, r.reason]), [["d2", "broken_sentence"]]);
  assert.equal(out.entries.find(e => e.cut?.from === "w5").originStage, "final");
  assert.equal(out.actionCount, 2);
});

test("restore a wide retake then recut a smaller complete unit", () => {
  const f = fixture("repetition"), initial = f.initial({ unitCuts: [cut("u1", "u2", "retake")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial });
  const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, { unitCuts: [cut("u1", "u1", "retake")] }, restoreAll(pages[0].input))]);
  assert.deepEqual(ranges(out.exclusions), [["asset", 0, 600]]);
  assert.deepEqual(finish(f.source, pages, true).exclusions, []);
});

for (const [name, change, error] of [
  ["missing restorations", r => delete r.restorations, /fields/],
  ["not an array", r => r.restorations = null, /restorations array/],
  ["duplicate recovery", r => r.restorations = [{ id: "d1", reason: "broken_sentence" }, { id: "d1", reason: "broken_sentence" }], /duplicate/],
  ["unknown recovery", r => r.restorations = [{ id: "d99", reason: "broken_sentence" }], /unknown/],
  ["missing reason", r => r.restorations = [{ id: "d1" }], /fields/],
  ["taste is not an exception type", r => r.restorations = [{ id: "d1", reason: "sounds_better" }], /fields/],
  ["old decision object", r => r.restorations = [{ id: "d1", action: "restore" }], /fields/],
  ["old checklist field", r => r.decisions = [], /fields/],
  ["extra recovery field", r => r.restorations = [{ id: "d1", reason: "broken_sentence", text: "guess" }], /fields/],
  ["old local final schema", r => r.schema = "studio.edit.speaker-cut.xml-final-plan.v3", /schema/],
  ["incomplete review", r => r.reviewComplete = false, /completion/],
]) test(name + " fails without default restoration or partial publication", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1"), cut("w3")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial }), e = evidence(pages[0].input);
  change(e.result); assert.throws(() => compileXmlPlans(f.source, pages, [e]), error);
});

test("both final schemas accept empty deltas and reject old protocols", () => {
  for (const flow of ["local", "repetition"]) {
    const f = fixture(flow), pages = buildXmlPages(f.source, { basis: f.basis, initial: f.initial({}) });
    const contract = flowContract(flow, "final"), e = evidence(pages[0].input);
    const schema = JSON.parse(readFileSync(new URL("../../model/" + contract.modelName + ".schema.json", import.meta.url)));
    const validate = new Ajv({ strict: false }).compile(schema);
    assert(validate(e.result));
    assert(!validate({ ...e.result, decisions: [] }));
    const old = { ...e.result, schema: flow === "local" ? "studio.edit.speaker-cut.xml-final-plan.v3" : "studio.edit.speaker-cut.repetition-final-plan.v5" };
    assert(!isXmlPlan(old)); assert(!validate(old));
    assert.throws(() => compileXmlPlans(f.source, pages, [{ ...e, result: old }]), /schema/);
    assert(isXmlPlan(e.result));
  }
});

test("empty initial still allows independent final detection", () => {
  const f = fixture(), pages = buildXmlPages(f.source, { basis: f.basis, initial: f.initial({}) });
  assert.deepEqual(recoveryIds(pages[0].input), []);
  const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, { cuts: [cut("w1")] })]);
  assert.deepEqual(ranges(out.exclusions), [["asset", 0, 450]]);
});

test("initial overlap and adjacency retain stable recovery blocks without bridging gaps", () => {
  const f = fixture(), cuts = [cut("w1"), cut("w1", "w2"), cut("w2"), cut("w5")];
  const a = createRecoveryBlocks(f.source, f.initial({ cuts }).compiled);
  const b = createRecoveryBlocks(f.source, f.initial({ cuts: [...cuts].reverse() }).compiled);
  assert.deepEqual(a.map(item => [item.id, ranges(item.parts)]), b.map(item => [item.id, ranges(item.parts)]));
  assert.deepEqual(a.map(item => ranges(item.parts)), [[["asset", 300, 600]], [["asset", 2300, 2450]]]);
});

test("recovery never restores a prior-flow hole in a cross-splice action", () => {
  const f = fixture(); f.basis.exclusions = [{ assetId: "asset", startMs: 1300, endMs: 1600 }];
  const pages = buildXmlPages(f.source, { basis: f.basis }), evidences = [evidence(pages[0].input, { cuts: [cut("w2", "w5")] })];
  const initial = { evidences, compiled: compileXmlPlans(f.source, pages, evidences) };
  const finals = buildXmlPages(f.source, { basis: f.basis, initial });
  assert.deepEqual(recoveryIds(finals[0].input), ["d1"]);
  assert.deepEqual(ranges(finish(f.source, finals).exclusions), [["asset", 450, 1300], ["asset", 1600, 2450]]);
  assert.deepEqual(finish(f.source, finals, true).exclusions, []);
  assert(!finals[0].input.recoveryXml.includes('<word id="w3"/>'));
});

test("repeating an initial deletion is not counted as a new final deletion", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial });
  const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, { cuts: [cut("w1")] })]);
  assert.deepEqual(ranges(out.exclusions), ranges(initial.compiled.exclusions));
  assert.equal(out.actionCount, 1); assert.equal(out.dataFiltering[0].addedDeletionMs, 0);
});

test("additional range across an initial cut compiles only surviving slices", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w3")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial });
  const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, { cuts: [cut("w2", "w5")] })]);
  assert.deepEqual(ranges(out.entries.filter(e => e.originStage === "final")), [["asset", 450, 1300], ["asset", 1450, 2450]]);
  assert.deepEqual(ranges(out.exclusions), [["asset", 450, 2450]]);
});

test("recovery block IDs have unique page ownership and readonly context has no executable IDs", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1", "w4"), cut("w7")] });
  const whole = buildXmlPages(f.source, { basis: f.basis, initial });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial, fits: p => p.last - p.first < 3 });
  assert.deepEqual(pages.flatMap(page => recoveryIds(page.input)), recoveryIds(whole[0].input));
  assert.deepEqual(ranges(finish(f.source, pages).exclusions), ranges(finish(f.source, whole).exclusions));
  for (const page of pages) for (const context of page.input.recoveryXml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)) {
    assert(!/<deletion\b|\bdeleted_ms=|<(?:sentence|word|pause)\b[^>]*\bid=/.test(context[1]));
  }
  const es = pages.map(page => evidence(page.input)); es[0].result.restorations = [{ id: "d2", reason: "broken_sentence" }];
  assert.throws(() => compileXmlPlans(f.source, pages, es), /foreign/);
  assert.throws(() => compileXmlPlans(f.source, pages, es.slice(1)), /every ordered/);
  assert.throws(() => buildXmlPages(f.source, { basis: f.basis, initial, fits: p => p.first === p.last }), /dependency group/);
});

test("composite pause recovery spans exact ordered instance slices and respects speed", () => {
  const f = fixture("local", 1), second = structuredClone(f.analysis.assets[0]);
  f.analysis.assets[0].assetId = "z"; f.analysis.assets[0].playback = { order: 0, speed: 1 };
  second.assetId = "a"; second.playback = { order: 1, speed: 2, joined: true };
  second.utterances[0].words.forEach(word => word.unitId += "second"); f.analysis.assets.push(second);
  const source = createXmlSource(f.analysis), basis = { ...f.basis, snapshotId: source.snapshotId }, pages = buildXmlPages(source, { basis });
  const pause = pages[0].pauses.find(p => new Set(p.parts.map(part => part.assetId)).size === 2);
  const evidences = [evidence(pages[0].input, { pauseCuts: [pause.id] })], initial = { evidences, compiled: compileXmlPlans(source, pages, evidences) };
  const finals = buildXmlPages(source, { basis, initial });
  assert.deepEqual(finals[0].recoveryBlocks[0].parts.map(p => p.assetId), ["z", "a"]);
  assert(finals[0].input.recoveryXml.includes('duration_ms="550"'));
  assert.deepEqual(ranges(finish(source, finals).exclusions), ranges(initial.compiled.exclusions));
  assert.deepEqual(finish(source, finals, true).exclusions, []);
  assert.throws(() => buildXmlPages(source, { basis, initial, fits: p => p.first === p.last }), /dependency group/);
});

test("every restoration subset preserves exactly the other initial blocks", () => {
  const f = fixture(), initial = f.initial({ cuts: [cut("w1"), cut("w3"), cut("w5")] });
  const pages = buildXmlPages(f.source, { basis: f.basis, initial }), blocks = pages[0].recoveryBlocks;
  for (let mask = 0; mask < 8; mask++) {
    const restorations = blocks.filter((_, i) => mask & (1 << i)).map(b => ({ id: b.id, reason: "missing_information" }));
    const out = compileXmlPlans(f.source, pages, [evidence(pages[0].input, {}, restorations)]);
    for (const [i, block] of blocks.entries()) assert.equal(subtractIntervals(block.parts[0], out.exclusions).length === 0, !(mask & (1 << i)));
  }
});

test("520 initial blocks do not require 520 confirmations or impose a 512-block page boundary", () => {
  const f = fixture("local", 520), initialPages = buildXmlPages(f.source, { basis: f.basis, fits: p => p.last - p.first < 200 });
  const evidences = initialPages.map(p => evidence(p.input, { cuts: f.source.rows.filter(r => r.index >= p.first && r.index <= p.last).map(r => cut(r.words[0].id)) }));
  const initial = { evidences, compiled: compileXmlPlans(f.source, initialPages, evidences) }, pages = buildXmlPages(f.source, { basis: f.basis, initial });
  assert.equal(pages.length, 1); assert.equal(pages[0].input.limits.maxRestorations, 520);
  const out = finish(f.source, pages); assert.equal(out.actionCount, 520);
  assert.deepEqual(ranges(out.exclusions), ranges(initial.compiled.exclusions));
  const input = pages[0].input, b = input.contextBudget;
  assert(fitsXmlPage(pages[0])); assert(!("minimumDecisionOutputTokens" in b)); assert(!("reviewItems" in input));
  assert(b.estimatedRestorationOutputTokens <= b.reservedOutputTokens);
  assert(b.estimatedEvidenceTokens >= estimateEvidenceTokens(input));
  assert.equal(b.maximumInputContextFraction, 0.25); assert.equal(b.maximumOutputContextFraction, 1);
  assert(b.estimatedInputTokens <= b.maximumInputTokens); assert.equal(b.reservedOutputTokens, 12288);
  assert.equal(b.reservedFormatRepairTokens, 0); assert.equal(b.formatRepairBudgetPolicy, "recount-current-request");
  assert.deepEqual(finish(f.source, pages, true).exclusions, []);
});

test("pause-only ASR row keeps ownership and can be detected as a final omission", () => {
  const asset = { assetId: "a", ranges: [{ startMs: 0, endMs: 13000 }], utterances: [
    { text: "完整", startMs: 100, endMs: 500, words: [{ unitId: "a", text: "完整", startMs: 100, endMs: 500 }] },
    { text: "失败", startMs: 9840, endMs: 10000, words: [{ unitId: "b", text: "失败", startMs: 9840, endMs: 10000 }] },
    { text: "继续", startMs: 10000, endMs: 10500, words: [{ unitId: "c", text: "继续", startMs: 10000, endMs: 10500 }] },
  ] };
  const source = createXmlSource({ analysisId: "pause_only_fixture", assets: [asset] });
  const basis = { flow: "local", flows: ["local"], snapshotId: source.snapshotId, exclusions: [{ assetId: "a", startMs: 9840, endMs: 10000 }] };
  const pages = buildXmlPages(source, { basis }), evidences = [evidence(pages[0].input)];
  const initial = { evidences, compiled: compileXmlPlans(source, pages, evidences) }, finals = buildXmlPages(source, { basis, initial });
  const pause = finals[0].pauses.find(p => p.parts.some(part => part.startMs === 500 && part.endMs === 9840));
  assert(finals[0].input.retainedXml.includes('<sentence id="s2">'));
  assert(finals[0].input.retainedXml.includes('id="' + pause.id + '"'));
  const out = compileXmlPlans(source, finals, [evidence(finals[0].input, { pauseCuts: [pause.id] })]);
  assert(out.exclusions.some(c => c.startMs === 500 && c.endMs === 9840));
  assert(out.entries.filter(e => e.pauseId).every(e => e.originStage === "final"));
});
