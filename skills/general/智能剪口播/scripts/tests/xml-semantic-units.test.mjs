import { restoreAll, recoveryIds } from "./recovery-fixture.mjs";
import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import Ajv from "ajv";
import { createXmlSource, renderSourceXml, retainedPauses, touches } from "../lib/xml-source.mjs";
import { buildSemanticPages, compileSemanticUnits } from "../lib/xml-semantic-units.mjs";
import { semanticUnits, semanticCoverage } from "../lib/xml-semantic-catalog.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { semanticEvidence } from "./semantic-fixture.mjs";
import { canonicalDraftSyntax } from "../lib/draft-xml-syntax.mjs";

function fixture(adjust = () => {}) {
  const texts = [["这个", "条件", "很", "重要"], ["这个", "条件"], ["很", "重要", "还有", "例外"]];
  let time = 300, serial = 0;
  const utterances = texts.map((text, index) => {
    const startMs = time, words = text.map(text => {
      const startMs = time; time += 150;
      return { unitId: "source-" + (++serial), text, startMs, endMs: time };
    });
    const endMs = time; time += 600;
    return { text: text.join(""), startMs, endMs, words,
      nativeSentence: { id: "native-" + index, index, text: text.join(""), wordCount: words.length, startMs, endMs } };
  });
  const analysis = { analysisId: "semantic_unit_fixture", assets: [{ assetId: "source", ranges: [{ startMs: 0, endMs: time }], utterances }] };
  adjust(analysis);
  const source = createXmlSource(analysis), pages = buildSemanticPages(source, ["repetition", "local"]);
  const compile = (ranges, es = pages.map(page => semanticEvidence(page.input, ranges))) => compileSemanticUnits(source, pages, es);
  return { source, pages, compile };
}
const unit = (from, to = from) => ({ from, to });
const partition = [unit("w1", "w2"), unit("w3", "w4"), unit("w5", "w8"), unit("w9", "w10")];
const basis = source => ({ flow: "repetition", flows: ["repetition", "local"], exclusions: [], snapshotId: source.snapshotId });
function review(input, unitCuts = [], restorations = []) {
  const { flow, stage, analysisId, baseSnapshotId, snapshotId, pageIndex, pageCount } = input;
  const contract = flowContract(flow, stage);
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, input,
    result: { schema: contract.outputSchema, flow, stage, reviewComplete: true, unitCuts, ...(stage === "final" ? { restorations } : {}) } };
}

test("independent model can split one native sentence and merge others without rewriting any word", () => {
  const f = fixture(), before = structuredClone(f.source.words), xml = renderSourceXml(f.source, { first: 0, last: 2 }), snapshot = f.source.snapshotId;
  const groups = f.compile(partition);
  assert.deepEqual(groups.map(group => group.words.map(w => w.id)), [["w1", "w2"], ["w3", "w4"], ["w5", "w6", "w7", "w8"], ["w9", "w10"]]);
  assert.deepEqual(groups.map(group => group.id), ["u1", "u2", "u3", "u4"]);
  assert.deepEqual(f.source.words, before);
  assert.equal(renderSourceXml(f.source, { first: 0, last: 2 }), xml);
  assert.notEqual(f.source.snapshotId, snapshot);
  const input = buildXmlPages(f.source, { basis: basis(f.source) })[0].input;
  assert(input.sourceXml.includes('<unit id="u3" '));
  assert(!/<word\b|asr_s\d|<asr_sentence|<short_fragment|<pause[^>]*id=/.test(input.sourceXml));
  assert(!/editableWords|wordCount|editableWordAddresses/.test(JSON.stringify(input)));
});

