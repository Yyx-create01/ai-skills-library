import { restoreAll } from "./recovery-fixture.mjs";
import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { parseSelectionDslCalls } from "./selection-dsl-fixture.mjs";
import { analysisResult, deletionValidationResult, retainedReviewResult, finalizeResult, nativeSentenceRows } from "../lib/cleanup.mjs";
import { createXmlSource, renderSourceXml, retainedPauses, escapeXml, subtractIntervals, digest } from "./semantic-fixture.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract, flowContracts, requireFlows } from "../lib/xml-flow-contract.mjs";
import { createRecoveryBlocks } from "../lib/xml-final-review.mjs";
import { estimateEvidenceTokens } from "../lib/deletion-review-budget.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { testSemanticEvidence } from "./semantic-fixture.mjs";

function evidence(input, cuts = [], pauseCuts = []) {
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: flowContract(input.flow, input.stage).helperId, input,
    result: { schema: flowContract(input.flow, input.stage).outputSchema, flow: input.flow, stage: input.stage, reviewComplete: true,
      // These recovery fixtures explicitly restore every initial block, then
      // state their final ranges as additions. Production has no such default.
      ...(input.stage === "final" ? { restorations: restoreAll(input) } : {}),
      ...(input.flow === "repetition" ? { unitCuts: cuts } : { cuts, pauseCuts }) } };
}

