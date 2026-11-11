import assert from "node:assert/strict";
import test from "node:test";
import { topicFixture, model } from "./topic-fixture.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { topicRecallPages, topicRecallResult, topicHelpers, topicSchemas, requireTopicBudget } from "../lib/topic-protocol.mjs";
import { finalizeResult, retainedReviewResult } from "../lib/cleanup.mjs";
import { subtractIntervals, unionIntervals } from "../lib/xml-source.mjs";
import { manuscriptText } from "../lib/topic-catalog.mjs";
import { TopicCutBlockedError } from "../lib/topic-cut.mjs";

function runtime(f, operation) {
  const result = processorFixture(f.evidence, { operation }, f.ledger);
  f.topics.recalls.forEach((e, i) => {
    const key = `t${String(i).padStart(3, "0")}`;
    result.runtime.execution.input_refs[key] = `input://${key}`; result.store.set(`input://${key}`, e);
  });
  for (const [key, value] of [["topic_plan", f.topics.plan], ["topic_review", f.topics.review]]) if (value) {
    result.runtime.execution.input_refs[key] = `input://${key}`; result.store.set(`input://${key}`, value);
  }
  return result;
}

function fixtureWithLocalCuts(cuts, { pauseCuts = [], ...options } = {}) {
  const f = topicFixture(options);
  const initial = f.evidence.find(item => item.input.flow === "local" && item.input.stage === "initial");
  const final = f.evidence.find(item => item.input.flow === "local" && item.input.stage === "final");
  initial.result.cuts = cuts.map(([from, to]) => ({ from, to, kind: "filler" }));
  initial.result.pauseCuts = pauseCuts;
  final.input = retainedReviewResult(f.evidence.filter(item => item !== final), 0,
    { flow: "local", flows: ["repetition", "local"], nativeSentenceRows: f.ledger.nativeSentenceRows });
  return f;
}

function timeUnion(runs) {
  return unionIntervals(runs.map(({ assetId, startMs, endMs }) => ({ assetId, startMs, endMs })));
}

test("topic projection is lossless after cleanup, without word addresses, retaining gaps and XML escaping", () => {
  const f = topicFixture(), before = JSON.stringify(f.evidence), p = f.prepare("prepare_topic_recall");
  assert.equal(JSON.stringify(f.evidence), before);
  assert(p.page.sourceXml.includes("不是保证")); assert(!p.page.sourceXml.includes("嗯"));
  assert(p.page.sourceXml.includes("A&amp;B&lt;正确&gt;")); assert(p.page.sourceXml.includes('speaker="speaker-1"'));
  assert(!/<word\b|editableWords|wordCuts|pause id/u.test(p.page.sourceXml));
  assert.deepEqual(p.page.availableUnits, ["u1", "u2", "u3", "u4", "u5"]);
  const retained = p.cleanup.retainedRunPages.flatMap(page => page.runs);
  for (const unit of p.catalog.entries) for (const part of unit.pieces) assert.deepEqual(subtractIntervals(part, retained), []);
  assert.equal(p.catalog.entries[1].text, "不是保证");
});

test("complete selection preserves all cleaned time, including natural pauses", () => {
  const f = topicFixture({ remove: false, query: "按主题整理，但保留原顺序" }); f.recall();
  const ids = ["u1", "u2", "u3", "u4", "u5"]; f.compose(ids, "preserve_source"); f.review(ids, "preserve_source");
  const result = f.prepare("finalize");
  assert.equal(result.manuscript.durationMs, result.cleanup.outputDurationMs);
  assert.deepEqual(result.plan.topicOmissions, []);
});

