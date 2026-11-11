import assert from "node:assert/strict";
import test from "node:test";
import { createXmlSource } from "./semantic-fixture.mjs";
import { buildXmlPages, fitsXmlPage } from "../lib/xml-review-pages.mjs";
import { fitsInitialXmlOutputPreference } from "../lib/xml-output-budget.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";

function fixture(count = 700, perSentence = 20, flow = "repetition") {
  const words = Array.from({ length: count }, (_, i) => ({ unitId: `u${i}`, text: "词", startMs: i * 20, endMs: i * 20 + 10 }));
  const utterances = [];
  for (let i = 0; i < words.length; i += perSentence) {
    const group = words.slice(i, i + perSentence);
    utterances.push({ nativeSentence:{id:"native"+i,index:i,text:group.map(w=>w.text).join(""),wordCount:group.length}, text: group.map(w => w.text).join(""), startMs: group[0].startMs, endMs: group.at(-1).endMs, words: group });
  }
  const source = createXmlSource({ analysisId: "output_budget_fixture", assets: [{ assetId: "asset",
    ranges: [{ startMs: 0, endMs: count * 20 }], utterances }] });
  return { source, basis: { flow, flows: [flow], exclusions: [], snapshotId: source.snapshotId } };
}

function emptyEvidence(input) {
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: flowContract(input.flow, input.stage).helperId, input,
    result: { schema: flowContract(input.flow, input.stage).outputSchema, flow: input.flow, stage: input.stage,
      reviewComplete: true,
      ...(input.flow === "repetition" ? { unitCuts: [] } : { cuts: [], pauseCuts: [] }) } };
}

test("native initial pages budget sentence actions while preserving all private words", () => {
  const { source, basis } = fixture();
  const pages = buildXmlPages(source, { basis });
  assert.equal(pages.length, 1);
  assert(pages.every(page => fitsXmlPage(page) && fitsInitialXmlOutputPreference(page)));
  assert.deepEqual(pages.flatMap(p => source.words.filter(w => p.first <= w.row && w.row <= p.last).map(w => w.id)), source.words.map(w => w.id));
  for (const page of pages) {
    const owned = source.words.filter(w => page.first <= w.row && w.row <= page.last);
    assert(!Object.hasOwn(page.input, "editableWords"));
    assert.equal(page.input.contextBudget.editableUnitAddresses, new Set(owned.map(w=>w.row)).size);
    assert(!Object.hasOwn(page.input.limits, "maxWordCuts"));
    assert(page.input.contextBudget.estimatedEnumeratedOutputTokens <= page.input.contextBudget.reservedOutputTokens);
    for (const r of page.input.sourceXml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)) assert(!/<(?:sentence|word|pause)\b[^>]*\bid=/.test(r[1]));
  }
  assert.deepEqual(compileXmlPlans(source, pages, pages.map(p => emptyEvidence(p.input))).exclusions, []);
});

test("small inputs remain single-page and budgets include the new envelope", () => {
  const { source, basis } = fixture(20), [page] = buildXmlPages(source, { basis });
  assert.equal(page.input.pageCount, 1);
  const b = page.input.contextBudget;
  assert.equal(b.estimatedTotalTokens, b.estimatedEvidenceTokens + b.reservedPromptAndEnvelopeTokens + b.reservedOutputTokens + b.reservedFormatRepairTokens);
  assert(b.estimatedTotalTokens <= b.maximumTotalTokens);
  assert(b.estimatedInputTokens <= b.maximumInputTokens);
  assert(b.estimatedEnumeratedOutputTokens > 0);
});

test("repetition pages exceed the former 256-word preference when the serialized output fits", () => {
  const { source, basis } = fixture(400, 100), pages = buildXmlPages(source, { basis });
  assert.equal(pages.length, 1);
  assert.equal(pages[0].input.contextBudget.editableUnitAddresses, 4);
  assert(fitsXmlPage(pages[0]));
  assert(fitsInitialXmlOutputPreference(pages[0]));
  assert(!Object.hasOwn(pages[0].input.limits, "maxWordCuts"));
});

