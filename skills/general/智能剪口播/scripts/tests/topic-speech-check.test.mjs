import assert from "node:assert/strict";
import test from "node:test";
import { topicFixture, planResult } from "./topic-fixture.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { topicHelpers, validateTopicManuscript } from "../lib/topic-protocol.mjs";
import { topicXml } from "../lib/topic-catalog.mjs";

const check = (changes = {}) => ({ opening: "standalone", contextUnitIds: [], closure: "complete", meaning: "preserved", ...changes });
const section = (unitIds, speechCheck = check()) => ({ title: "无声标题", paragraphs: [{ unitIds, speechCheck }] });
const review = (sections, changes = {}) => planResult(topicHelpers[2], [], "organize_by_topic", { sections, ...changes });

// 手写模型结果只验证合同及执行守卫，不证明模型能够正确识别自然语言残句。
for (const status of ["ready", "incomplete"]) for (const field of ["opening", "closure", "meaning"]) {
  test(`${status} cannot publish a paragraph with unresolved ${field}`, () => {
    const f = topicFixture(); f.recall(); f.compose(["u1", "u2"]);
    f.review([], "organize_by_topic", { status, sections: [section(["u1", "u2"], check({ [field]: "unresolved" }))] });
    assert.throws(() => f.prepare("finalize"), /topic_unresolved_speech_cannot_be_delivered/);
  });
}

test("every final paragraph requires a check, including a newly split or added tail", () => {
  const result = review([section(["u1"]), section(["u2"])]);
  delete result.sections[1].paragraphs[0].speechCheck;
  assert.throws(() => validateTopicManuscript(result, topicHelpers[2]), /topic_missing_or_unsupported_fields/);
  result.sections[1].paragraphs[0].speechCheck = check();
  assert.equal(validateTopicManuscript(result, topicHelpers[2]), result);
});

test("v2 review with ready and no checks is rejected rather than auto-upgraded", () => {
  const result = review([section(["u1"])]);
  result.schema = "studio.edit.speaker-cut.topic-review.v2";
  delete result.sections[0].paragraphs[0].speechCheck;
  assert.throws(() => validateTopicManuscript(result, topicHelpers[2]), /topic_manuscript_invalid_protocol/);
});

for (const [label, changes, pattern] of [
  ["empty contextual reference", { opening: "contextual" }, /declaration_mismatch/],
  ["standalone with references", { contextUnitIds: ["u1"] }, /declaration_mismatch/],
  ["unresolved with references", { opening: "unresolved", contextUnitIds: ["u1"] }, /declaration_mismatch/],
  ["unknown verdict", { closure: "probably" }, /missing_or_invalid/],
  ["duplicated context", { opening: "contextual", contextUnitIds: ["u1", "u1"] }, /missing_or_invalid/],
  ["word address", { opening: "contextual", contextUnitIds: ["w1"] }, /missing_or_invalid/],
  ["extra text", { explanation: "看起来可以" }, /missing_or_invalid/],
]) test(`speech check rejects ${label}`, () => {
  const result = review([section(["u1"]), section(["u2"], check(changes))]);
  assert.throws(() => validateTopicManuscript(result, topicHelpers[2]), pattern);
});

for (const [label, sections] of [
  ["first paragraph", [section(["u1"], check({ opening: "contextual", contextUnitIds: ["u2"] })), section(["u2"])]],
  ["own paragraph", [section(["u1"]), section(["u2"], check({ opening: "contextual", contextUnitIds: ["u2"] }))]],
  ["unselected candidate", [section(["u1"]), section(["u2"], check({ opening: "contextual", contextUnitIds: ["u3"] }))]],
  ["later source unit moved ahead", [section(["u3"]), section(["u2"], check({ opening: "contextual", contextUnitIds: ["u1"] })), section(["u1"])]],
]) test(`speech context cannot refer to ${label}`, () => {
  assert.throws(() => validateTopicManuscript(review(sections), topicHelpers[2]), /context_not_previously_played/);
});