for (const [label, cuts, ids] of [
  ["middle unit", [["w3", "w4"]], ["u1", "u3", "u4", "u5"]],
  ["first unit", [["w1", "w2"]], ["u2", "u3", "u4", "u5"]],
  ["last unit", [["w5", "w6"]], ["u1", "u2", "u4", "u5"]],
  ["consecutive first units", [["w1", "w4"]], ["u3", "u4", "u5"]],
  ["consecutive last units", [["w3", "w6"]], ["u1", "u4", "u5"]],
  ["both edge units", [["w1", "w2"], ["w5", "w6"]], ["u2", "u4", "u5"]],
]) test(`deleting the ${label} keeps all cleanup-retained time with surviving source units`, () => {
  const f = fixtureWithLocalCuts(cuts, { query: "按主题整理，但保留原顺序" }), first = f.recall();
  assert.deepEqual(first.page.availableUnits, ids);
  const retained = first.cleanup.retainedRunPages.flatMap(page => page.runs);
  assert.deepEqual(timeUnion(first.catalog.entries.flatMap(entry => entry.pieces)), timeUnion(retained));
  f.compose(ids, "preserve_source"); f.review(ids, "preserve_source");
  const result = f.prepare("finalize");
  assert.deepEqual(timeUnion(result.manuscript.runs), timeUnion(retained));
  assert.equal(result.manuscript.durationMs, result.cleanup.outputDurationMs);
  assert.deepEqual(result.plan.topicOmissions, []);
});

test("retained silence follows the preceding surviving unit, or the first unit at the asset start", () => {
  const middle = fixtureWithLocalCuts([["w3", "w4"]]).prepare("prepare_topic_recall");
  assert.deepEqual(middle.catalog.entries.find(entry => entry.id === "u1").pieces,
    [{ assetId: "asset-0", startMs: 0, endMs: 2100 }, { assetId: "asset-0", startMs: 2800, endMs: 4100 }]);
  const first = fixtureWithLocalCuts([["w1", "w2"]]).prepare("prepare_topic_recall");
  assert.deepEqual(first.catalog.entries.find(entry => entry.id === "u2").pieces,
    [{ assetId: "asset-0", startMs: 800, endMs: 4100 }]);
});

test("wordless source retains separate ownership when adjacent addressable units are fully deleted", () => {
  const f = fixtureWithLocalCuts([["w5", "w6"]], { readonly: true, query: "按主题整理，但保留原顺序" }), first = f.recall();
  const retained = first.cleanup.retainedRunPages.flatMap(page => page.runs);
  assert.deepEqual(timeUnion(first.catalog.entries.flatMap(entry => entry.pieces)), timeUnion(retained));
  const readonly = first.catalog.entries.find(entry => !entry.available);
  assert.equal(readonly.text, "边缘词");
  assert.deepEqual(readonly.pieces, [{ assetId: "asset-0", startMs: 7000, endMs: 8000 }]);
  f.compose(first.page.availableUnits, "preserve_source"); f.review(first.page.availableUnits, "preserve_source");
  const result = f.prepare("finalize");
  assert.equal(result.manuscript.status, "incomplete");
  assert(result.manuscript.runs.every(run => !readonly.pieces.some(piece =>
    run.assetId === piece.assetId && run.startMs < piece.endMs && piece.startMs < run.endMs)));
});

test("an asset with only retained silence blocks instead of losing time or attaching it across assets", () => {
  const f = fixtureWithLocalCuts([["w1", "w6"]]);
  assert.throws(() => f.prepare("prepare_topic_recall"), /topic_retained_content_without_unit/);
});

test("an asset with no retained time does not block topic selection from the other assets", () => {
  const f = fixtureWithLocalCuts([["w1", "w6"]], { pauseCuts: ["p3"], query: "按主题整理，但保留原顺序" }), first = f.recall();
  assert.deepEqual(first.page.availableUnits, ["u4", "u5"]);
  f.compose(first.page.availableUnits, "preserve_source"); f.review(first.page.availableUnits, "preserve_source");
  const result = f.prepare("finalize");
  assert.equal(result.manuscript.status, "ready");
  assert.equal(result.manuscript.durationMs, result.cleanup.outputDurationMs);
  assert.deepEqual(result.plan.topicOmissions, []);
});

test("topic omission durations match their source intervals and the difference from cleanup", () => {
  const f = topicFixture(); f.recall(); f.compose(["u2"]); f.review(["u2"]);
  const result = f.prepare("finalize");
  assert(result.plan.topicOmissions.every(run => run.durationMs === run.endMs - run.startMs));
  assert.equal(result.plan.topicOmissions.reduce((sum, run) => sum + run.durationMs, 0),
    result.cleanup.outputDurationMs - result.manuscript.durationMs);
});