test("organizer sees native provenance and complete original text with escaped anchors", () => {
  const f = fixture(a => { a.assets[0].utterances[0].words[0].text = 'A&<word id="fake"/>\r\n🙂'; });
  const input = f.pages[0].input;
  assert(input.sourceXml.includes('<asr_sentence id="asr_s1">'));
  assert(input.sourceXml.includes('A&amp;&lt;word id="fake"/&gt;&#13;\n🙂'));
  assert.equal([...input.sourceXml.matchAll(/<word id="w\d+">/g)].length, 10);
  assert(!/spokenDeletions|candidate|similarity|retake/.test(JSON.stringify(input)));
  const schema = JSON.parse(readFileSync(new URL("../../model/organize-semantic-units.schema.json", import.meta.url)));
  const validate = new Ajv({ strict: false }).compile(schema), e = semanticEvidence(input, partition);
  assert(validate(e.result)); assert(!validate({ ...e.result, cuts: [] }));
});

test("each pause contributes once to unit-level statistics, never interrupts the text", () => {
  const f = fixture(); f.compile(partition);
  const input = buildXmlPages(f.source, { basis: basis(f.source) })[0].input;
  assert(!input.sourceXml.includes('<pause '));
  assert.deepEqual([...input.sourceXml.matchAll(/(?:leading|trailing)_pause_ms="(\d+)"/g)].map(m => Number(m[1])), [300, 600, 600]);
  assert.equal([...input.sourceXml.matchAll(/internal_pause_total_ms="(\d+)"/g)].reduce((n,m)=>n+Number(m[1]),0),600);
  assert.equal([...input.sourceXml.matchAll(/internal_pause_count="(\d+)"/g)].reduce((n,m)=>n+Number(m[1]),0),1);
});

test("cutting a semantic suffix of an ASR sentence preserves its independent prefix", () => {
  const f = fixture(); f.compile(partition);
  const b = basis(f.source), pages = buildXmlPages(f.source, { basis: b });
  const evidences = [review(pages[0].input, [{ from: "u2", to: "u2", kind: "repeat" }])];
  const compiled = compileXmlPlans(f.source, pages, evidences), initial = { evidences, compiled };
  assert.deepEqual(compiled.entries.filter(e => !e.automaticRule).map(e => [e.startMs, e.endMs]), [[600, 900]]);
  assert(!compiled.exclusions.some(c => touches(f.source.words[0], c)));
  const finals = buildXmlPages(f.source, { basis: b, initial });
  assert(finals[0].input.retainedXml.includes('<unit id="u1" '));
  assert(!finals[0].input.retainedXml.includes('<unit id="u2"'));
  const intervalKeys = entries => entries.map(({ assetId, startMs, endMs }) => ({ assetId, startMs, endMs }));
  assert.deepEqual(intervalKeys(compileXmlPlans(f.source, finals, [review(finals[0].input)]).exclusions), intervalKeys(compiled.exclusions));
  assert.deepEqual(compileXmlPlans(f.source, finals, [review(finals[0].input, [], restoreAll(finals[0].input))]).exclusions, []);
  const replaced = compileXmlPlans(f.source, finals, [review(finals[0].input, [{ from: "u3", to: "u3", kind: "repeat" }], restoreAll(finals[0].input))]);
  assert(!replaced.exclusions.some(c => touches(f.source.words[2], c)));
  assert(replaced.exclusions.some(c => touches(f.source.words[4], c)));
  const pauses = retainedPauses(f.source, compiled.exclusions);
  assert(finals[0].input.retainedXml.includes('internal_pause_total_ms="600"'));
  assert(pauses.length > 0);
});