test("local pages retain their existing editable-word preference", () => {
  const { source, basis } = fixture(400, 100, "local"), pages = buildXmlPages(source, { basis });
  assert.equal(pages.length, 2);
  assert(pages.every(p => p.input.contextBudget.editableWordAddresses <= p.input.limits.maxCuts));
  assert(pages.every(fitsInitialXmlOutputPreference));
});

test("one required association remains whole even when it exceeds the output preference", () => {
  const { source, basis } = fixture(800, 100, "local");
  const pages = buildXmlPages(source, { basis, associations: [[0, 5]] });
  assert.deepEqual(pages.map(p => [p.first, p.last]), [[0, 5], [6, 7]]);
  assert.equal(fitsInitialXmlOutputPreference(pages[0]), false);
  assert(pages.every(fitsXmlPage));
  assert.equal(pages[0].input.contextBudget.editableWordAddresses, 600);
});

test("one indivisible long sentence is not truncated to satisfy the preference", () => {
  const { source, basis } = fixture(600, 600);
  const pages = buildXmlPages(source, { basis });
  assert.equal(pages.length, 1);
  assert.equal(pages[0].input.contextBudget.editableUnitAddresses, 1);
  assert(fitsXmlPage(pages[0]));
  assert.equal(fitsInitialXmlOutputPreference(pages[0]), true);
  assert(!pages[0].input.sourceXml.includes("<word "));
  assert.equal((pages[0].input.sourceXml.match(/词/g)??[]).length,600);
});

test("terminal keeps the existing hard-budget paging rather than the initial word density", () => {
  const { source, basis } = fixture();
  const pages = buildXmlPages(source, { basis }), evidences = pages.map(p => emptyEvidence(p.input));
  const initial = { evidences, compiled: compileXmlPlans(source, pages, evidences) };
  const finals = buildXmlPages(source, { basis, initial });
  assert.equal(pages.length, 1);
  assert.equal(finals.length, 1);
  assert(!Object.hasOwn(finals[0].input.contextBudget, "estimatedEnumeratedOutputTokens"));
});

test("second-flow output density counts only actually editable words with stable original IDs", () => {
  const { source, basis } = fixture(700, 20, "local");
  basis.exclusions = [{ assetId: "asset", startMs: 0, endMs: 12000 }];
  const pages = buildXmlPages(source, { basis });
  assert.equal(pages.length, 1);
  assert.equal(pages[0].input.contextBudget.editableWordAddresses, 100);
  assert.deepEqual(pages[0].input.editableWords, ["w601", "w700"]);
  assert(!pages[0].input.sourceXml.includes("<word id=\"w600\"/>"));
  assert(pages[0].input.sourceXml.includes("<word id=\"w601\"/>"));
});

for (const [flow, count] of [["local", 9000]]) {
  test(`${flow}: more than 32 preferred pages falls back to the existing hard-budget partition`, () => {
    const { source, basis } = fixture(count, 100, flow);
    const pages = buildXmlPages(source, { basis });
    assert(pages.length <= 32);
    assert(pages.every(fitsXmlPage));
    assert(pages.some(p => !fitsInitialXmlOutputPreference(p)));
    assert.equal(pages.reduce((n, p) => n + p.input.contextBudget.editableWordAddresses, 0), count);
  });
}

test("old prepared evidence without the output-density envelope cannot enter the new input", () => {
  const { source, basis } = fixture(20), pages = buildXmlPages(source, { basis });
  const old = structuredClone(emptyEvidence(pages[0].input));
  delete old.input.contextBudget.editableWordAddresses;
  delete old.input.contextBudget.estimatedEnumeratedOutputTokens;
  assert.throws(() => compileXmlPlans(source, pages, [old]), /input or helper lineage mismatch/);
});

test("16000 words use 160 native sentence actions, not 16000 word actions",()=>{
  const {source,basis}=fixture(16000,100),pages=buildXmlPages(source,{basis});
  assert.equal(pages.length,1);assert(pages.every(fitsXmlPage));
  assert.equal(pages[0].input.contextBudget.editableUnitAddresses,160);
  assert(!Object.hasOwn(pages[0].input.contextBudget,"editableWordAddresses"));
});