test("review can replace topic composition, reorder across assets, and add recalled context without restoring cleaned words", () => {
  const f = topicFixture(); f.recall(); f.compose(["u1", "u4"]); f.review(["u4", "u1", "u2"]);
  const result = f.prepare("finalize");
  assert.deepEqual(result.manuscript.sourceMap.map(entry => entry.unitId), ["u4", "u1", "u2"]);
  assert.equal(result.manuscript.sections[0].paragraphs[0].text, "结论A&B<正确>如果满足条件不是保证");
  assert.deepEqual(result.manuscript.omissions.map(entry => entry.unitId), ["u3", "u5"]);
  assert(result.plan.topicOmissions.every(part => part.reason === "topic_selection"));
  assert.deepEqual(result.plan.decisions, result.cleanup.decisions);
});

test("topic final Selection, preview and source map compile the same source ranges exactly once", async () => {
  const f = topicFixture(); f.recall(); f.compose(["u4", "u1", "u2"]); f.review(["u4", "u1", "u2"]);
  const { runtime: rt, store } = runtime(f, "finalize"), result = await runCleanupProcessor(rt);
  const read = id => store.get(result.outputs.find(o => o.output_id === id).ref);
  const manuscript = read("manuscript"), state = read("cut_draft_state"), xml = state.selectionExpression;
  const actual = [...xml.matchAll(/material_start="([\d.]+)" duration="([\d.]+)"/g)].map(m => [Number(m[1]), Number(m[2])]);
  assert.deepEqual(actual, manuscript.runs.map(run => [run.startMs, run.durationMs]));
  assert.deepEqual(read("source_map").entries, manuscript.sourceMap);
  assert.equal(read("manuscript_text"), manuscriptText(manuscript));
  assert.equal((xml.match(/draft\.apply\(\)/g) ?? []).length, 1);
  assert.equal(state.schema, "speaker-cut-selection-state/v1");
  assert.equal(result.summary.draftEditingScriptOutputId, "cut_draft_state");
  assert.equal(result.summary.actualDraftApplied, false);
  assert.equal(result.summary.outputDurationMs, manuscript.durationMs);
  assert.equal(manuscript.sourceMap.at(-1).timelineEndMs, manuscript.durationMs);
});

test("Clean Cut default final output stays byte-for-byte equal and rejects topic evidence", async () => {
  const f = topicFixture(); delete f.ledger.cutMode;
  const { runtime: rt, store } = runtime(f, "finalize"), result = await runCleanupProcessor(rt);
  assert.deepEqual(store.get(result.outputs.find(o => o.output_id === "final_plan").ref), finalizeResult(f.evidence, { nativeSentenceRows: f.ledger.nativeSentenceRows }));
  assert(!result.outputs.some(o => o.output_id === "manuscript"));
  rt.execution.input_refs.t000 = "fake";
  await assert.rejects(() => runCleanupProcessor(rt), /not_allowed_in_clean_cut/);
});

test("no intermediate stage publishes an executable Selection", async () => {
  const f = topicFixture(), first = runtime(f, "prepare_topic_recall");
  assert(!(await runCleanupProcessor(first.runtime)).outputs.some(o => o.output_id === "selection"));
  f.recall(); const second = runtime(f, "prepare_topic_manuscript");
  assert(!(await runCleanupProcessor(second.runtime)).outputs.some(o => o.output_id === "selection"));
  f.compose(["u1"]); const third = runtime(f, "prepare_topic_review");
  assert(!(await runCleanupProcessor(third.runtime)).outputs.some(o => o.output_id === "selection"));
  await assert.rejects(() => runCleanupProcessor(runtime(f, "finalize").runtime), /mismatch/);
});

