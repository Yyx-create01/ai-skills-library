import assert from "node:assert/strict";
import test from "node:test";
import { createXmlSource, renderSourceXml, retainedPauses, subtractIntervals } from "./semantic-fixture.mjs";
import { createXmlSource as createRawXmlSource } from "../lib/xml-source.mjs";
import { inspectLongSilences, inspectShortFragments, longSilencePolicy, shortFragmentPolicy } from "../lib/xml-short-fragments.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";

function source(gap = 20, speed = 1) {
  const words = [
    {text:"失败",startMs:0,endMs:1000},
    {text:"呃",startMs:1000+gap,endMs:1200+gap},
    {text:"信息完整",startMs:1300+gap,endMs:3300+gap},
  ];
  return createXmlSource({analysisId:"short-fragments",assets:[{assetId:"a",playback:{order:0,speed},
    ranges:[{startMs:0,endMs:3500+gap}],utterances:words.map((w,i)=>({...w,nativeSentence:{id:"native"+i,index:i,text:w.text,wordCount:1},words:[{...w,unitId:`u${i}`}]}))}]});
}
const intervals = entries => entries.map(({assetId,startMs,endMs})=>[assetId,startMs,endMs]);
const deletions = (s,gap) => [{assetId:"a",startMs:0,endMs:1000},{assetId:"a",startMs:1000+gap,endMs:1200+gap}];
function evidence(page, additions = {}, restorations = []) {
  const input = page.input, contract = flowContract(input.flow,input.stage);
  const {flow,stage,analysisId,baseSnapshotId,snapshotId,pageIndex,pageCount}=input;
  return {schema:"custom-agent.skill-model-evidence.v3",helperId:contract.helperId,input,
    result:{schema:contract.outputSchema,flow,stage,reviewComplete:true,
      ...(flow==="local"?{cuts:[],pauseCuts:[]}:{unitCuts:[]}),...additions,
      ...(stage==="final"?{restorations}: {})}};
}
const basisFor = (s,flow="local")=>({flow,flows:[flow],snapshotId:s.snapshotId,exclusions:[]});

for (const gap of [20,80,1999,2000,2001]) test(`wordless residue uses strict 2000ms bound: ${gap}`,()=>{
  const s=source(gap),result=inspectShortFragments(s,deletions(s,gap));
  assert.deepEqual(intervals(result.automaticEntries),gap<2000?[["a",1000,1000+gap]]:[]);
  assert(result.automaticEntries.every(e=>e.automaticRule===shortFragmentPolicy));
});

test("duration uses playback speed and instance addresses stay distinct",()=>{
  const fast=source(3000,2),slow=source(1500,0.5);
  assert.deepEqual(intervals(inspectShortFragments(fast,deletions(fast,3000)).automaticEntries),[["a",1000,4000]]);
  assert.deepEqual(inspectShortFragments(slow,deletions(slow,1500)).automaticEntries,[]);
  const other=structuredClone(fast.assets[0]);other.assetId="b";
  fast.assets.push(other);fast.words.push(...fast.words.map(w=>({...w,assetId:"b"})));
  assert(inspectShortFragments(fast,deletions(fast,3000)).automaticEntries.every(e=>e.assetId==="a"));
});

test("even a partial word or wordless read-only speech blocks automatic deletion",()=>{
  for(const kind of ["word","unknown"]){
    const s=source(),span={assetId:"a",startMs:1010,endMs:1030,id:"w99",row:1,text:"不"};
    if(kind==="word") s.words.push(span);else s.unknown.push(span);
    assert.deepEqual(inspectShortFragments(s,deletions(s,20)).automaticEntries,[]);
  }
});

test("untouched short silent source window is not a deletion residue",()=>{
  const s=source();s.assets[0].ranges.push({assetId:"a",startMs:9000,endMs:9500});
  assert.deepEqual(inspectShortFragments(s,[]).automaticEntries,[]);
  assert.deepEqual(intervals(inspectShortFragments(s,deletions(s,20)).automaticEntries),[["a",1000,1020]]);
});

