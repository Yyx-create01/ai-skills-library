import assert from "node:assert/strict";
import test from "node:test";
import { topicFixture, planResult } from "./topic-fixture.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { compileTopicManuscript, manuscriptXml } from "../lib/topic-catalog.mjs";
import { topicHelpers } from "../lib/topic-protocol.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { TopicCutBlockedError } from "../lib/topic-cut.mjs";
import { subtractIntervals } from "../lib/xml-source.mjs";

// These hand-authored plans test evidence transport and exact compilation.
// They do not establish that a model detects or repairs semantic dependencies.
function renderedPlan(texts, sections, orderIntent = "organize_by_topic") {
  const catalog = { snapshotId: "coherence-fixture", unavailable: [], entries: texts.map((text, i) => ({
    id: `u${i + 1}`, available: true, assetId: `asset-${i % 2}`, order: i, text,
    pieces: [{ assetId: `asset-${i % 2}`, startMs: i * 1000, endMs: i * 1000 + 500 }],
  })) };
  const result = planResult(topicHelpers[1], [], orderIntent, { sections });
  return compileTopicManuscript(catalog, result, new Set(catalog.entries.map(entry => entry.id)));
}

function decodedParagraphs(xml) {
  return [...xml.matchAll(/<paragraph units="[^"]+">([\s\S]*?)<\/paragraph>/g)].map(match => match[1]
    .replaceAll("&lt;", "<").replaceAll("&gt;", ">").replaceAll("&quot;", '"').replaceAll("&apos;", "'").replaceAll("&amp;", "&"));
}

function processor(f, operation = "finalize") {
  const p = processorFixture(f.evidence, { operation }, f.ledger);
  f.topics.recalls.forEach((evidence, i) => {
    const key = `t${String(i).padStart(3, "0")}`;
    p.runtime.execution.input_refs[key] = `input://${key}`; p.store.set(`input://${key}`, evidence);
  });
  for (const [key, evidence] of [["topic_plan", f.topics.plan], ["topic_review", f.topics.review]]) if (evidence) {
    p.runtime.execution.input_refs[key] = `input://${key}`; p.store.set(`input://${key}`, evidence);
  }
  return p;
}

test("review listening view flattens sections in playback order without voicing their titles", () => {
  const manuscript = renderedPlan(["设置甲。", "作用甲。", "设置乙。", "作用乙。"], [
    { title: "标题不能充当操作说明", paragraphs: [{ unitIds: ["u3", "u1"] }] },
    { title: "标题不能补全作用", paragraphs: [{ unitIds: ["u2"] }, { unitIds: ["u4"] }] },
  ]);
  const xml = manuscriptXml(manuscript);
  assert.equal(xml, '<manuscript><paragraph units="u3 u1">设置乙。设置甲。</paragraph>\n'
    + '<paragraph units="u2">作用甲。</paragraph>\n<paragraph units="u4">作用乙。</paragraph></manuscript>');
  assert(!/<section\b|\btitle=/u.test(xml));
  assert(!xml.includes("标题不能"));
  assert.deepEqual(decodedParagraphs(xml), manuscript.sections.flatMap(section => section.paragraphs.map(p => p.text)));
  assert.deepEqual(manuscript.sourceMap.map(entry => entry.unitId), ["u3", "u1", "u2", "u4"]);
});

test("review listening view escapes literal XML and preserves every spoken character", () => {
  const words = ['保留 A&B <section title="不是结构">原话</section>。', '字符串 &lt; 不应二次解码。\n引号 " 与 \' 也属于原话。'];
  const manuscript = renderedPlan(words, [{ title: "忽略 & <title>", paragraphs: [{ unitIds: ["u1", "u2"] }] }]);
  const xml = manuscriptXml(manuscript);
  assert(xml.includes("A&amp;B &lt;section"));
  assert(xml.includes("&amp;lt;"));
  assert.equal((xml.match(/<paragraph\b/g) ?? []).length, 1);
  assert(!xml.includes("<section"));
  assert.deepEqual(decodedParagraphs(xml), [words.join("")]);
});

for (const [label, texts] of [
  ["a proposition split across frozen units", ["它会在每次新任务中", "自动带上项目约束。"]],
  ["a condition and its qualified recommendation", ["只有额度充足时", "才建议开启自动分析。"]],
  ["a negation and its explanation", ["这不代表永久免费，", "每次调用仍然计费。"]],
  ["an antecedent and its comparison", ["全局记忆对所有任务生效。", "与刚才这个不同，", "项目记忆只在当前项目生效。"]],
]) test(`a supplied complete-unit plan preserves ${label} verbatim`, () => {
  const ids = texts.map((_, i) => `u${i + 1}`);
  const manuscript = renderedPlan(texts, [{ title: "不是原声", paragraphs: [{ unitIds: ids }] }]);
  assert.deepEqual(decodedParagraphs(manuscriptXml(manuscript)), [texts.join("")]);
  assert.deepEqual(manuscript.sourceMap.map(entry => entry.unitId), ids);
  assert.equal(manuscript.runs.length, ids.length);
  assert.deepEqual(manuscript.sourceMap.map(entry => entry.text), texts);
});