test("out-of-page repetition cuts are audited without blocking valid cuts or later paging", () => {
  for (const [invalid, reason] of [
    [{ from: "u2", to: "u2", kind: "repeat" }, "repetition_unit_outside_page"],
    [{ from: "u2", to: "u4", kind: "repeat" }, "repetition_unit_outside_page"],
    [{ from: "u999", to: "u999", kind: "repeat" }, "repetition_unit_unknown"],
    [{ from: "u5", to: "u4", kind: "repeat" }, "repetition_unit_reversed"],
  ]) {
    const f = fixture(); f.compile([unit("w1", "w2"), unit("w3", "w4"), unit("w5", "w6"), unit("w7", "w8"), unit("w9", "w10")]);
    const b = basis(f.source), pages = buildXmlPages(f.source, { basis: b, fits: page => page.last === page.first });
    assert.equal(pages.length, 3);
    const evidences = pages.map((page, index) => review(page.input,
      index === 2 ? [invalid, { from: "u4", to: "u4", kind: "repeat" }] : []));
    const original = structuredClone(evidences);
    const compiled = compileXmlPlans(f.source, pages, evidences);
    assert.deepEqual(compiled.dataFiltering.filter(item => item.reason === reason), [
      { flow: "repetition", stage: "initial", pageIndex: 2, itemIndex: 0, cut: invalid, reason, addedDeletionMs: 0 },
    ]);
    assert.deepEqual(compiled.entries.filter(entry => !entry.automaticRule).map(entry => entry.cut),
      [{ from: "w7", to: "w8", kind: "repeat" }]);
    assert.equal(compiled.actionCount, 1);
    assert.deepEqual(evidences, original, "filtering must not rewrite model evidence");
    const finals = buildXmlPages(f.source, { basis: b, initial: { evidences, compiled }, fits: page => page.last === page.first });
    assert.equal(finals.length, 3, "skipped cuts must not create a later page dependency");
  }
});

test("a foreign repetition cut does not hide an unsupported deletion kind", () => {
  const f = fixture(); f.compile(partition);
  const pages = buildXmlPages(f.source, { basis: basis(f.source) });
  assert.throws(() => compileXmlPlans(f.source, pages, [review(pages[0].input,
    [{ from: "u999", to: "u999", kind: "unsupported" }])]), /unsupported flow deletion type/);
});

for (const [name, ranges] of [
  ["omitted suffix", ["w9"]], ["empty partition", []],
  ["overlap", ["w5", "w5", "w10"]], ["reverse", ["w5", "w4", "w10"]],
  ["unknown", ["w999"]], ["foreign address kind", ["s1"]], ["rewritten text", ["这个条件"]],
]) test("organization rejects " + name + " without changing the source", () => {
  const f = fixture(), snapshot = f.source.snapshotId;
  assert.throws(() => f.compile(ranges));
  assert.equal(f.source.snapshotId, snapshot); assert.equal(f.source.semanticUnits, undefined);
});

test("missing page, old schema, incomplete output and altered snapshot cannot be used", () => {
  for (const change of [e => { e.result.schema = "studio.edit.speaker-cut.repetition-plan.v3"; },
    e => { e.result.organizationComplete = false; }, e => { delete e.result.unitEnds; },
    e => { e.result.snapshotId = "0".repeat(64); }, e => { e.helperId = "review_deletions"; }]) {
    const f = fixture(), e = semanticEvidence(f.pages[0].input, partition); change(e);
    assert.throws(() => f.compile(undefined, [e]));
  }
  const f = fixture(); assert.throws(() => f.compile(undefined, []), /every ordered page/);
  assert.throws(() => buildXmlPages(f.source, { basis: basis(f.source) }), /organization evidence/);
});

test("endpoint protocol cannot omit an interior prefix or gap through redundant start addresses", () => {
  const f = fixture(); f.compile(["w2", "w6", "w10"]);
  assert.deepEqual(semanticUnits(f.source).flatMap(group => group.words.map(word => word.id)), f.source.words.map(word => word.id));
  assert.deepEqual(semanticUnits(f.source).map(group => [group.words[0].id, group.words.at(-1).id]), [["w1", "w2"], ["w3", "w6"], ["w7", "w10"]]);
});

test("the experimental paired-range semantic protocol is explicitly rejected", () => {
  const f = fixture(), e = semanticEvidence(f.pages[0].input, partition);
  delete e.result.unitEnds; e.result.units = partition; e.result.schema = "studio.edit.speaker-cut.semantic-unit-plan.v1";
  assert.throws(() => f.compile(undefined, [e]), /fields/);
});