test("verbatim speech does not constrain source order for a supplied requested-structure plan", () => {
  const f = topicFixture({ query: "先讲结论，再讲条件。只用原声，不改写" });
  const first = f.recall();
  assert.equal(first.page.sourceSpeechPolicy, "verbatim");
  assert.equal(first.page.schema, "studio.edit.speaker-cut.topic-recall-input.v2");
  assert(!Object.hasOwn(first.page, "orderIntent"));
  assert(!Object.hasOwn(f.topics.recalls[0].result, "orderPolicy"));
  const composition = f.prepare("prepare_topic_manuscript").page;
  assert.equal(composition.sourceSpeechPolicy, "verbatim");
  assert(!Object.hasOwn(composition, "orderIntent"));
  assert(!Object.hasOwn(composition, "orderPolicy"));
  const selected = ["u4", "u1", "u2"];
  f.compose(selected, "follow_requested_structure");
  const review = f.prepare("prepare_topic_review").page;
  assert.equal(review.sourceSpeechPolicy, "verbatim");
  assert.equal(review.orderIntent, "follow_requested_structure");
  assert(!Object.hasOwn(review, "orderPolicy"));
  f.review(selected, "follow_requested_structure");
  const result = f.prepare("finalize");
  assert.deepEqual(result.manuscript.sourceMap.map(entry => entry.unitId), selected);
  assert.equal(result.manuscript.orderPolicy, "topic");
  assert.equal(result.manuscript.sections[0].paragraphs[0].text, "结论A&B<正确>如果满足条件不是保证");
});

test("explicit source order remains strictly monotonic across sections without silently sorting", () => {
  const f = topicFixture({ query: "只保留结论与条件，不改变原顺序" }); f.recall();
  f.compose(["u4", "u1"], "preserve_source", { sections: [
    { title: "结论", paragraphs: [{ unitIds: ["u4"] }] },
    { title: "条件", paragraphs: [{ unitIds: ["u1"] }] },
  ] });
  const before = JSON.stringify(f.topics.plan);
  assert.throws(() => f.prepare("prepare_topic_review"), /topic_source_order_changed/);
  assert.equal(JSON.stringify(f.topics.plan), before);
});

for (const [intent, selected, policy] of [
  ["preserve_source", ["u1", "u2", "u4"], "source"],
  ["follow_requested_structure", ["u4", "u1", "u2"], "topic"],
  ["organize_by_topic", ["u4", "u1", "u2"], "topic"],
]) test(`composition owns the frozen order intent: ${intent}`, () => {
  const f = topicFixture(); f.recall(); f.compose(selected, intent); f.review(selected, intent);
  assert.equal(f.topics.review.input.orderIntent, intent);
  assert.equal(f.prepare("finalize").manuscript.orderPolicy, policy);
});

for (const [initial, reviewed] of [
  ["preserve_source", "follow_requested_structure"],
  ["preserve_source", "organize_by_topic"],
  ["follow_requested_structure", "preserve_source"],
  ["follow_requested_structure", "organize_by_topic"],
  ["organize_by_topic", "follow_requested_structure"],
]) test(`review cannot change the frozen intent from ${initial} to ${reviewed}`, () => {
  const f = topicFixture(); f.recall(); f.compose(["u1", "u4"], initial);
  f.review(["u1", "u4"], reviewed);
  assert.throws(() => f.prepare("finalize"), /topic_order_intent_changed/);
});

test("review cannot introduce source inversions while retaining preserve_source", () => {
  const f = topicFixture({ query: "只保留结论与条件，不改变原顺序" }); f.recall();
  f.compose(["u1", "u4"], "preserve_source"); f.review(["u4", "u1"], "preserve_source");
  assert.throws(() => f.prepare("finalize"), /topic_source_order_changed/);
});

for (const helper of topicHelpers.slice(1)) for (const intent of ["source", "topic", "verbatim", "", null]) test(`unsupported order intent fails closed in ${helper}: ${intent}`, () => {
  const f = topicFixture(); f.recall();
  if (helper === topicHelpers[1]) f.compose(["u1"], intent);
  else { f.compose(["u1"]); f.review(["u1"], intent); }
  assert.throws(() => f.prepare(helper === topicHelpers[1] ? "prepare_topic_review" : "finalize"), /topic_manuscript_invalid_protocol/);
});

for (const ids of [["u1", "u1"], ["u999"], ["w1"]]) test(`unsafe unit selection is rejected: ${ids}`, () => {
  const f = topicFixture(); f.recall(); f.compose(ids);
  assert.throws(() => f.prepare("prepare_topic_review"), /invalid_string_list|unknown|duplicate/);
});