test("composition claims remain separate from spoken evidence and can be replaced by the supplied review", () => {
  const f = topicFixture(); f.recall();
  const sections = [
    { title: "编排器声称已经完整交代结论", paragraphs: [{ unitIds: ["u4"] }] },
    { title: "编排器声称条件无需原声", paragraphs: [{ unitIds: ["u1", "u2"] }] },
  ];
  const claims = { status: "incomplete", sections, missingTopics: ["编排器声称缺少背景"], issues: ["待复核的判断，不是已证实事实"] };
  f.compose([], "follow_requested_structure", claims);
  const { page, manuscript } = f.prepare("prepare_topic_review");
  assert.deepEqual(page.compositionProposal, claims);
  assert(!Object.hasOwn(page, "missingTopics")); assert(!Object.hasOwn(page, "issues"));
  assert(!/<section\b|\btitle=/u.test(page.manuscriptXml));
  assert(!page.manuscriptXml.includes("编排器")); assert(!page.manuscriptXml.includes("待复核"));
  assert.deepEqual(decodedParagraphs(page.manuscriptXml), manuscript.sections.flatMap(section => section.paragraphs.map(p => p.text)));
  assert.equal(page.orderIntent, "follow_requested_structure");
  f.review(["u1", "u2", "u4"], "follow_requested_structure");
  const final = f.prepare("finalize");
  assert.equal(final.manuscript.status, "ready");
  assert.deepEqual(final.manuscript.missingTopics, []);
  assert.equal(final.manuscript.sections[0].paragraphs[0].text, "如果满足条件不是保证结论A&B<正确>");
  assert(!final.manuscript.sourceMap.some(entry => entry.text.includes("编排器")));
});

for (const [label, mutate] of [
  ["status", proposal => { proposal.status = "incomplete"; }],
  ["section title", proposal => { proposal.sections[0].title += "篡改"; }],
  ["unit order", proposal => { proposal.sections[0].paragraphs[0].unitIds.reverse(); }],
  ["missing topics", proposal => { proposal.missingTopics.push("篡改缺口"); }],
  ["issues", proposal => { proposal.issues.push("篡改判断"); }],
]) test(`tampering with review evidence composition proposal ${label} is rejected`, () => {
  const f = topicFixture(); f.recall(); f.compose(["u1", "u2"]); f.review(["u1", "u2"]);
  f.topics.review.input = structuredClone(f.topics.review.input);
  mutate(f.topics.review.input.compositionProposal);
  assert.throws(() => f.prepare("finalize"), /topic_evidence_query_helper_or_snapshot_mismatch/);
});

test("title-free evidence does not permit un-recalled units or restore cleanup-deleted speech", () => {
  const f = topicFixture(); const first = f.recall(id => id !== "u3");
  f.compose(["u1", "u2"]); f.review(["u1", "u3"]);
  assert.throws(() => f.prepare("finalize"), /topic_unknown_unavailable_or_unrecalled_unit/);
  f.topics.review = undefined; f.review(["u1", "u2"]);
  const review = f.topics.review.input;
  assert(!review.sourceXml.includes("独有补充")); assert(!review.manuscriptXml.includes("嗯"));
  const final = f.prepare("finalize");
  assert.equal(final.manuscript.sourceMap.find(entry => entry.unitId === "u2").text, "不是保证");
  const retained = first.cleanup.retainedRunPages.flatMap(page => page.runs);
  for (const run of final.manuscript.runs) assert.deepEqual(subtractIntervals(run, retained), []);
  assert(!final.manuscript.runs.some(run => run.assetId === "asset-0" && run.startMs < 2400 && run.endMs > 2100));
});

test("a supplied unresolved semantic blocked review publishes no Selection or other executable result", async () => {
  const f = topicFixture(); f.recall(); f.compose(["u1"]);
  f.review([], "organize_by_topic", { status: "blocked", missingTopics: ["必要前提"], issues: ["现有候选无法补齐必要前提"] });
  const { runtime, store } = processor(f);
  await assert.rejects(() => runCleanupProcessor(runtime), error => {
    assert(error instanceof TopicCutBlockedError);
    assert.equal(error.summary.blockedStage, "review");
    assert.equal(error.summary.actualDraftApplied, false);
    assert.deepEqual(error.summary.missingTopics, ["必要前提"]);
    return true;
  });
  assert(![...store.keys()].some(ref => ref.startsWith("output://")));
});