for(const flow of ["local","repetition"]) test(`${flow}: derived gap is not a model decision and restoration recalculates it`,()=>{
  const s=source(),basis=basisFor(s,flow),pages=buildXmlPages(s,{basis});
  const additions=flow==="local"?{cuts:[{from:"w1",to:"w1",kind:"misspeak"},{from:"w2",to:"w2",kind:"filler"}]}
    :{unitCuts:[{from:"u1",to:"u1",kind:"abandoned"},{from:"u2",to:"u2",kind:"abandoned"}]};
  const evidences=[evidence(pages[0],additions)],initial={evidences,compiled:compileXmlPlans(s,pages,evidences)};
  assert.deepEqual(intervals(initial.compiled.exclusions),[["a",0,1220]]);
  const finals=buildXmlPages(s,{basis,initial});
  assert.deepEqual(finals[0].recoveryBlocks.map(b=>b.id),["d1","d2"]);
  const confirmed=compileXmlPlans(s,finals,[evidence(finals[0])]);
  assert.deepEqual(intervals(confirmed.exclusions),intervals(initial.compiled.exclusions));
  assert.equal(confirmed.finalReviewRestorations.length,0);
  const restored=compileXmlPlans(s,finals,[evidence(finals[0],{},[{id:"d1",reason:"broken_sentence"}])]);
  assert.deepEqual(intervals(restored.exclusions),[["a",1020,1220]]);
  assert.equal(restored.entries.filter(e=>e.automaticRule).length,0);
});

test("short spoken ranges are only XML cues, preserve text and remain whole across review pages",()=>{
  const s=source(20,2),basis=basisFor(s),pages=buildXmlPages(s,{basis});
  const evidences=[evidence(pages[0],{cuts:[{from:"w2",to:"w2",kind:"filler"}]})];
  const initial={evidences,compiled:compileXmlPlans(s,pages,evidences)};
  const finals=buildXmlPages(s,{basis,initial});
  assert(finals[0].input.retainedXml.includes("<short_fragment duration_ms=\"510\" from=\"w1\" to=\"w1\"/>"));
  assert(finals[0].input.retainedXml.includes("<short_fragment duration_ms=\"1150\" from=\"w3\" to=\"w3\"/>"));
  assert(finals[0].input.retainedXml.includes("<word id=\"w3\"/>信息完整"));
  assert(!finals[0].input.recoveryXml.includes("<short_fragment "));
  const out=compileXmlPlans(s,finals,[evidence(finals[0])]);
  assert.deepEqual(intervals(out.exclusions),[["a",1020,1220]]);
  assert.equal(renderSourceXml(s,finals[0],{exclusions:out.exclusions,pauses:retainedPauses(s,out.exclusions),preview:true,
    shortFragments:finals[0].shortFragments}),finals[0].input.retainedXml);
  const paged=buildXmlPages(s,{basis,initial,fits:page=>page.first===page.last});
  for(const page of paged) for(const context of page.input.retainedXml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)) assert(!/<short_fragment\b/.test(context[1]));
});

test("cross-sentence short hint cannot be split or expose foreign addresses",()=>{
  const s=source(20,3),basis=basisFor(s),pages=buildXmlPages(s,{basis});
  const evidences=[evidence(pages[0])],initial={evidences,compiled:compileXmlPlans(s,pages,evidences)};
  const finals=buildXmlPages(s,{basis,initial});
  assert(finals[0].input.retainedXml.includes('from="w1" to="w3"'));
  assert.throws(()=>buildXmlPages(s,{basis,initial,fits:page=>page.first===page.last}),/dependency group/);
  const restored=subtractIntervals(s.assets[0].ranges[0],initial.compiled.exclusions);
  assert.equal(restored.length,1);
});

test("pre-policy evidence is rejected instead of mixed into current input",()=>{
  const s=source(),pages=buildXmlPages(s,{basis:basisFor(s)}),old=evidence(pages[0]);
  old.input={...old.input};delete old.input.shortFragmentPolicy;
  assert.throws(()=>compileXmlPlans(s,pages,[old]),/lineage/);
});