test("topic compilation cannot introduce an un-recalled unit", () => {
  const f = topicFixture(); f.recall(id => id !== "u3"); f.compose(["u3"]);
  assert.throws(() => f.prepare("prepare_topic_review"), /unrecalled/);
});

for (const change of [e => { e.query += "改写"; }, e => { e.helperId = "review_repetitions"; },
  e => { e.input.snapshotId = "stale"; }, e => { e.input.sourceXml += "tampered"; },
  e => { e.input.sourceSpeechPolicy = "rewrite"; },
  e => { e.result.schema = "studio.edit.speaker-cut.semantic-plan.v1"; }]) test("changed Query/input/helper or old topic protocol fails closed", () => {
  const f = topicFixture(); f.recall(); change(f.topics.recalls[0]);
  assert.throws(() => f.prepare("prepare_topic_manuscript"), /mismatch|invalid_protocol/);
});

for (const helper of topicHelpers) for (const [label, change] of [
  ["different skill", evidence => { evidence.skillId = "studio.edit.other"; }],
  ["missing skill", evidence => { delete evidence.skillId; }],
  ["missing contract", evidence => { delete evidence.contract; }],
  ["old contract version", evidence => { evidence.contract.version = "3.1.0"; }],
  ["different prompt", evidence => { evidence.contract.promptHash = "0".repeat(64); }],
  ["different schema", evidence => { evidence.contract.schemaHash = "0".repeat(64); }],
  ["different Query normalization", evidence => { evidence.contract.queryPolicy = "unfiltered"; }],
  ["different Query source", evidence => { evidence.contract.querySource = "tool-query"; }],
]) test(`${helper} rejects ${label} before accepting topic evidence`, () => {
  const f = topicFixture(); f.recall();
  if (helper !== topicHelpers[0]) f.compose(["u1"]);
  if (helper === topicHelpers[2]) f.review(["u1"]);
  const [evidence, operation] = helper === topicHelpers[0] ? [f.topics.recalls[0], "prepare_topic_manuscript"]
    : helper === topicHelpers[1] ? [f.topics.plan, "prepare_topic_review"] : [f.topics.review, "finalize"];
  change(evidence);
  assert.throws(() => f.prepare(operation), /topic_evidence_skill_or_contract_mismatch/);
});

test("recall rejects v1 results and any prematurely chosen order policy or intent", () => {
  for (const change of [
    result => { result.schema = "studio.edit.speaker-cut.topic-recall.v1"; },
    result => { result.orderPolicy = "source"; },
    result => { result.orderIntent = "preserve_source"; },
  ]) {
    const f = topicFixture(); f.recall(); change(f.topics.recalls[0].result);
    assert.throws(() => f.prepare("prepare_topic_manuscript"), /invalid_protocol|unsupported_fields/);
  }
});

test("composition and review reject v1 or legacy orderPolicy results", () => {
  for (const helper of topicHelpers.slice(1)) for (const legacyPolicy of [false, true]) {
    const f = topicFixture(); f.recall(); f.compose(["u1"]);
    if (helper === topicHelpers[2]) f.review(["u1"]);
    const result = (helper === topicHelpers[1] ? f.topics.plan : f.topics.review).result;
    if (legacyPolicy) { delete result.orderIntent; result.orderPolicy = "topic"; }
    else result.schema = result.schema.replace(/\.v\d+$/u, ".v1");
    assert.throws(() => f.prepare(helper === topicHelpers[1] ? "prepare_topic_review" : "finalize"), /invalid_protocol|unsupported_fields/);
  }
});

test("recall requires all page-owned units once; topics can overlap without duplicating playback", () => {
  const f = topicFixture(); f.recall(); f.topics.recalls[0].result.assignments[0].topics.push("另一个主题");
  f.compose(["u1"]); f.review(["u1"]); assert.equal(f.prepare("finalize").manuscript.sourceMap.length, 1);
  f.topics.plan = undefined; f.topics.review = undefined; f.topics.recalls[0].result.assignments.pop();
  assert.throws(() => f.prepare("prepare_topic_manuscript"), /coverage_or_page/);
});