test("previously played context may cross chapters and source order; checks survive into manuscript artifacts", () => {
  const f = topicFixture(); f.recall(); f.compose(["u4", "u1", "u2"]);
  const sections = [section(["u4"]), section(["u1", "u2"], check({ opening: "contextual", contextUnitIds: ["u4"] }))];
  f.review([], "organize_by_topic", { sections });
  const final = f.prepare("finalize");
  assert.equal(final.manuscript.sections[1].paragraphs[0].text, "如果满足条件不是保证");
  assert.deepEqual(final.manuscript.sections[1].paragraphs[0].speechCheck, sections[1].paragraphs[0].speechCheck);
  assert.deepEqual(final.plan.topicDecisions.sections, sections);
  assert.deepEqual(final.manuscript.sourceMap.map(item => item.unitId), ["u4", "u1", "u2"]);
});

for (const blocked of [false, true]) test(`Processor publishes no artifacts for ${blocked ? "explicit blocked" : "contradictory ready"} unresolved tail`, async () => {
  const f = topicFixture(); f.recall(); f.compose(["u1", "u2"]);
  f.review([], "organize_by_topic", { status: blocked ? "blocked" : "ready", issues: ["句尾仍缺必要成分"],
    sections: [section(["u1", "u2"], check({ closure: "unresolved" }))] });
  const p = processorFixture(f.evidence, { operation: "finalize" }, f.ledger);
  const inputs = [...f.topics.recalls.map((value, i) => [`t${String(i).padStart(3, "0")}`, value]),
    ["topic_plan", f.topics.plan], ["topic_review", f.topics.review]];
  for (const [key, value] of inputs) { p.runtime.execution.input_refs[key] = `input://${key}`; p.store.set(`input://${key}`, value); }
  await assert.rejects(() => runCleanupProcessor(p.runtime), blocked ? /topic_review_blocked/ : /unresolved_speech_cannot_be_delivered/);
  assert(![...p.store.keys()].some(ref => ref.startsWith("output://")));
});

test("source view marks skipped candidate windows without adding their speech or inventing word addresses", () => {
  const f = topicFixture({ remove: false }); const { catalog } = f.recall();
  const continuous = topicXml(catalog.entries.slice(0, 3));
  const skipped = topicXml([catalog.entries[0], catalog.entries[2]]);
  assert(!continuous.includes("<splice/>"));
  assert(skipped.includes('</unit>\n<splice/><unit id="u3"'));
  assert(!skipped.includes(catalog.entries[1].text));
  assert(!/<word\b|startMs|endMs/u.test(skipped));
});

test("source view marks a fully cleaned-out middle unit instead of hiding the cut", () => {
  const entries = [
    { id: "u1", assetAlias: "a1", available: true, speakers: [], durationMs: 1000,
      pieces: [{ startMs: 0, endMs: 1000 }], fragments: [{ text: "如果满足条件" }] },
    { id: "u3", assetAlias: "a1", available: true, speakers: [], durationMs: 1000,
      pieces: [{ startMs: 2000, endMs: 3000 }], fragments: [{ text: "才建议开启" }] },
  ];
  const xml = topicXml(entries);
  assert(xml.includes('</unit>\n<splice/><unit id="u3"'));
  assert(xml.includes("如果满足条件")); assert(xml.includes("才建议开启"));
});

test("machine validation does not claim semantic detection from fixed words or punctuation", () => {
  const f = topicFixture(); f.recall(); f.compose(["u1"]); f.review(["u1"]);
  // A supplied complete verdict is not a language oracle; actual-model/MP4 tests must assess its truth.
  assert.equal(f.prepare("finalize").manuscript.status, "ready");
  assert.equal(f.prepare("finalize").manuscript.sections[0].paragraphs[0].text, "如果满足条件");
});