function fixture(flow = "local") {
  const segments = [
    { text: "完整讲法", startMs: 100, endMs: 600, words: [{ text: "完整", startMs: 100, endMs: 300 }, { text: "讲法", startMs: 300, endMs: 600 }] },
    { text: "完整讲法", startMs: 1000, endMs: 1500, words: [{ text: "完整", startMs: 1000, endMs: 1200 }, { text: "讲法", startMs: 1200, endMs: 1500 }] },
    { text: "呃检查", startMs: 1800, endMs: 2300, words: [{ text: "呃", startMs: 1800, endMs: 1900 }, { text: "检查", startMs: 2000, endMs: 2300 }] },
  ];
  segments.forEach((segment,index)=>{segment.nativeSentence={id:"native"+index,index,text:segment.text,wordCount:segment.words.length};});
  const transcript = { schema: "custom-agent.media-index.transcript.v1", assetId: "fixture", durationMs: 5000, segments };
  const input = analysisResult([transcript]);
  const high = { schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", input,
    result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline", pauseDeletions: [], spokenDeletions: [] } };
  const options = { flow, flows: [flow], nativeSentenceRows: nativeSentenceRows([transcript]) };
  const prefix = [high, ...(flow === "repetition" ? testSemanticEvidence([high], options) : [])];
  const page = deletionValidationResult(prefix, 0, options), initial = evidence(page);
  const terminal = (cuts = [], pauses = []) => evidence(retainedReviewResult([...prefix, initial], 0, options), cuts, pauses);
  return { high, prefix, page, initial, terminal, segments, options };
}

function twoFlows() {
  const f = fixture(), flows = ["repetition", "local"], refs = [...f.prefix, ...testSemanticEvidence([f.high], { ...f.options, flows })];
  const step = (flow, stage, cuts = [], pauses = []) => {
    const prepare = stage === "initial" ? deletionValidationResult : retainedReviewResult;
    const e = evidence(prepare(refs, 0, { ...f.options, flow, flows }), cuts, pauses);
    refs.push(e); return e;
  };
  return { ...f, refs, flows, step, finish: () => finalizeResult(refs, { ...f.options, flows }) };
}
const ranges = rows => rows.map(x => [x.startMs, x.endMs]);
const cut = (from, to = from, kind = "misspeak") => ({ from, to, kind });

function sourceFixture() {
  const f = fixture();
  const analysis = { analysisId: f.page.analysisId, assets: [{ assetId: "fixture", ranges: [{ startMs: 0, endMs: 5000 }],
    utterances: f.segments.map((u, i) => ({ ...u, words: u.words.map((w, j) => ({ ...w, unitId: "u"+i+"w"+j })) })) }] };
  const source = createXmlSource(analysis);
  const basis = { flow: "local", flows: ["local"], exclusions: [], snapshotId: source.snapshotId };
  const pages = buildXmlPages(source, { basis });
  const compile = (cuts = [], pauses = []) => compileXmlPlans(source, pages, [evidence(pages[0].input, cuts, pauses)]);
  return { source, basis, pages, compile, analysis };
}

test("empty high recall still exposes full XML, not candidate tables", () => {
  const f = fixture();
  assert.equal(f.page.pageCount, 1);
  assert(f.page.sourceXml.includes("<word id=\"w5\"/>呃<word id=\"w6\"/>检查"));
  assert(!JSON.stringify(f.page).includes("proposals"));
  assert.deepEqual(ranges(finalizeResult([...f.prefix, f.initial, f.terminal([cut("w5")])],f.options).exclusionLedger), [[1800, 1900]]);
});

test("repeated preparation preserves the frozen source window without implicit trimming", () => {
  const f = fixture(), frozen = JSON.stringify(f.high);
  assert.deepEqual(deletionValidationResult([f.high], 0, f.options), f.page);
  assert.deepEqual(f.terminal(), f.terminal());
  assert.equal(JSON.stringify(f.high), frozen);
  const final = finalizeResult([...f.prefix, f.initial, f.terminal()],f.options);
  assert.equal(final.outputDurationMs, 5000);
  assert.deepEqual(final.exclusionLedger, []);
  assert.deepEqual(final.automaticCleanup, []);
});

test("only finalize applies the frozen automatic long-silence policy without increasing model actions", () => {
  const f = fixture(), refs = [...f.prefix, f.initial, f.terminal()];
  assert(!f.page.sourceXml.includes("wordless-final-silence"));
  assert(!f.terminal().input.retainedXml.includes("wordless-final-silence"));
  const legacy = finalizeResult(refs, f.options);
  const controlled = finalizeResult(refs, { ...f.options, longSilencePolicy: "query_controlled" });
  assert.deepEqual(controlled, legacy);
  const automatic = finalizeResult(refs, { ...f.options, longSilencePolicy: "auto_remove_over_2000" });
  assert.deepEqual(ranges(automatic.automaticCleanup), [[2300, 5000]]);
  assert.equal(automatic.automaticCleanup[0].automaticRule, "wordless-final-silence-gt-2000ms.v1");
  assert.match(automatic.automaticCleanup[0].pauseId, /^p\d+$/u);
  assert.equal(automatic.automaticCleanup[0].playbackDurationMs, 2700);
  assert.equal(automatic.appliedDeletionCount, legacy.appliedDeletionCount);
  assert.deepEqual(automatic.decisions.filter(item => item.automaticRule), automatic.automaticCleanup);
});

test("four stages use four independent contracts and a frozen second-flow base", () => {
  const f = twoFlows();
  const a = f.step("repetition", "initial", [cut("u1", "u1", "repeat")]);
  const b = f.step("repetition", "final", [cut("u1", "u1", "repeat")]);
  const c = f.step("local", "initial", [cut("w5")]);
  const d = f.step("local", "final", [cut("w5")]);
  assert.equal(new Set([a,b,c,d].map(e => e.helperId)).size, 4);
  for (const e of [c,d]) {
    assert(!(e.input.sourceXml ?? e.input.recoveryXml).includes("<word id=\"w1\"/>"));
    assert((e.input.sourceXml ?? e.input.recoveryXml).includes("<word id=\"w3\"/>完整"));
    assert((e.input.sourceXml ?? e.input.recoveryXml).includes("<splice/>"));
  }
  assert(!d.input.retainedXml.includes("<word id=\"w5\"/>"));
  assert(!Object.hasOwn(d.input, "initialPlan"));
  assert(d.input.recoveryXml.includes("<deletion id=\"d1\"><word id=\"w5\"/>呃</deletion>"));
  assert.notEqual(c.input.baseSnapshotId, a.input.baseSnapshotId);
  assert.equal(c.input.baseSnapshotId, d.input.baseSnapshotId);
  assert.deepEqual(ranges(f.finish().exclusionLedger), [[0,600],[1800,1900]]);
});

test("exceptional recovery changes only its own initial and never restores a prior flow", () => {
  const f = twoFlows();
  f.step("repetition","initial",[cut("u1","u2","retake")]);
  f.step("repetition","final",[cut("u1","u1","repeat")]);
  const local = f.step("local","initial",[cut("w5")]);
  assert(local.input.sourceXml.includes("<word id=\"w3\"/>"));
  f.step("local","final");
  assert.deepEqual(ranges(f.finish().exclusionLedger), [[0,600]]);
});

test("second flow audits partly absent endpoints and cannot change an earlier base snapshot", () => {
  const f = twoFlows();
  f.step("repetition","initial");
  f.step("repetition","final",[cut("u2","u2","repeat")]);
  f.step("local","initial",[cut("w3", "w5")]);
  const end = f.step("local","final");
  assert.equal(f.finish().dataFiltering.find(item=>item.cut?.from==="w3")?.reason,"local_word_unavailable");
  end.input = { ...end.input, baseSnapshotId: "a".repeat(64) };
  assert.throws(f.finish, /lineage/);
});

test("fully covered prior-flow deletions are logged no-ops, never new deletions", () => {
  const f = twoFlows();
  f.step("repetition","initial");
  f.step("repetition","final",[cut("u2","u2","repeat")]);
  f.step("local","initial",[cut("w3")]);
  f.step("local","final",[cut("w3"),cut("w5")]);
  const result=f.finish();
  assert.deepEqual(ranges(result.exclusionLedger),[[1000,1900]]);
  assert.deepEqual(ranges(result.automaticCleanup),[[1500,1800]]);
  assert.equal(result.appliedDeletionCount,2);
  assert.deepEqual(result.dataFiltering.map(x=>[x.stage,x.cut.from,x.reason,x.addedDeletionMs]),[
    ["initial","w3","already_deleted_by_previous_flow",0],["final","w3","already_deleted_by_previous_flow",0]]);
});

test("cross-cut local ranges compile into exact remaining source slices", () => {
  const f = twoFlows();
  f.step("repetition","initial");
  f.step("repetition","final",[cut("u2","u2","repeat")]);
  const e = f.step("local","initial",[cut("w2","w5")]);
  const end = f.step("local","final",[cut("w2","w5")]);
  assert(!end.input.retainedXml.includes("<word id=\"w2\"/>"));
  assert(!end.input.retainedXml.includes("<word id=\"w5\"/>"));
  const { source } = sourceFixture();
  const pages = buildXmlPages(source, { basis: { flow:"local", flows:["local"],
    exclusions:[{assetId:"fixture",startMs:1000,endMs:1500}],snapshotId:digest("base") } });
  assert.deepEqual(ranges(compileXmlPlans(source,pages,[evidence(pages[0].input,e.result.cuts)]).exclusions),[[300,1000],[1500,1900]]);
  assert.deepEqual(ranges(f.finish().exclusionLedger),[[300,1900]]);
});

test("both single-flow routes complete without phantom pages", () => {
  for (const flow of ["repetition","local"]) {
    const f = fixture(flow);
    assert.equal(finalizeResult([...f.prefix,f.initial,f.terminal()],f.options).appliedDeletionCount,0);
  }
});
test("missing second flow is not interpreted as all-keep", () => {
  const f = twoFlows(); f.step("repetition","initial"); f.step("repetition","final");
  assert.throws(f.finish,/every ordered/);
});
test("flow route is explicit, ordered, and immutable", () => {
  for(const value of [undefined,[],["local","repetition"],["local","local"],["unknown"]]) assert.throws(()=>requireFlows(value),/route/);
  const f = twoFlows(); f.step("repetition","initial");
  assert.throws(()=>retainedReviewResult(f.refs,0,{flow:"repetition",flows:["repetition"]}),/lineage/);
});

test("cross-sentence model ranges stay exact; only short wordless residue may join separate cuts", () => {
  const {compile}=sourceFixture();
  assert.deepEqual(ranges(compile([cut("w2","w3")]).exclusions),[[300,1200]]);
  const result=compile([cut("w1","w2"),cut("w3","w4")]);
  assert.deepEqual(ranges(result.entries.filter(entry=>!entry.automaticRule)),[[100,600],[1000,1500]]);
  assert.deepEqual(ranges(result.entries.filter(entry=>entry.automaticRule)),[[0,100],[600,1000]]);
  assert.deepEqual(ranges(result.exclusions),[[0,1500]]);
});

test("overlapping word and duplicate pause actions preserve the exact union", () => {
  const {compile}=sourceFixture();
  const out=compile([cut("w2","w3")],["p1","p1"]);
  assert.deepEqual(ranges(out.exclusions),[[300,1200]]); assert.equal(out.entries.length,3);
});
test("nested and duplicate model cuts are not rejected or expanded", () => {
  const {compile}=sourceFixture(),cuts=[cut("w1","w2"),cut("w1"),cut("w2","w3")];
  for(const plan of [cuts,[...cuts].reverse(),[...cuts,cuts[0]]]) {
    const result=compile(plan);
    assert.deepEqual(ranges(result.exclusions),[[0,1200]]);
    assert.equal(result.entries.filter(entry=>!entry.automaticRule).length,plan.length);
    assert.deepEqual(ranges(result.entries.filter(entry=>entry.automaticRule)),[[0,100]]);
  }
});

test("local review rejects enumerating every word as a filler and reports exact output limits", () => {
  const make=count=>{
    const words=Array.from({length:count},(_,index)=>({text:`词${index+1}`,unitId:`source-word-${index+1}`,startMs:index*400,endMs:index*400+300}));
    const analysis={analysisId:`sparse-local-decisions-${count}`,assets:[{assetId:"s",ranges:[{startMs:0,endMs:count*400}],
      utterances:[{text:words.map(word=>word.text).join(""),nativeSentence:{id:"native-1",index:0,text:"完整陈述",wordCount:words.length},startMs:0,endMs:count*400-100,words}]}]};
    const source=createXmlSource(analysis),basis={flow:"local",flows:["local"],exclusions:[],snapshotId:source.snapshotId};
    const pages=buildXmlPages(source,{basis});return{source,pages,page:pages[0]};
  };
  const {source,pages,page}=make(10),allFillers=source.words.map(word=>cut(word.id,word.id,"filler"));
  assert.throws(()=>compileXmlPlans(source,pages,[evidence(page.input,allFillers)]),
    /local_review_enumerates_every_word_as_filler:pageIndex=0:editableWords=10:fillerSingletons=10/);

  const short=make(7),shortFillers=short.source.words.map(word=>cut(word.id,word.id,"filler"));
  assert.doesNotThrow(()=>compileXmlPlans(short.source,short.pages,[evidence(short.page.input,shortFillers)]));

  const tooMany=[...Array(page.input.limits.maxCuts+1)].map(()=>cut("w1"));
  assert.throws(()=>compileXmlPlans(source,pages,[evidence(page.input,tooMany)]),
    new RegExp(`XML edit cut output limit exceeded: pageIndex=0:actualCuts=${tooMany.length}:maxCuts=${page.input.limits.maxCuts}`));
});

for(const [name,action,reason] of [
  ["unknown word",cut("w999"),"local_word_unknown"],
  ["reversed words",cut("w3","w1"),"local_word_reversed"],
]) test(name+" is audited and filtered",()=>{
  const result=sourceFixture().compile([action]);
  assert.equal(result.dataFiltering[0]?.reason,reason);assert.equal(result.dataFiltering[0]?.addedDeletionMs,0);
  assert.equal(result.actionCount,0);
});
for(const [name,action,error] of [
  ["wrong flow kind",cut("u1","s1","repeat"),/flow deletion/],
  ["removed kept field",{...cut("w1"),kept:[["w1","w2"]]},/fields/],
]) test(name,()=>assert.throws(()=>sourceFixture().compile([action]),error));
test("unknown pause is audited and filtered",()=>{
  const result=sourceFixture().compile([],["p999"]);
  assert.equal(result.dataFiltering[0]?.reason,"local_pause_outside_page_or_unknown");
  assert.equal(result.dataFiltering[0]?.pauseId,"p999");assert.equal(result.actionCount,0);
});

for(const field of ["schema","flow","stage","reviewComplete","cuts","pauseCuts"]) {
  test("missing "+field+" is not all-keep",()=>{
    const f=fixture(); delete f.initial.result[field]; assert.throws(()=>f.terminal());
  });
}
for(const field of ["analysisId","baseSnapshotId","snapshotId","pageIndex","pageCount"]) {
  test("request identity " + field + " is bound to input, never copied from output",()=>{
    const f=fixture();
    assert(!Object.hasOwn(f.initial.result,field));
    f.initial.input={...f.initial.input,[field]:"forged"};
    assert.throws(()=>f.terminal(),/lineage/);
  });
}
test("old protocol, wrong helper, changed input and shuffled refs are rejected",()=>{
  const f=fixture(), old=structuredClone(f.initial); old.result.schema="studio.edit.speaker-cut.xml-initial-plan.v1";
  assert.throws(()=>retainedReviewResult([...f.prefix,old],0,f.options),/old/);
  const wrong=structuredClone(f.initial);wrong.helperId="validate_deletions";
  assert.throws(()=>retainedReviewResult([...f.prefix,wrong],0,f.options),/helper lineage/);
  const changed=structuredClone(f.initial);changed.input.sourceXml+=" ";
  assert.throws(()=>retainedReviewResult([...f.prefix,changed],0,f.options),/lineage/);
  assert.throws(()=>retainedReviewResult([f.initial,f.high],0,f.options),/out-of-order/);
  assert.throws(()=>finalizeResult([...f.prefix,f.initial],f.options),/every ordered/);
});
test("Query mismatch cannot reuse a same-source plan",()=>{
  const f=fixture();f.high.query="剪口播";f.initial.query="只删停顿";
  assert.throws(()=>f.terminal(),/unchanged original Query/);
});

test("XML mixed-language text is escaped losslessly",()=>{
  const {analysis}=sourceFixture();const text='A&B<词>\r\n"🙂';
  analysis.assets[0].utterances[0].words[0].text=text;
  const source=createXmlSource(analysis);
  assert(renderSourceXml(source,{first:0,last:2}).includes("<word id=\"w1\"/>A&amp;B&lt;词&gt;&#13;\n\"🙂"));
  assert.equal(source.words[0].text,text);
  assert.throws(()=>escapeXml("a\u0000b"),/unsupported/);
});
test("wordless speech stays read-only and cannot be crossed",()=>{
  const {analysis,basis}=sourceFixture();
  analysis.assets[0].utterances.splice(1,0,{text:"未知正文",startMs:700,endMs:900,words:[]});
  const source=createXmlSource(analysis),pages=buildXmlPages(source,{basis});
  assert(pages[0].input.sourceXml.includes("<unaddressable>未知正文</unaddressable>"));
  assert.throws(()=>compileXmlPlans(source,pages,[evidence(pages[0].input,[cut("w2","w3")])]),/unavailable/);
});
test("empty source and wordless speech lacking text fail explicitly",()=>{
  const {analysis}=sourceFixture();
  assert.throws(()=>createXmlSource({...analysis,assets:[]}),/empty/);
  analysis.assets[0].utterances[0].words=[];analysis.assets[0].utterances[0].text="";
  assert.throws(()=>createXmlSource(analysis),/original wordless speech text/);
});
test("overlapping word time cannot cut an unselected neighbor",()=>{
  const {analysis,basis}=sourceFixture();analysis.assets[0].utterances[0].words[1].startMs=250;
  const source=createXmlSource(analysis),pages=buildXmlPages(source,{basis});
  assert.throws(()=>compileXmlPlans(source,pages,[evidence(pages[0].input,[cut("w1")])]),/unselected word/);
});
test("cross-asset word deletion is audited and filtered",()=>{
  const {analysis,basis}=sourceFixture();const second=structuredClone(analysis.assets[0]);second.assetId="other";
  second.utterances.forEach(u=>u.words.forEach(w=>w.unitId+="other"));analysis.assets.push(second);
  const source=createXmlSource(analysis),pages=buildXmlPages(source,{basis});
  const result=compileXmlPlans(source,pages,[evidence(pages[0].input,[cut("w6","w7")])]);
  assert.equal(result.dataFiltering[0]?.reason,"local_word_cross_asset");assert.equal(result.actionCount,0);
});

test("actual pause sums only remaining silence, not deleted speech",()=>{
  const {source,compile}=sourceFixture(),result=compile([cut("w3","w4")]);
  const pauses=retainedPauses(source,result.exclusions),p=pauses.find(p=>p.parts.length===2);
  assert.deepEqual(ranges(p.parts),[[600,1000],[1500,1800]]);
  const xml=renderSourceXml(source,{first:0,last:2},{exclusions:result.exclusions,pauses,preview:true});
  assert(xml.includes('duration_ms="700"'));assert(xml.includes("<splice/>"));assert(!xml.includes("<word id=\"w3\"/>"));
});
test("composite pauses keep unique IDs across initial, final and base views",()=>{
  const {source,compile}=sourceFixture();
  const base=compile([cut("w3","w4")]).exclusions,basePauses=retainedPauses(source,base);
  const next=retainedPauses(source,[...base,...compile([cut("w5")]).exclusions],basePauses);
  const catalog=[...new Map([...basePauses,...next].map(p=>[p.id,p])).values()];
  for(const p of next) {
    const prior=basePauses.find(x=>x.id===p.id);
    if(prior)assert.deepEqual(prior.parts,p.parts);
  }
  assert.equal(catalog.length,new Set(catalog.map(p=>p.id)).size);
});
test("terminal compound pause remains exact when this flow restores speech",()=>{
  const {source,basis,pages,compile}=sourceFixture();
  const initial={evidences:[evidence(pages[0].input,[cut("w3","w4")])],compiled:compile([cut("w3","w4")])};
  const finalPages=buildXmlPages(source,{basis,initial});
  const p=finalPages[0].pauses.find(p=>p.parts.length===2);
  const result=compileXmlPlans(source,finalPages,[evidence(finalPages[0].input,[],[p.id])]);
  assert.deepEqual(ranges(result.exclusions),[[600,1000],[1500,1800]]);
});
test("flow-transition composite pause cannot be split between ownership pages",()=>{
  const {source,basis,compile}=sourceFixture();basis.exclusions=compile([cut("w3","w4")]).exclusions;
  assert.throws(()=>buildXmlPages(source,{basis,fits:p=>p.last-p.first<1}),/dependency group/);
});
test("sentence pages have unique ownership and readonly context",()=>{
  const {source,basis}=sourceFixture(),pages=buildXmlPages(source,{basis,fits:p=>p.last-p.first<1});
  assert.equal(pages.length,3);assert(pages[0].input.sourceXml.includes("<readonly><sentence>"));
  for (const context of pages[0].input.sourceXml.matchAll(/<readonly>([\s\S]*?)<\/readonly>/g)) assert(!/<(?:sentence|word|pause)\b[^>]*\bid=/.test(context[1]));
  assert(pages[1].input.limits.maxPauseCuts>0);
  const foreignPause=pages[2].pauses.find(p=>!pages[1].pauses.some(owned=>owned.id===p.id));assert(foreignPause);
  const es=pages.map(p=>evidence(p.input));es[0].result.cuts=[cut("w1","w3"),cut("w1")];
  es[1].result.pauseCuts=[foreignPause.id];
  const compiled=compileXmlPlans(source,pages,es);
  assert.deepEqual(compiled.dataFiltering.map(item=>item.reason),
    ["local_word_outside_page","local_pause_outside_page_or_unknown"]);
  assert.equal(compiled.actionCount,1,"valid page-owned deletion must still compile");
  const finals=buildXmlPages(source,{basis,initial:{evidences:es,compiled},fits:p=>p.last-p.first<1});
  assert.equal(finals.length,3,"a filtered deletion must not create a final-page dependency");
});
test("dependency hull stays atomic, oversized groups fail without truncation",()=>{
  const {source,basis}=sourceFixture();
  assert.deepEqual(buildXmlPages(source,{basis,associations:[[0,1]],fits:p=>p.last-p.first<2}).map(p=>[p.first,p.last]),[[0,1],[2,2]]);
  assert.throws(()=>buildXmlPages(source,{basis,associations:[[0,2]],fits:p=>p.last-p.first<2}),/dependency group/);
});
test("budget covers serialized input, prompt, output and one repair without proof reservation",()=>{
  const input=fixture().page,b=input.contextBudget;
  assert(b.estimatedEvidenceTokens>=estimateEvidenceTokens(input));
  assert.equal(b.estimatedTotalTokens,b.estimatedEvidenceTokens+b.reservedPromptAndEnvelopeTokens+b.reservedOutputTokens+b.reservedFormatRepairTokens);
  assert(b.estimatedTotalTokens<=250000);assert(b.reservedOutputTokens<=32768);
  assert(!Object.hasOwn(input.limits,"maxKeptRanges"));
});
test("all 64 masks preserve every unselected word and remove only isolated short wordless gaps",()=>{
  const {source,compile}=sourceFixture();
  for(let mask=0;mask<64;mask++){
    const result=compile(source.words.filter((_,i)=>mask&(1<<i)).map(w=>cut(w.id)));
    for(const w of source.words)assert.equal(subtractIntervals(w,result.exclusions).length===0,Boolean(mask&(1<<w.index)));
    for(const g of source.gaps){
      const left=source.words.find(w=>w.endMs===g.startMs),right=source.words.find(w=>w.startMs===g.endMs);
      const isolated=(!left||Boolean(mask&(1<<left.index)))&&(!right||Boolean(mask&(1<<right.index)));
      const deleted=isolated&&Boolean(left||right)&&g.endMs-g.startMs<2000;
      assert.deepEqual(subtractIntervals(g,result.exclusions),deleted?[]:[g],`mask=${mask} gap=${g.startMs}..${g.endMs}`);
    }
  }
});
test("deletion markers preserve the full source and describe every exact preview mask",()=>{
  const {source,compile}=sourceFixture();
  const page={first:0,last:2},plain=renderSourceXml(source,page);
  for(let mask=0;mask<64;mask++){
    const selected=source.words.filter((_,i)=>mask&(1<<i));
    const compiled=compile(selected.map(w=>cut(w.id))),exclusions=compiled.exclusions;
    const marked=renderSourceXml(source,page,{deletionItems:createRecoveryBlocks(source,compiled)});
    assert.equal(marked.replaceAll(/<deletion id="d\d+">/g,"").replaceAll("</deletion>",""),plain);
    const markedIds=[...marked.matchAll(/<deletion id="d\d+">([\s\S]*?)<\/deletion>/g)].flatMap(m=>[...m[1].matchAll(/<word id="(w\d+)"\/>/g)].map(x=>x[1]));
    assert.deepEqual(markedIds,selected.map(w=>w.id));
    const preview=renderSourceXml(source,page,{exclusions,pauses:retainedPauses(source,exclusions),preview:true});
    assert.deepEqual([...preview.matchAll(/<word id="(w\d+)"\/>/g)].map(m=>m[1]),source.words.filter(w=>!selected.includes(w)).map(w=>w.id));
    assert(!preview.includes("<deletion>"));
  }
});
test("a composite pause is marked deleted only when every source slice is deleted",()=>{
  const {source,compile}=sourceFixture(),base=compile([cut("w3","w4")]).exclusions;
  const pauses=retainedPauses(source,base),pause=pauses.find(p=>p.parts.length===2),page={first:0,last:2};
  const full=renderSourceXml(source,page,{exclusions:base,pauses,deletionItems:[{id:"d1",parts:pause.parts}]});
  const partial=renderSourceXml(source,page,{exclusions:base,pauses,deletionItems:[{id:"d1",parts:[pause.parts[0]]}]});
  assert(full.includes(`<deletion id="d1"><pause id="${pause.id}" duration_ms="700"/></deletion>`));
  assert(partial.includes(`<pause id="${pause.id}" duration_ms="700" deleted_ms="d1:400"/>`));
  assert.equal(full.replaceAll("<deletion id=\"d1\">","").replaceAll("</deletion>",""),partial.replace(' deleted_ms="d1:400"',""));
});
test("deleting all spoken words has no semantic business gate",()=>{
  const f=fixture("repetition"),result=finalizeResult([...f.prefix,f.initial,f.terminal([cut("u1","u3","abandoned")])],f.options);
  assert.deepEqual(ranges(result.exclusionLedger),[[0,2300]]);assert.equal(result.outputDurationMs,2700);
});
test("merged ledger has original text and canonical reasons",()=>{
  const f=fixture(),result=finalizeResult([...f.prefix,f.initial,f.terminal([cut("w1"),cut("w2","w2","filler")])],f.options);
  assert.equal(result.exclusionLedger[0].evidenceWords,"完整讲法");
  assert.equal(result.exclusionLedger[0].reason,"verbal_mistake");
});
test("high recall pause neighbors and schema remain unchanged",()=>{
  const {high}=fixture(),gap=high.input.assets[0].gaps.find(g=>g[2]===400);
  assert.equal(gap[3],high.input.assets[0].utterances[0][4][1][0]);
  assert.equal(gap[4],high.input.assets[0].utterances[1][4][0][0]);
  assert.equal(high.input.schema,"studio.edit.speaker-cut.analysis.v14");
});

// These fixtures test compilation of explicit decisions, not model judgment.
for(const [name,flow,words,selected,remaining] of [
  ["whole retake","repetition",["我","我","认为","可以","我","认为","可以"],[0,3],"我认为可以"],
  ["in-sentence restart","local",["我们","先","我们","开始"],[0,1],"我们开始"],
  ["stutter without replacement","local",["我","我","认为","可以"],[0,0],"我认为可以"],
  ["repeated syllable","local",["方","方","方案"],[0,1],"方案"],
  ["cross-sentence continuation","repetition",["只要","条件","成立","就","执行"],null,"只要条件成立就执行"],
  ["emphatic repetition","local",["非常","非常","重要"],null,"非常非常重要"],
  ["unique supplement","repetition",["支持","导出","也","支持","音频"],null,"支持导出也支持音频"],
]){
  test("explicit decision fixture: "+name,()=>{
    const analysis={analysisId:"analysis_fixture",assets:[{assetId:"s",ranges:[{startMs:0,endMs:words.length*500}],
      utterances:words.map((text,i)=>({text,nativeSentence:{id:"native"+i,index:i,text,wordCount:1},startMs:i*500,endMs:i*500+300,words:[{text,unitId:"u"+i,startMs:i*500,endMs:i*500+300}]}))}]};
    const source=createXmlSource(analysis),basis={flow,flows:[flow],exclusions:[],snapshotId:source.snapshotId};
    const pages=buildXmlPages(source,{basis}),cuts=selected?[cut("w"+(selected[0]+1),"w"+(selected[1]+1),flow==="local"?"misspeak":"retake")]:[];
    const result=compileXmlPlans(source,pages,[evidence(pages[0].input,flow === "repetition" ? cuts.map(c => ({...c,from:c.from.replace("w","u"),to:c.to.replace("w","u")})) : cuts)]);
    assert.equal(source.words.filter(w=>subtractIntervals(w,result.exclusions).length).map(w=>w.text).join(""),remaining);
  });
}
test("all four contracts have the correct schema binding and no proof fields",()=>{
  for(const flow of Object.keys(flowContracts))for(const stage of ["initial","final"]){
    const c=flowContract(flow,stage);
    const schema=JSON.parse(readFileSync(new URL("../../model/"+c.modelName+".schema.json",import.meta.url),"utf8"));
    assert.equal(schema.properties.flow.const,flow);assert.equal(schema.properties.stage.const,stage);
    assert.equal(schema.properties.schema.const,c.outputSchema);
    assert(!JSON.stringify(schema).includes('"kept"'));
    assert(readFileSync(new URL("../../model/"+c.modelName+".md",import.meta.url),"utf8").length>0);
  }
});
test("Processor propagates flow and route through Artifact and rejects missing route",async()=>{
  const f=fixture();
  const run=async parameters=>{
    const {runtime,store}=processorFixture([f.high],{operation:"prepare_deletion_validation",...parameters});
    const result=await runCleanupProcessor(runtime);
    return { result, page:store.get(result.outputs[0].ref) };
  };
  const out=await run({flow:"local",flows:["local"],page:0});
  assert.equal(out.result.status,"ready");assert.equal(out.page.flow,"local");assert.deepEqual(out.page.flows,["local"]);
  assert.equal(out.page.stage,"initial");assert.equal(out.result.summary.pageCount,1);
  assert.deepEqual(out.result.summary.evidenceHandoff,{
    stageInputRule:"reuse_frozen_chain_for_every_page_then_append_all_stage_results",
    requiredCarryRefKeys:["ledger","source_snapshot"],stagePageInputRefKeys:["ledger","source_snapshot","r000"],
    chainCountBeforeStage:1,currentPageResultKey:"r001",stageResultKeys:["r001"],nextStageChainKeys:["r000","r001"],
    nextStageInputRefKeys:["ledger","source_snapshot","r000","r001"],
  });
  assert.deepEqual((await run({flow:"local",flows:["local"]})).page,out.page);
  await assert.rejects(()=>run({flow:"local"}));
  await assert.rejects(()=>run({flow:"local",flows:["local"],page:"0"}));
});
test("Processor orders unchanged stage evidence, reports moves and never hides duplicates",async()=>{
  const f=twoFlows();
  f.step("repetition","initial",[cut("u1","u1","repeat")]);
  f.step("repetition","final",[cut("u1","u1","repeat")]);
  f.step("local","initial",[cut("w5")]);
  f.step("local","final",[cut("w5")]);
  const received=[...f.refs].reverse(),before=JSON.stringify(received);
  const ledger={schema:"studio.edit.speaker-cut.input-ledger.v1",mode:"assets",
    nativeSentenceRows:f.options.nativeSentenceRows,baseline:{input_hash:"fixture",current_draft_ref:"draft",source_snapshot_ref:"artifact://fixture/snapshot"},assets:[{assetId:"fixture",blueprintRef:"asset"}],targetDraftWasEmpty:true};
  const run=async (values, sourceLedger = ledger)=>{
    const {runtime,store}=processorFixture(values,{operation:"finalize"},sourceLedger);
    const output=await runCleanupProcessor(runtime);
    return {output,plan:store.get(output.outputs.find(x=>x.output_id==="final_plan").ref)};
  };
  const ordered=await run(f.refs),scrambled=await run(received);
  assert.deepEqual(scrambled.plan,ordered.plan);
  assert.equal(JSON.stringify(received),before);
  assert.equal(ordered.output.summary.evidenceReferenceReordering.length,0);
  assert.equal(scrambled.output.summary.evidenceReferenceReordering.length,6);
  assert(!ordered.plan.automaticCleanup.some(item => item.automaticRule === "wordless-final-silence-gt-2000ms.v1"),
    "legacy ledgers remain query-controlled");
  const automatic = await run(f.refs, { ...ledger, longSilencePolicy: "auto_remove_over_2000" });
  assert(automatic.plan.automaticCleanup.some(item => item.automaticRule === "wordless-final-silence-gt-2000ms.v1"));
  await assert.rejects(()=>run([...received,f.refs[4]]),/extra or out-of-order evidence|lineage mismatch/);
});

test("raw Processor Selection carries exact compiled intervals in one literal and one apply",async()=>{
  const f=fixture(), values=[...f.prefix,f.initial,f.terminal([cut("w5")])];
  const ref='asset_${notExecuted}_`_\\';
  const ledger={schema:"studio.edit.speaker-cut.input-ledger.v1",mode:"assets",
    nativeSentenceRows:f.options.nativeSentenceRows,baseline:{input_hash:"fixture",current_draft_ref:"draft",source_snapshot_ref:"artifact://fixture/snapshot"},assets:[{assetId:"fixture",blueprintRef:ref}],targetDraftWasEmpty:true};
  const {runtime,store}=processorFixture(values,{operation:"finalize"},ledger);
  const output=await runCleanupProcessor(runtime);
  const state=store.get(output.outputs.find(x=>x.output_id==="cut_draft_state").ref),selection=state.selectionExpression;
  const plan=store.get(output.outputs.find(x=>x.output_id==="final_plan").ref);
  const calls=parseSelectionDslCalls(selection);
  assert.equal(calls.length,2);assert.equal(calls[0].selector,"draft");assert.equal(calls[1],"apply");
  const runs=plan.retainedRunPages.flatMap(page=>page.runs);
  assert.deepEqual([...calls[0].xml.matchAll(/material_start="([\d.]+)" duration="([\d.]+)"/g)].map(m=>[Number(m[1]),Number(m[2])]),
    runs.map(run=>[run.startMs,run.durationMs]));
  assert.equal(calls[0].xml.split(`ref="${ref}"`).length-1,runs.length);
  assert.equal(state.schema,"speaker-cut-selection-state/v1");
  assert.equal(state.cutMode,"clean_cut");
  assert.equal(output.outputs.some(x=>x.output_id==="selection"),false);
  assert.deepEqual(output.summary.evidenceHandoff.nextOperation,{tool:"DraftEditing",arguments:{script_ref:"output://cut_draft_state.json"},exactInputRefKeys:["script_ref"]});
  assert.equal(output.summary.actualDraftApplied,false);
});