test("multi-page recall rejects missing, foreign and reordered pages without splitting units", () => {
  const f = topicFixture(), { catalog } = f.prepare("prepare_topic_recall");
  const pages = topicRecallPages(catalog, f.query, input => input.availableUnits.length <= 2);
  assert.equal(pages.length, 3);
  const results = pages.map(input => model(input, topicHelpers[0], { schema: topicSchemas[topicHelpers[0]], recallComplete: true,
    assignments: input.availableUnits.map(unitId => ({ unitId, topics: ["主题"] })) }, f.query));
  const recall = topicRecallResult(pages, results, f.query);
  assert.equal(recall.assignments.length, 5);
  assert(!Object.hasOwn(recall, "orderPolicy")); assert(!Object.hasOwn(recall, "orderIntent"));
  assert.throws(() => topicRecallResult(pages, results.slice(1), f.query), /every_page/);
  assert.throws(() => topicRecallResult(pages, [...results].reverse(), f.query), /mismatch/);
  results[1].result.assignments[0].unitId = pages[0].availableUnits[0];
  assert.throws(() => topicRecallResult(pages, results, f.query), /coverage_or_page/);
});

test("wordless evidence stays readonly and marks partial topic delivery incomplete", () => {
  const f = topicFixture({ readonly: true }); const first = f.recall();
  assert(first.page.sourceXml.includes("<readonly")); assert(!first.page.availableUnits.some(id => id.startsWith("readonly")));
  f.compose(["u1"]); f.review(["u1"]);
  assert.equal(f.prepare("finalize").manuscript.status, "incomplete");
});

test("missing topics are distinct from unavailable source and semantic failure stops application", async () => {
  const f = topicFixture(); f.recall(); f.compose(["u1"]); f.review(["u1"], "organize_by_topic", { status: "incomplete", missingTopics: ["没有提到的主题"] });
  assert.equal(f.prepare("finalize").manuscript.status, "incomplete");
  assert.deepEqual(f.prepare("finalize").manuscript.unavailable, []);
  f.topics.review.result.status = "blocked"; f.topics.review.result.issues = ["必要条件缺失，无法安全拼接"];
  const { runtime: rt, store } = runtime(f, "finalize");
  await assert.rejects(() => runCleanupProcessor(rt), /review_blocked/);
  assert(![...store.keys()].some(key => key.startsWith("output://")));
});

for (const stage of ["composition", "review"]) test(`${stage} blocked retains semantic gaps and readonly source evidence without outputs`, async () => {
  const f = topicFixture({ readonly: true }); f.recall();
  const blocked = { status: "blocked", missingTopics: ["完整操作步骤"], issues: ["必要前提缺失，现有原声无法连贯拼接"] };
  f.compose(["u1"], "organize_by_topic", stage === "composition" ? blocked : {});
  if (stage === "review") f.review(["u1"], "organize_by_topic", blocked);
  const operation = stage === "composition" ? "prepare_topic_review" : "finalize";
  const { runtime: rt, store } = runtime(f, operation);
  await assert.rejects(() => runCleanupProcessor(rt), error => {
    assert(error instanceof TopicCutBlockedError);
    assert.match(error.message, new RegExp(`^topic_${stage}_blocked:`));
    assert.deepEqual(error.summary, { cutMode: "topic_cut", blockedStage: stage, topicStatus: "blocked",
      missingTopics: blocked.missingTopics, topicIssues: blocked.issues, unavailableSourceCount: 1, actualDraftApplied: false });
    return true;
  });
  assert(![...store.keys()].some(key => key.startsWith("output://")));
});

test("ordinary topic protocol failures do not acquire a semantic blocked summary", () => {
  const f = topicFixture({ readonly: true }); f.recall(); f.compose(["u1"]);
  f.topics.plan.result.schema = "invalid-topic-schema";
  assert.throws(() => f.prepare("prepare_topic_review"), error => {
    assert(!(error instanceof TopicCutBlockedError));
    assert.match(error.message, /topic_manuscript_invalid_protocol/);
    assert.equal(error.summary, undefined);
    return true;
  });
});