test("different valid partitions cannot reuse repetition review evidence", () => {
  const a = fixture(), b = fixture(); a.compile(partition); b.compile([unit("w1", "w4"), unit("w5", "w10")]);
  const p = buildXmlPages(a.source, { basis: basis(a.source) }), q = buildXmlPages(b.source, { basis: basis(b.source) });
  assert.throws(() => compileXmlPlans(b.source, q, [review(p[0].input)]), /lineage/);
});

test("wordless source stays readonly; a unit cannot cross it", () => {
  const f = fixture(a => { a.assets[0].utterances[1].words = []; });
  assert(f.pages[0].input.sourceXml.includes('<unaddressable>这个条件</unaddressable>'));
  assert.throws(() => f.compile([unit("w1", "w8")]), /unavailable/);
  f.compile([unit("w1", "w4"), unit("w5", "w8")]);
  assert.equal(semanticCoverage(f.source).status, "incomplete");
  assert(buildXmlPages(f.source, { basis: basis(f.source) })[0].input.sourceXml.includes("<readonly>"));
});

test("same source in two clip instances has independent words and units", () => {
  const f = fixture(a => {
    const second = structuredClone(a.assets[0]); second.assetId = "second-instance";
    for (const row of second.utterances) for (const word of row.words) word.unitId += "-second";
    a.assets.push(second);
  });
  assert.throws(() => f.compile([unit("w1", "w20")]), /cross-instance/);
  f.compile([unit("w1", "w10"), unit("w11", "w20")]);
  assert.deepEqual(semanticUnits(f.source).map(u => u.assetId), ["source", "second-instance"]);
});

test("organization pages preserve ASR and high-recall dependencies, coverage is owned once", () => {
  const f = fixture(), pages = buildSemanticPages(f.source, ["repetition"], [], p => p.last === p.first);
  assert.equal(pages.length, 3);
  assert(pages[1].input.sourceXml.includes("<readonly>"));
  assert.deepEqual(pages.flatMap(p => p.words.map(w => w.id)), f.source.words.map(w => w.id));
  const es = pages.map(p => semanticEvidence(p.input));
  es[0].result.unitEnds = ["w5"];
  assert.throws(() => compileSemanticUnits(f.source, pages, es), /foreign/);
  assert.throws(() => buildSemanticPages(f.source, ["repetition"], [[0, 1]], p => p.last === p.first), /dependency group/);
  compileSemanticUnits(f.source, pages, pages.map(p => semanticEvidence(p.input)));
  assert.equal(semanticUnits(f.source).length, 3);
});

test("semantic units spanning ASR rows remain atomic for repetition paging", () => {
  const f = fixture(); f.compile(partition);
  assert.throws(() => buildXmlPages(f.source, { basis: basis(f.source), fits: p => p.last === p.first }), /dependency group/);
});

test("the local-only route does not require semantic organization and uses the bound-input schema", () => {
  const f = fixture();
  const input = buildXmlPages(f.source, { basis: { ...basis(f.source), flow: "local", flows: ["local"] } })[0].input;
  assert.equal(input.schema, "studio.edit.speaker-cut.xml-review.v3");
  assert(input.sourceXml.includes('<word id="w1"/>')); assert(input.editableSentences);
  assert.throws(() => buildSemanticPages(f.source, ["local"]), /repetition route/);
});

