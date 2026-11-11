import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { createXmlSource, renderSourceXml, retainedPauses } from "./semantic-fixture.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { topicFixture } from "./topic-fixture.mjs";

// Supplied model decisions test exact compilation and recovery, not the model's
// ability to recognize predicates, relations, or semantic equivalence.
function evidence(input, additions = {}, restorations = []) {
  const { flow, stage } = input, contract = flowContract(flow, stage);
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, input,
    result: { schema: contract.outputSchema, flow, stage, reviewComplete: true,
      ...(flow === "local" ? { cuts: [], pauseCuts: [] } : { unitCuts: [] }), ...additions,
      ...(stage === "final" ? { restorations } : {}) } };
}

function fixture(sentences, flow) {
  let index = 0;
  const utterances = sentences.map((parts, i) => {
    const words = parts.map(text => {
      const startMs = index++ * 200;
      return { unitId: `source-${index}`, text, startMs, endMs: startMs + 200 };
    });
    return { text: parts.join(""), startMs: words[0].startMs, endMs: words.at(-1).endMs, words,
      nativeSentence: { id: `native-${i}`, index: i, text: parts.join(""), wordCount: words.length } };
  });
  const source = createXmlSource({ analysisId: "information-preservation", assets: [{ assetId: "a",
    ranges: [{ startMs: 0, endMs: index * 200 }], utterances }] });
  const basis = { flow, flows: [flow], exclusions: [], snapshotId: source.snapshotId };
  const pages = buildXmlPages(source, { basis });
  function finalPages(additions) {
    const evidences = [evidence(pages[0].input, additions)];
    const initial = { evidences, compiled: compileXmlPlans(source, pages, evidences) };
    return buildXmlPages(source, { basis, initial });
  }
  return { source, basis, pages, finalPages };
}
const cut = (from, to, kind) => ({ from, to, kind });
const ranges = items => items.map(({ assetId, startMs, endMs }) => [assetId, startMs, endMs]);
const speech = xml => xml.replace(/<[^>]*>/g, "").replace(/\s/g, "");
function preview(f, page, exclusions) {
  return renderSourceXml(f.source, page, { exclusions, pauses: retainedPauses(f.source, exclusions), preview: true });
}

test("a supplied predicate restoration restores exact words while retaining the filler deletion", () => {
  const f = fixture([["启用", "项目记忆"], ["也", "会", "消耗", "嗯", "额度"]], "local");
  assert.match(f.pages[0].input.sourceXml, /<word id="w4"\/>会<word id="w5"\/>消耗/);
  const finals = f.finalPages({ cuts: [cut("w4", "w5", "filler"), cut("w6", "w6", "filler")] });
  assert.equal(speech(finals[0].input.retainedXml), "启用项目记忆也额度");
  // Adjacent initial deletions may share one recovery block. Restore it, then
  // explicitly re-delete only the filler using the existing word addresses.
  const restorations = finals[0].recoveryBlocks.map(b => ({ id: b.id, reason: "broken_sentence" }));
  const out = compileXmlPlans(f.source, finals, [evidence(finals[0].input,
    { cuts: [cut("w6", "w6", "filler")] }, restorations)]);
  assert.deepEqual(ranges(out.exclusions), [["a", 1000, 1200]]);
  assert.equal(speech(preview(f, finals[0], out.exclusions)), "启用项目记忆也会消耗额度");
  assert.equal(out.finalReviewRestorations.length, restorations.length);
});

test("restoring a failed-prefix range can preserve its valid relationship and recut only the prefix", () => {
  const f = fixture([["这个", "这个"], ["它", "区别于"], ["全局设置", "只在项目中生效"]], "repetition");
  const finals = f.finalPages({ unitCuts: [cut("u1", "u2", "retake")] });
  assert(!finals[0].input.retainedXml.includes("区别于"));
  assert(finals[0].input.recoveryXml.includes("区别于"));
  const restorations = finals[0].recoveryBlocks.map(b => ({ id: b.id, reason: "missing_information" }));
  const out = compileXmlPlans(f.source, finals, [evidence(finals[0].input,
    { unitCuts: [cut("u1", "u1", "retake")] }, restorations)]);
  assert.deepEqual(ranges(out.exclusions), [["a", 0, 400]]);
  assert.equal(speech(preview(f, finals[0], out.exclusions)), "它区别于全局设置只在项目中生效");
});