function longSilenceSource({ leading = 0, internal = 0, trailing = 0, speed } = {}) {
  const firstStart = leading, firstEnd = firstStart + 100;
  const secondStart = firstEnd + internal, secondEnd = secondStart + 100;
  const endMs = secondEnd + trailing;
  const words = [
    { text: "前", startMs: firstStart, endMs: firstEnd, unitId: "first" },
    { text: "后", startMs: secondStart, endMs: secondEnd, unitId: "second" },
  ];
  return createRawXmlSource({ analysisId: "long-silence", assets: [{ assetId: "a",
    ...(speed ? { playback: { order: 0, speed } } : {}), ranges: [{ startMs: 0, endMs }],
    utterances: words.map((word, index) => ({ text: word.text, startMs: word.startMs, endMs: word.endMs,
      words: [word], nativeSentence: { id: `native-${index}`, index, text: word.text, wordCount: 1 } })) }] });
}

for (const [duration, removed] of [[1999, false], [2000, false], [2001, true]]) {
  for (const position of ["leading", "internal", "trailing"]) test(`final long silence uses strict threshold: ${position} ${duration}`, () => {
    const s = longSilenceSource({ [position]: duration });
    const result = inspectLongSilences(s, []).automaticEntries;
    assert.equal(result.length > 0, removed);
    assert(result.every(entry => entry.automaticRule === longSilencePolicy
      && entry.reason === "pause" && entry.playbackDurationMs === duration && entry.pauseId));
  });
}

test("final long silence uses playback duration but preserves exact source interval", () => {
  const over = longSilenceSource({ internal: 4002, speed: 2 });
  assert.deepEqual(inspectLongSilences(over, []).automaticEntries.map(entry => [entry.startMs, entry.endMs, entry.playbackDurationMs]),
    [[100, 4102, 2001]]);
  const exact = longSilenceSource({ internal: 4000, speed: 2 });
  assert.deepEqual(inspectLongSilences(exact, []).automaticEntries, []);
});

test("final long silence merges all retained source slices created by an earlier deletion", () => {
  const s = createRawXmlSource({ analysisId: "composite-long-silence", assets: [{ assetId: "a", ranges: [{ startMs: 0, endMs: 4000 }],
    utterances: [
      { text: "前", startMs: 0, endMs: 500, words: [{ text: "前", startMs: 0, endMs: 500, unitId: "first" }] },
      { text: "删", startMs: 1500, endMs: 2000, words: [{ text: "删", startMs: 1500, endMs: 2000, unitId: "deleted" }] },
      { text: "后", startMs: 3101, endMs: 4000, words: [{ text: "后", startMs: 3101, endMs: 4000, unitId: "last" }] },
    ] }] });
  const entries = inspectLongSilences(s, [{ assetId: "a", startMs: 1500, endMs: 2000 }]).automaticEntries;
  assert.deepEqual(entries.map(entry => [entry.startMs, entry.endMs]), [[500, 1500], [2000, 3101]]);
  assert.equal(new Set(entries.map(entry => entry.pauseId)).size, 1);
  assert(entries.every(entry => entry.playbackDurationMs === 2101));
});

test("final long silence protects readable wordless speech, words, disconnected instances and speechless assets", () => {
  const unknown = longSilenceSource({ internal: 2500 });
  unknown.unknown.push({ assetId: "a", startMs: 500, endMs: 700, text: "可读语音" });
  assert.deepEqual(inspectLongSilences(unknown, []).automaticEntries, []);
  const partial = longSilenceSource({ internal: 2500 });
  partial.words.push({ assetId: "a", startMs: 500, endMs: 700, text: "词" });
  assert.deepEqual(inspectLongSilences(partial, []).automaticEntries, []);

  const first = longSilenceSource({ trailing: 1100, speed: 1 });
  const second = longSilenceSource({ leading: 1100, speed: 1 });
  second.assets[0].assetId = "b"; second.assets[0].playback.order = 2;
  for (const collection of [second.words, second.unknown, second.gaps, second.pauses]) {
    for (const item of collection) {
      item.assetId = "b";
      for (const part of item.parts ?? []) part.assetId = "b";
    }
  }
  first.assets.push(...second.assets); first.rows.push(...second.rows); first.words.push(...second.words);
  first.gaps.push(...second.gaps); first.pauses.push(...second.pauses); first.unknown.push(...second.unknown);
  assert.deepEqual(inspectLongSilences(first, []).automaticEntries, []);

  const speechless = longSilenceSource({ internal: 2501 });
  speechless.words = []; speechless.unknown = [];
  assert.deepEqual(inspectLongSilences(speechless, []).automaticEntries, []);
});