test("each non-first page owns a complete range; context cannot contribute boundary addresses", () => {
  const f = fixture(), pages = buildSemanticPages(f.source, ["repetition"], [], p => p.last === p.first);
  const page = pages[1];
  assert.deepEqual(page.input.partitionRanges, [{ from: "w5", to: "w6" }]);
  assert(!Object.hasOwn(page.input, "editableWords"));
  assert(canonicalDraftSyntax(`<draft>${page.input.sourceXml}</draft>`));
  const editable = [...page.input.sourceXml.matchAll(/<editable>([\s\S]*?)<\/editable>/g)];
  assert.equal(editable.length, 1);
  assert.deepEqual([...editable[0][1].matchAll(/<word id="(w\d+)">/g)].map(m => m[1]), ["w5", "w6"]);
  const contexts = [...page.input.sourceXml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)];
  assert.equal(contexts.length, 2);
  assert(contexts.every(([, text]) => !/<word\b/.test(text)));
  const evidence = pages.map(p => semanticEvidence(p.input)), before = structuredClone(evidence), snapshot = f.source.snapshotId;
  evidence[1].result.unitEnds.unshift("w3");
  const invalid = structuredClone(evidence);
  assert.throws(() => compileSemanticUnits(f.source, pages, evidence), /Semantic page 1: foreign or unknown unit end "w3"; owned ranges.*w5.*w6/);
  assert.deepEqual(evidence, invalid); assert.equal(f.source.snapshotId, snapshot); assert.equal(f.source.semanticUnits, undefined);
  compileSemanticUnits(f.source, pages, before);
  assert.deepEqual(semanticUnits(f.source).flatMap(group => group.words.map(word => word.id)), f.source.words.map(word => word.id));
});

test("partition ranges describe execution barriers, not native sentences or pause thresholds", () => {
  const plain = fixture();
  assert.deepEqual(plain.pages[0].input.partitionRanges, [{ from: "w1", to: "w10" }]);
  assert.equal([...plain.pages[0].input.sourceXml.matchAll(/<editable>/g)].length, 1);
  assert.equal([...plain.pages[0].input.sourceXml.matchAll(/<asr_sentence\b/g)].length, 3);
  const unknown = fixture(a => { a.assets[0].utterances[1].words = []; });
  assert.deepEqual(unknown.pages[0].input.partitionRanges, [{ from: "w1", to: "w4" }, { from: "w5", to: "w8" }]);
  const windowed = fixture(a => {
    a.assets[0].ranges = [{ startMs: 0, endMs: 1000 }, { startMs: 1400, endMs: 3300 }];
  });
  assert.deepEqual(windowed.pages[0].input.partitionRanges, [{ from: "w1", to: "w4" }, { from: "w5", to: "w10" }]);
  assert.throws(() => windowed.compile(["w10"]), /unavailable/);
  windowed.compile(["w4", "w10"]);
  const instances = fixture(a => {
    const second = structuredClone(a.assets[0]); second.assetId = "second";
    second.utterances.forEach(row => row.words.forEach(word => { word.unitId += "-second"; }));
    a.assets.push(second);
  });
  assert.deepEqual(instances.pages[0].input.partitionRanges, [{ from: "w1", to: "w10" }, { from: "w11", to: "w20" }]);
  assert(canonicalDraftSyntax(`<draft>${instances.pages[0].input.sourceXml}</draft>`));
});

test("empty and single-word ranges remain valid; previous semantic protocol is rejected", () => {
  const empty = fixture(a => a.assets[0].utterances.forEach(row => { row.words = []; }));
  assert.deepEqual(empty.pages[0].input.partitionRanges, []);
  empty.compile([]); assert.equal(semanticCoverage(empty.source).status, "incomplete");
  const single = fixture(a => {
    a.assets[0].utterances = [a.assets[0].utterances[0]];
    a.assets[0].utterances[0].words = [a.assets[0].utterances[0].words[0]];
  });
  assert.deepEqual(single.pages[0].input.partitionRanges, [{ from: "w1", to: "w1" }]);
  single.compile(["w1"]);
  for (const version of [4, 5]) {
    const f = fixture(), e = semanticEvidence(f.pages[0].input, partition);
    e.result.schema = `studio.edit.speaker-cut.semantic-unit-plan.v${version}`;
    assert.throws(() => f.compile(undefined, [e]), /schema/);
    const old = semanticEvidence(f.pages[0].input, partition); old.input = structuredClone(old.input);
    old.input.schema = `studio.edit.speaker-cut.semantic-unit-input.v${version}`;
    assert.throws(() => f.compile(undefined, [old]), /lineage/);
  }
});