test("semantic context remains readable on a neighboring page without becoming an editable address", () => {
  const f = fixture([["只有", "额度充足"], ["才", "建议启用"]], "local");
  const pages = buildXmlPages(f.source, { basis: f.basis, fits: p => p.first === p.last });
  assert.equal(pages.length, 2);
  assert.match(pages[1].input.sourceXml, /<readonly><sentence>只有额度充足<\/sentence><\/readonly>/);
  assert(!pages[1].input.sourceXml.includes('<word id="w1"/>'));
  assert.match(pages[1].input.sourceXml, /<word id="w3"\/>才<word id="w4"\/>建议启用/);
  const decisions = pages.map(p => evidence(p.input));
  decisions[1].result.cuts = [cut("w1", "w1", "filler")];
  const compiled = compileXmlPlans(f.source, pages, decisions);
  assert.equal(compiled.actionCount, 0);
  assert.deepEqual(compiled.dataFiltering.map(item => ({
    stage: item.stage,
    pageIndex: item.pageIndex,
    itemIndex: item.itemIndex,
    cut: item.cut,
    reason: item.reason,
    addedDeletionMs: item.addedDeletionMs,
  })), [{
    stage: "initial",
    pageIndex: 1,
    itemIndex: 0,
    cut: cut("w1", "w1", "filler"),
    reason: "local_word_outside_page",
    addedDeletionMs: 0,
  }]);
});

test("changing the topic Query alone never filters or reorders the deterministic cleanup evidence", () => {
  const a = topicFixture({ query: "只保留结论，并清理口误停顿" });
  const b = topicFixture({ query: "只保留条件，并清理口误停顿" });
  // The fixture supplies identical six-node decisions. Semantic decisions
  // remain the model's responsibility; there is no script topic selector.
  assert.deepEqual(a.evidence.map(e => e.input), b.evidence.map(e => e.input));
  assert.deepEqual(a.evidence.map(e => e.result), b.evidence.map(e => e.result));
  assert(a.evidence.every(e => e.query === a.query));
  assert(b.evidence.every(e => e.query === b.query));
  const firstA = a.recall(id => id === "u1"), firstB = b.recall(id => id === "u3");
  assert.deepEqual(firstA.cleanup, firstB.cleanup);
  assert(firstA.page.sourceXml.includes("独有补充"));
  assert(firstB.page.sourceXml.includes("独有补充"));
  a.compose(["u1"]); a.review(["u1"]);
  b.compose(["u3"]); b.review(["u3"]);
  assert.deepEqual(a.prepare("finalize").manuscript.sourceMap.map(e => e.unitId), ["u1"]);
  assert.deepEqual(b.prepare("finalize").manuscript.sourceMap.map(e => e.unitId), ["u3"]);
  assert.deepEqual(firstA.cleanup, firstB.cleanup);
});

test("every cleanup review contract states the same non-thematic responsibility while postprocess stays separate", () => {
  const read = path => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
  const config = JSON.parse(read("model-tasks.json"));
  assert.equal(Object.keys(config.tasks).length, 10);
  assert(config.tasks.plan_red_reference_layers);
  for (const helper of ["review_repetitions", "review_retained_repetitions", "review_fillers_pauses", "review_retained_fillers_pauses"]) {
    const prompt = read(config.tasks[helper].prompt);
    assert(prompt.includes("主题取舍仅归后续主题节点"), helper);
    assert(prompt.includes("不授权本节点选段或删除独有内容"), helper);
    assert.equal(config.tasks[helper].thinking, "disabled");
  }
});
