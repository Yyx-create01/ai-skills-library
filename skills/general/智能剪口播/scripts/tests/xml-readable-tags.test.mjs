import assert from "node:assert/strict";
import test from "node:test";
import { createXmlSource, renderSourceXml, retainedPauses } from "./semantic-fixture.mjs";
import { renderRepetitionXml } from "../lib/xml-repetition.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { canonicalDraftSyntax } from "../lib/draft-xml-syntax.mjs";

function fixture() {
  const texts = ["我", "A&B<word id=\"w999\"/>\r\n🙂", "完成"];
  const source = createXmlSource({ analysisId: "readable_xml_fixture", assets: [{
    assetId: "source", ranges: [{ startMs: 0, endMs: 3000 }],
    utterances: texts.map((text, index) => ({ text, nativeSentence: {id: "native"+index,index,text,wordCount:1}, speaker: "甲\"&乙", startMs: index * 1000 + 300,
      endMs: index * 1000 + 600, words: [{ unitId: `unit${index}`, text,
        startMs: index * 1000 + 300, endMs: index * 1000 + 600 }] })),
  }] });
  return { source, texts };
}

const decode = value => value.replace(/&(amp|lt|gt|quot|apos|#13);/g,
  (_, name) => ({ amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", "#13": "\r" })[name]);

test("readable tags preserve source text, exact addresses and valid nested XML", () => {
  const { source, texts } = fixture(), xml = renderSourceXml(source, { first: 0, last: 2 });
  assert(xml.startsWith('<transcript><asset id="a1"><sentence id="s1" speaker="甲&quot;&amp;乙">'));
  assert(xml.includes('<pause id="p1" duration_ms="300"/><word id="w1"/>我'));
  assert(xml.endsWith("</sentence></asset></transcript>"));
  assert(canonicalDraftSyntax(`<draft>${xml}</draft>`));
  assert.equal(decode(xml.replace(/<[^>]*>/g, "")), texts.join(""));
  assert.deepEqual([...xml.matchAll(/<word id="([^"]+)"\/>/g)].map(m => m[1]), source.words.map(w => w.id));
  assert(!/<\/?(?:t|a\d+|s\d+|w\d+|p\d+|j|r|u|d|k)(?:\s|\/|>)/.test(xml));
  assert(!renderRepetitionXml(source, { first: 0, last: 2 }).includes("<word id="));
});

test("readonly context has no executable IDs; unaddressable words are not manufactured", () => {
  const { source } = fixture(), xml = renderSourceXml(source, { first: 1, last: 1 });
  const contexts = [...xml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)];
  assert.equal(contexts.length, 2);
  for (const [, context] of contexts) assert(!/\bid=/.test(context));
  source.rows[1].words = [];
  const unknown = renderSourceXml(source, { first: 0, last: 2 });
  assert(unknown.includes("<unaddressable>"));
  assert(!unknown.includes('<word id="w2"/>'));
  assert(!unknown.includes('<sentence id="s2"'));
  assert(canonicalDraftSyntax(`<draft>${unknown}</draft>`));
});

test("deletions, partial pause duration and splice hints remain evidence, not new actions", () => {
  const { source } = fixture(), page = { first: 0, last: 2 };
  const parts = [{ assetId: "source", startMs: 300, endMs: 800 }];
  const xml = renderSourceXml(source, page, { deletionItems: [{ id: "d1", parts }] });
  assert(xml.includes('<deletion id="d1"><word id="w1"/>我</deletion>'));
  assert(xml.includes('duration_ms="700" deleted_ms="d1:200"'));
  const preview = renderSourceXml(source, page, { exclusions: parts, preview: true,
    pauses: retainedPauses(source, parts), shortFragments: [{ from: "w2", to: "w2", last: 1, playbackDurationMs: 300 }] });
  assert(preview.includes('<splice/><short_fragment duration_ms="300" from="w2" to="w2"/><word id="w2"/>'));
  assert(!preview.includes('<word id="w1"/>'));
  assert(canonicalDraftSyntax(`<draft>${xml}</draft>`));
  assert(canonicalDraftSyntax(`<draft>${preview}</draft>`));
});

for (const flow of ["repetition", "local"]) test(`${flow}: existing output addresses compile unchanged; old XML evidence is rejected`, () => {
  const { source } = fixture(), basis = { flow, flows: [flow], exclusions: [], snapshotId: source.snapshotId };
  const pages = buildXmlPages(source, { basis }), input = pages[0].input;
  const { stage, analysisId, baseSnapshotId, snapshotId, pageIndex, pageCount } = input;
  const contract = flowContract(flow, stage), evidence = { schema: "custom-agent.skill-model-evidence.v3",
    helperId: contract.helperId, input, result: { schema: contract.outputSchema, flow, stage, reviewComplete: true,
      ...(flow === "local" ? { cuts: [{ from: "w2", to: "w2", kind: "filler" }], pauseCuts: [] }
        : { unitCuts: [{ from: "u2", to: "u2", kind: "repeat" }] }) } };
  const out = compileXmlPlans(source, pages, [evidence]);
  assert.deepEqual(out.entries.filter(e => !e.automaticRule).map(({ assetId, startMs, endMs }) => ({ assetId, startMs, endMs })),
    [{ assetId: "source", startMs: 1300, endMs: 1600 }]);
  const old = structuredClone(evidence);
  old.input.sourceXml = old.input.sourceXml.replaceAll("<transcript>", "<t>").replaceAll("</transcript>", "</t>");
  assert.throws(() => compileXmlPlans(source, pages, [old]), /lineage mismatch/);
});