test("one exact leading empty boundary changes neither partition nor raw evidence, and is audited", () => {
  const clean = fixture(), filtered = fixture();
  const pagesFor = f => buildSemanticPages(f.source, ["repetition"], [], p => p.last === p.first);
  const cp = pagesFor(clean), fp = pagesFor(filtered);
  const evidence = fp.map(p => semanticEvidence(p.input, p.words.map(w => w.id)));
  evidence[1].result.unitEnds.unshift("w4");
  const raw = structuredClone(evidence), words = structuredClone(filtered.source.words);
  compileSemanticUnits(clean.source, cp, cp.map(p => semanticEvidence(p.input, p.words.map(w => w.id))));
  compileSemanticUnits(filtered.source, fp, evidence);
  assert.deepEqual(filtered.source.semanticUnits, clean.source.semanticUnits);
  assert.deepEqual(filtered.source.words, words);
  assert.deepEqual(evidence, raw);
  assert.equal(evidence[1].result.unitEnds.length, fp[1].input.limits.maxUnits + 1);
  assert.deepEqual(clean.source.semanticBoundaryFiltering, []);
  assert.deepEqual(filtered.source.semanticBoundaryFiltering, [{ policy: "leading-zero-coverage-boundary.v1",
    pageIndex: 1, itemIndex: 0, endpoint: "w4", firstOwnedWord: "w5", affectedWordCount: 0,
    reason: "zero_coverage_leading_boundary" }]);
  assert.notEqual(filtered.source.snapshotId, clean.source.snapshotId, "raw evidence remains part of snapshot identity");
  const p = buildXmlPages(clean.source, { basis: basis(clean.source) });
  const q = buildXmlPages(filtered.source, { basis: basis(filtered.source) });
  assert.throws(() => compileXmlPlans(filtered.source, q, [review(p[0].input)]), /lineage/);
});

for (const [name, ends] of [
  ["two leading sentinels", ["w4", "w4", "w6"]],
  ["interior sentinel", ["w5", "w4", "w6"]],
  ["missing final word after sentinel", ["w4", "w5"]],
  ["unknown endpoint after sentinel", ["w4", "w999"]],
  ["wrong preceding word", ["w3", "w6"]],
]) test("boundary filtering does not salvage " + name, () => {
  const f = fixture(), pages = buildSemanticPages(f.source, ["repetition"], [], p => p.last === p.first);
  const evidence = pages.map(p => semanticEvidence(p.input)); evidence[1].result.unitEnds = ends;
  const raw = structuredClone(evidence), snapshot = f.source.snapshotId;
  assert.throws(() => compileSemanticUnits(f.source, pages, evidence));
  assert.deepEqual(evidence, raw); assert.equal(f.source.snapshotId, snapshot);
  assert.equal(f.source.semanticUnits, undefined); assert.equal(f.source.semanticBoundaryFiltering, undefined);
});

test("the leading no-op rule cannot cross clip instances or apply to the first page", () => {
  const f = fixture(a => {
    const second = structuredClone(a.assets[0]); second.assetId = "second";
    second.utterances.forEach(row => row.words.forEach(word => { word.unitId += "-second"; }));
    a.assets.push(second);
  });
  const pages = buildSemanticPages(f.source, ["repetition"], [], p => p.last === p.first);
  for (const index of [0, 3]) {
    const evidence = pages.map(p => semanticEvidence(p.input));
    evidence[index].result.unitEnds.unshift(index === 0 ? "w0" : "w10");
    assert.throws(() => compileSemanticUnits(f.source, pages, evidence), /foreign/);
    assert.equal(f.source.semanticBoundaryFiltering, undefined);
  }
});