test("stale ledger, source windows and late topic evidence changes invalidate the plan", async () => {
  const f = topicFixture(); f.recall(); f.compose(["u1"]); f.review(["u1"]);
  f.topics.plan.result.sections[0].title = "changed";
  assert.throws(() => f.prepare("finalize"), /mismatch/);
  const { runtime: rt } = runtime(f, "finalize");
  rt.readSnapshot = () => ({ draft: { ...f.ledger.baseline, input_hash: "changed-after-finalize" } });
  await assert.rejects(() => runCleanupProcessor(rt), /source_snapshot_changed/);
  f.ledger.assets[0].sourceWindow.endMs--;
  assert.throws(() => f.prepare("finalize"), /window_lineage/);
});

test("budget exhaustion does not truncate a unit or a global candidate pool", () => {
  const f = topicFixture(), { catalog, page } = f.prepare("prepare_topic_recall");
  assert.throws(() => topicRecallPages(catalog, f.query, () => false), /without_splitting/);
  page.contextBudget.maximumInputTokens = 1;
  assert.throws(() => requireTopicBudget(page), /without_truncation/);
});

test("topic preparation rejects draft, wrong mode, unfinished cleanup and unknown modes", async () => {
  const f = topicFixture(); f.ledger.mode = "draft";
  assert.throws(() => f.prepare("prepare_topic_recall"), /raw_assets/);
  const p = processorFixture([], { operation: "prepare_source", input_type: "draft", cut_mode: "topic_cut" });
  await assert.rejects(() => runCleanupProcessor(p.runtime), /raw_assets/);
  p.runtime.arguments.cut_mode = "anything";
  await assert.rejects(() => runCleanupProcessor(p.runtime), /cut_mode_invalid/);
  f.ledger.mode = "assets"; f.evidence.pop();
  assert.throws(() => f.prepare("prepare_topic_recall"), /complete|Missing|missing|requires|Incomplete/);
});

test("prepare_source freezes topic mode for video assets and preserves the default Clean Cut ledger", async () => {
  const f = topicFixture(), p = processorFixture(f.transcripts, { operation: "prepare_source", input_type: "assets" }, f.ledger);
  p.runtime.readSnapshot = () => ({ draft: { ...f.ledger.baseline, resource_map_ref: "input://resources", xml_ref: "input://draft" } });
  p.store.set("input://resources", f.resources);
  p.store.set("input://draft", "<draft><main/><multi/></draft>");
  const readLedger = async () => {
    const result = await runCleanupProcessor(p.runtime);
    return p.store.get(result.outputs.find(item => item.output_id === "source_ledger").ref);
  };
  const clean = await readLedger(); assert(!Object.hasOwn(clean, "cutMode"));
  assert.equal(clean.longSilencePolicy, "auto_remove_over_2000");
  p.runtime.arguments.cut_mode = "clean_cut";
  assert.deepEqual(await readLedger(), { ...clean, cutMode: "clean_cut" });
  p.runtime.arguments.cut_mode = "topic_cut";
  const { longSilencePolicy: _unused, ...topicBase } = clean;
  assert.deepEqual(await readLedger(), { ...topicBase, cutMode: "topic_cut" });
  p.runtime.arguments.long_silence_policy = "auto_remove_over_2000";
  await assert.rejects(readLedger, /long_silence_policy_not_supported_for_topic_cut/);
  delete p.runtime.arguments.long_silence_policy;
  f.resources[0].type = "audio";
  await assert.rejects(readLedger, /requires_video_resources/);
});

test("Processor keeps topic refs separate and rejects gaps, changed baselines or unknown arguments", async () => {
  const f = topicFixture(); f.recall();
  const p = runtime(f, "prepare_topic_manuscript"), refs = p.runtime.execution.input_refs;
  refs.t001 = refs.t000; delete refs.t000;
  await assert.rejects(() => runCleanupProcessor(p.runtime), /topic_input_ref_order_has_gaps/);
  refs.t000 = refs.t001; delete refs.t001; delete refs.source_snapshot;
  await assert.rejects(() => runCleanupProcessor(p.runtime), /source_snapshot_changed_or_missing/);
  refs.source_snapshot = "input://snapshot"; p.runtime.arguments.model = "direct-model";
  await assert.rejects(() => runCleanupProcessor(p.runtime), /processor_fields_unsupported/);
});
